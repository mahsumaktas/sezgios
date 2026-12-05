//! One outstanding request on a modern virtio-mmio block device (QEMU virt-10.0).
//! Guest RAM and DMA share physical addresses on this single little-endian CPU.
use core::arch::asm;
use core::ptr::{addr_of, addr_of_mut, read_volatile, write_volatile};
use core::sync::atomic::{AtomicBool, Ordering};

const N: usize = 4; // Three chained descriptors, power-of-two queue.
const STATUS: usize = 0x70;
const RO: u32 = 1 << 5;
const FLUSH: u32 = 1 << 9;
const NEXT: u16 = 1;
const DEVICE_WRITES: u16 = 2;

#[derive(Clone, Copy)]
struct Registers(usize);
impl Registers {
    fn read(self, offset: usize) -> u32 {
        // SAFETY: aligned 32-bit registers in a QEMU virt MMIO slot.
        unsafe { read_volatile((self.0 + offset) as *const u32) }
    }
    fn write(self, offset: usize, value: u32) {
        unsafe { write_volatile((self.0 + offset) as *mut u32, value) }
    }
    fn address(self, register: usize, address: usize) {
        self.write(register, address as u32);
        self.write(register + 4, (address >> 32) as u32);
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
struct UsedEntry {
    id: u32,
    length: u32,
}
#[repr(C)]
struct Header {
    operation: u32,
    reserved: u32,
    sector: u64,
}
#[repr(C, align(16))]
struct Queue {
    descriptors: [Descriptor; N],
    available_flags: u16,
    available_index: u16,
    available_ring: [u16; N],
    used_flags: u16,
    used_index: u16,
    used_ring: [UsedEntry; N],
    header: Header,
    data: [u8; 512],
    status: u8,
}

// A unique Block owns the initially zeroed queue. Its buffers live through
// timeout and device failure. The device never receives a stack address.
static TAKEN: AtomicBool = AtomicBool::new(false);
static mut DMA: Queue = unsafe { core::mem::zeroed() };

fn barrier() {
    unsafe { asm!("dmb sy", options(nostack, preserves_flags)) }
}
fn ticks() -> u64 {
    let count;
    unsafe { asm!("mrs {}, cntvct_el0", out(reg) count, options(nostack, nomem, preserves_flags)) }
    count
}

#[derive(Clone, Copy, PartialEq)]
#[repr(u32)]
enum Operation {
    Read = 0,
    Write = 1,
    Flush = 4,
}

fn completion_valid(
    op: Operation,
    before: u16,
    used: u16,
    id: u32,
    length: u32,
    status: u8,
) -> bool {
    let expected = if op == Operation::Read { 513 } else { 1 };
    used == before.wrapping_add(1) && id == 0 && length == expected && status == 0
}

pub struct Block {
    registers: Registers,
    sectors: u64,
    writable: bool,
    live: bool,
    index: u16,
    timeout_ticks: u64,
}
impl Block {
    pub fn probe() -> Option<Self> {
        let r = (0..32)
            .map(|i| Registers(0x0a00_0000 + i * 0x200))
            .find(|r| r.read(0) == 0x74726976 && r.read(4) == 2 && r.read(8) == 2)?;
        if TAKEN.swap(true, Ordering::AcqRel) {
            return None;
        }
        let frequency: u64;
        unsafe {
            asm!("mrs {}, cntfrq_el0", out(reg) frequency, options(nostack, nomem, preserves_flags))
        };
        let mut block = Self {
            registers: r,
            sectors: 0,
            writable: false,
            live: false,
            index: 0,
            timeout_ticks: frequency.max(1),
        }; // one virtual second per request
        if block.start() {
            block.live = true;
            Some(block)
        } else {
            r.write(STATUS, r.read(STATUS) | 128);
            None
        }
    }

    fn start(&mut self) -> bool {
        let r = self.registers;
        r.write(STATUS, 0);
        let start = ticks();
        while r.read(STATUS) != 0 {
            if ticks().wrapping_sub(start) >= self.timeout_ticks {
                return false;
            }
        }
        r.write(STATUS, 1); // ACKNOWLEDGE
        r.write(STATUS, 3); // DRIVER
        r.write(0x14, 1);
        if r.read(0x10) & 1 == 0 {
            return false;
        } // VIRTIO_F_VERSION_1
        r.write(0x14, 0);
        let features = r.read(0x10) & (RO | FLUSH);
        self.writable = features & RO == 0 && features & FLUSH != 0;
        r.write(0x24, 0);
        r.write(0x20, features);
        r.write(0x24, 1);
        r.write(0x20, 1);
        r.write(STATUS, 11); // FEATURES_OK
        if r.read(STATUS) & 8 == 0 {
            return false;
        }
        // Config generation guards against a resize between the halves of capacity.
        for _ in 0..4 {
            let generation = r.read(0xfc);
            let low = r.read(0x100);
            let high = r.read(0x104);
            if generation == r.read(0xfc) {
                self.sectors = u64::from(low) | (u64::from(high) << 32);
                break;
            }
        }
        r.write(0x30, 0);
        if self.sectors == 0 || r.read(0x44) != 0 || r.read(0x34) < N as u32 {
            return false;
        }
        r.write(0x38, N as u32);
        let q = addr_of_mut!(DMA);
        // SAFETY: the reset device cannot use these fields before QueueReady.
        unsafe {
            write_volatile(addr_of_mut!((*q).available_flags), 1); // no completion IRQ
            r.address(0x80, addr_of!((*q).descriptors) as usize);
            r.address(0x90, addr_of!((*q).available_flags) as usize);
            r.address(0xa0, addr_of!((*q).used_flags) as usize);
        }
        barrier();
        r.write(0x44, 1);
        r.write(STATUS, 15); // DRIVER_OK
        true
    }

    pub fn read(&mut self, sector: u64, buf: &mut [u8; 512]) -> Result<(), ()> {
        self.submit(Operation::Read, sector, None)?;
        // SAFETY: completion and its barrier returned the DMA buffer to the driver.
        *buf = unsafe { read_volatile(addr_of!(DMA.data)) };
        Ok(())
    }

    pub fn write(&mut self, sector: u64, buf: &[u8; 512]) -> Result<(), ()> {
        self.submit(Operation::Write, sector, Some(buf))
    }

    pub fn flush(&mut self) -> Result<(), ()> {
        self.submit(Operation::Flush, 0, None)
    }

    fn submit(&mut self, op: Operation, sector: u64, input: Option<&[u8; 512]>) -> Result<(), ()> {
        if !self.live || sector >= self.sectors || (op != Operation::Read && !self.writable) {
            return Err(());
        }
        let q = addr_of_mut!(DMA);
        let pos = usize::from(self.index) % N;
        // SAFETY: only this handle posts requests. The previous command completed
        // or this is the first. A failed completion permanently disables this handle.
        unsafe {
            if let Some(bytes) = input {
                write_volatile(addr_of_mut!((*q).data), *bytes);
            }
            write_volatile(addr_of_mut!((*q).status), 0xff);
            write_volatile(
                addr_of_mut!((*q).header),
                Header {
                    operation: op as u32,
                    reserved: 0,
                    sector,
                },
            );
            write_volatile(
                addr_of_mut!((*q).descriptors[0]),
                Descriptor {
                    address: addr_of!((*q).header) as u64,
                    length: size_of::<Header>() as u32,
                    flags: NEXT,
                    next: if op == Operation::Flush { 2 } else { 1 },
                },
            );
            write_volatile(
                addr_of_mut!((*q).descriptors[1]),
                Descriptor {
                    address: addr_of!((*q).data) as u64,
                    length: 512,
                    flags: if op == Operation::Read {
                        NEXT | DEVICE_WRITES
                    } else {
                        NEXT
                    },
                    next: 2,
                },
            );
            write_volatile(
                addr_of_mut!((*q).descriptors[2]),
                Descriptor {
                    address: addr_of!((*q).status) as u64,
                    length: 1,
                    flags: DEVICE_WRITES,
                    next: 0,
                },
            );
            write_volatile(addr_of_mut!((*q).available_ring[pos]), 0);
            barrier();
            write_volatile(
                addr_of_mut!((*q).available_index),
                self.index.wrapping_add(1),
            );
            barrier();
            self.registers.write(0x50, 0);
            let start = ticks();
            loop {
                let used = read_volatile(addr_of!((*q).used_index));
                if used != self.index {
                    barrier();
                    let entry = read_volatile(addr_of!((*q).used_ring[pos]));
                    let status = read_volatile(addr_of!((*q).status));
                    if completion_valid(op, self.index, used, entry.id, entry.length, status) {
                        self.index = used;
                        return Ok(());
                    }
                    break;
                }
                if ticks().wrapping_sub(start) >= self.timeout_ticks {
                    break;
                }
                core::hint::spin_loop();
            }
        }
        self.live = false;
        self.registers
            .write(STATUS, self.registers.read(STATUS) | 128);
        Err(())
    }
}
