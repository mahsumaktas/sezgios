//! Polled event queue of a single QEMU virtio absolute tablet, modern MMIO.
//! QEMU virt-10.0, little-endian ARM64, identity-mapped guest RAM.

use core::arch::asm;
use core::cell::UnsafeCell;
use core::ptr::{addr_of, addr_of_mut, read_volatile, write_volatile};
use core::sync::atomic::{AtomicBool, Ordering};

const CAPACITY: usize = 32;
const STATUS: usize = 0x70;
const FAILED: u32 = 128;

#[derive(Copy, Clone)]
#[repr(C)]
struct Event {
    kind: u16,
    code: u16,
    value: u32,
}

struct Report {
    x: u32,
    y: u32,
    down: bool,
    press: bool,
}

impl Report {
    const fn new() -> Self {
        Self {
            x: 0,
            y: 0,
            down: false,
            press: false,
        }
    }

    fn feed(&mut self, event: Event, width: u16, height: u16) -> Option<(u16, u16)> {
        match (event.kind, event.code, event.value) {
            (3, 0, x) => self.x = x.min(0x7fff),
            (3, 1, y) => self.y = y.min(0x7fff),
            (1, 0x110, 1) if !self.down => {
                self.down = true;
                self.press = true;
            }
            (1, 0x110, 0) => self.down = false,
            (0, 0, _) if self.press => {
                self.press = false;
                if width > 0 && height > 0 {
                    // Invert conversion to the nearest absolute coordinate so
                    // the first or last pixel of a hit target remains clickable.
                    let px = (self.x * u32::from(width - 1) + 0x3fff) / 0x7fff;
                    let py = (self.y * u32::from(height - 1) + 0x3fff) / 0x7fff;
                    return Some((px as u16, py as u16));
                }
            }
            _ => {}
        }
        None
    }
}

#[repr(C)]
struct Descriptor {
    address: u64,
    length: u32,
    flags: u16,
    next: u16,
}

#[repr(C)]
struct Available {
    flags: u16,
    index: u16,
    ring: [u16; CAPACITY],
}

#[repr(C)]
struct UsedElement {
    id: u32,
    length: u32,
}

#[repr(C)]
struct Used {
    flags: u16,
    index: u16,
    ring: [UsedElement; CAPACITY],
}

#[repr(C, align(16))]
struct Queue {
    descriptors: [Descriptor; CAPACITY],
    available: Available,
    used: Used,
    events: [Event; CAPACITY],
}

// All fields accept zero. Only volatile raw pointers access this DMA storage;
// neither the Rust driver nor its caller holds references while QEMU owns buffers.
static mut QUEUE: Queue = unsafe { core::mem::zeroed() };

#[derive(Copy, Clone)]
struct Registers(usize);

impl Registers {
    fn read(self, offset: usize) -> u32 {
        // The only constructed bases are the virt board's mapped 512-byte slots.
        unsafe { read_volatile((self.0 + offset) as *const u32) }
    }
    fn write(self, offset: usize, value: u32) {
        unsafe { write_volatile((self.0 + offset) as *mut u32, value) }
    }
    fn queue_address(self, low_register: usize, address: usize) {
        self.write(low_register, address as u32);
        self.write(low_register + 4, (address >> 32) as u32);
    }
    fn tablet_axes(self) -> bool {
        // VIRTIO_INPUT_CFG_ABS_INFO for both ABS_X and ABS_Y. Require the
        // documented QEMU tablet range before normalizing absolute coordinates.
        for axis in [0u8, 1] {
            unsafe {
                write_volatile((self.0 + 0x100) as *mut u8, 0x12);
                write_volatile((self.0 + 0x101) as *mut u8, axis);
                if read_volatile((self.0 + 0x102) as *const u8) < 8 {
                    return false;
                }
            }
            if self.read(0x108) != 0 || self.read(0x10c) != 0x7fff {
                return false;
            }
        }
        true
    }
    fn find() -> Option<Self> {
        (0..32).map(|i| Self(0x0a00_0000 + i * 0x200)).find(|r| {
            r.read(0) == 0x7472_6976 && r.read(4) == 2 && r.read(8) == 18 && r.tablet_axes()
        })
    }
    fn fail(self) {
        self.write(STATUS, self.read(STATUS) | FAILED);
    }
}

fn barrier() {
    // Order guest RAM and MMIO across the split virtqueue ownership transfer.
    unsafe { asm!("dmb sy", options(nostack, preserves_flags)) }
}

struct Driver {
    device: Option<Registers>,
    consumed: u16,
    published: u16,
    report: Report,
}

impl Driver {
    fn start(&mut self) -> bool {
        if self.device.is_some() {
            return true;
        }
        let Some(r) = Registers::find() else {
            return false;
        };
        r.write(STATUS, 0);
        if !(0..1024).any(|_| r.read(STATUS) == 0) {
            return false;
        }
        r.write(STATUS, 1); // ACKNOWLEDGE
        r.write(STATUS, 3); // DRIVER
        r.write(0x14, 1); // DeviceFeaturesSel, upper 32 bits
        if r.read(0x10) & 1 == 0 {
            r.fail();
            return false;
        }
        r.write(0x24, 0);
        r.write(0x20, 0);
        r.write(0x24, 1);
        r.write(0x20, 1); // Only VIRTIO_F_VERSION_1
        r.write(STATUS, 11); // FEATURES_OK
        if r.read(STATUS) & 8 == 0 {
            r.fail();
            return false;
        }
        r.write(0x30, 0); // eventq
        if r.read(0x34) < CAPACITY as u32 || r.read(0x44) != 0 {
            r.fail();
            return false;
        }
        r.write(0x38, CAPACITY as u32);
        // Device is reset; queue is not ready, and driver access is exclusive.
        let q = addr_of_mut!(QUEUE);
        unsafe {
            write_volatile(addr_of_mut!((*q).used.index), 0);
            write_volatile(addr_of_mut!((*q).available.flags), 1); // no used-buffer interrupts needed
            for i in 0..CAPACITY {
                write_volatile(
                    addr_of_mut!((*q).descriptors[i]),
                    Descriptor {
                        address: addr_of!((*q).events[i]) as u64,
                        length: size_of::<Event>() as u32,
                        flags: 2, // VIRTQ_DESC_F_WRITE
                        next: 0,
                    },
                );
                write_volatile(addr_of_mut!((*q).available.ring[i]), i as u16);
            }
            write_volatile(addr_of_mut!((*q).available.index), CAPACITY as u16);
            r.queue_address(0x80, addr_of!((*q).descriptors) as usize);
            r.queue_address(0x90, addr_of!((*q).available) as usize);
            r.queue_address(0xa0, addr_of!((*q).used) as usize);
        }
        barrier();
        r.write(0x44, 1); // QueueReady
        r.write(STATUS, 15); // DRIVER_OK
        r.write(0x50, 0); // Notify eventq
        self.consumed = 0;
        self.published = CAPACITY as u16;
        self.report = Report::new();
        self.device = Some(r);
        true
    }

    fn poll(&mut self, width: u16, height: u16) -> Option<(u16, u16)> {
        let r = self.device?;
        let q = addr_of_mut!(QUEUE);
        // QEMU publishes used.index after DMA into each returned buffer. Read
        // only those buffers; publish each one again after copying the event.
        unsafe {
            let end = read_volatile(addr_of!((*q).used.index));
            if end == self.consumed {
                return None;
            }
            barrier();
            if end.wrapping_sub(self.consumed) as usize > CAPACITY {
                r.fail();
                self.device = None;
                return None;
            }
            while self.consumed != end {
                let pos = usize::from(self.consumed) % CAPACITY;
                let item = read_volatile(addr_of!((*q).used.ring[pos]));
                if item.id >= CAPACITY as u32 || item.length != size_of::<Event>() as u32 {
                    r.fail();
                    self.device = None;
                    return None;
                }
                let event = read_volatile(addr_of!((*q).events[item.id as usize]));
                self.consumed = self.consumed.wrapping_add(1);
                let free = usize::from(self.published) % CAPACITY;
                write_volatile(addr_of_mut!((*q).available.ring[free]), item.id as u16);
                self.published = self.published.wrapping_add(1);
                barrier();
                write_volatile(addr_of_mut!((*q).available.index), self.published);
                barrier();
                r.write(0x50, 0);
                if let Some(point) = self.report.feed(event, width, height) {
                    return Some(point);
                }
            }
        }
        None
    }
}

// The guest currently has one polling CPU. The guard also excludes concurrent
// calls if another consumer is introduced. DMA memory is kept outside Driver.
struct DeviceState {
    busy: AtomicBool,
    driver: UnsafeCell<Driver>,
}
unsafe impl Sync for DeviceState {}
static STATE: DeviceState = DeviceState {
    busy: AtomicBool::new(false),
    driver: UnsafeCell::new(Driver {
        device: None,
        consumed: 0,
        published: 0,
        report: Report::new(),
    }),
};
impl DeviceState {
    fn with<T>(&self, f: impl FnOnce(&mut Driver) -> T) -> Option<T> {
        if self.busy.swap(true, Ordering::Acquire) {
            return None;
        }
        let result = f(unsafe { &mut *self.driver.get() });
        self.busy.store(false, Ordering::Release);
        Some(result)
    }
}

pub fn init() -> bool {
    STATE.with(Driver::start).unwrap_or(false)
}

pub fn poll(width: u16, height: u16) -> Option<(u16, u16)> {
    STATE.with(|driver| driver.poll(width, height)).flatten()
}
