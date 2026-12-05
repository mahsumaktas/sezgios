//! QEMU virt-10.0, first non-secure fw_cfg, DMA-coherent RAM, identity addressing.
//! A single CPU owns the display and firmware channel throughout this experiment.
use core::arch::asm;
use core::ptr::{addr_of_mut, read_volatile, write_volatile};

#[path = "font.rs"]
mod font;

#[cfg(sezgi_product)]
include!("../gece/urun/display.rs");

pub const WIDTH: u16 = 640;
pub const HEIGHT: u16 = 480;
const FW_CFG: usize = 0x0902_0000;
const PIXELS: usize = WIDTH as usize * HEIGHT as usize;
const CONFIG_SIZE: usize = 28;

#[repr(align(4096))]
struct Frame([u32; PIXELS]);

#[repr(C, align(16))]
struct Dma {
    control: u32,
    length: u32,
    address: u64,
}

// Static storage remains valid even if fw_cfg times out.
static mut FRAME: Frame = Frame([0; PIXELS]);
static mut CONFIG: [u8; CONFIG_SIZE] = [0; CONFIG_SIZE];
static mut DMA: Dma = Dma {
    control: 0,
    length: 0,
    address: 0,
};

fn select(key: u16) {
    // SAFETY: this is the 16-bit big-endian selector of virt's fw_cfg MMIO.
    unsafe { write_volatile((FW_CFG + 8) as *mut u16, key.to_be()) }
}

fn read<const N: usize>() -> [u8; N] {
    let mut bytes = [0; N];
    for byte in &mut bytes {
        // SAFETY: reading a byte from the data port advances the selected entry.
        *byte = unsafe { read_volatile(FW_CFG as *const u8) };
    }
    bytes
}

fn framebuffer_key() -> Option<u16> {
    select(0);
    if read::<4>() != *b"QEMU" {
        return None;
    }
    select(1);
    if u32::from_le_bytes(read()) & 2 == 0 {
        return None;
    }
    select(0x19); // FW_CFG_FILE_DIR
    let count = u32::from_be_bytes(read());
    if count > 1024 {
        return None;
    }
    for _ in 0..count {
        let size = u32::from_be_bytes(read());
        let index = u16::from_be_bytes(read());
        let _reserved = read::<2>();
        let name = read::<56>();
        if size == CONFIG_SIZE as u32 && name.starts_with(b"etc/ramfb\0") {
            return Some(index);
        }
    }
    None
}

fn configure(key: u16) -> bool {
    let frame = addr_of_mut!(FRAME) as u64;
    let mut config = [0; CONFIG_SIZE];
    config[..8].copy_from_slice(&frame.to_be_bytes());
    // Linux DRM_FORMAT_XRGB8888 has the integer FourCC value 'XR24'.
    config[8..12].copy_from_slice(&u32::from_le_bytes(*b"XR24").to_be_bytes());
    config[16..20].copy_from_slice(&u32::from(WIDTH).to_be_bytes());
    config[20..24].copy_from_slice(&u32::from(HEIGHT).to_be_bytes());
    config[24..28].copy_from_slice(&(u32::from(WIDTH) * 4).to_be_bytes());
    let command = Dma {
        control: ((u32::from(key) << 16) | 0x18).to_be(), // SELECT | WRITE
        length: (CONFIG_SIZE as u32).to_be(),
        address: (addr_of_mut!(CONFIG) as u64).to_be(),
    };
    let descriptor = addr_of_mut!(DMA);
    // SAFETY: buffers belong to this CPU, are DMA-coherent and use guest physical
    // addresses. The barrier publishes all descriptor bytes before the doorbell.
    unsafe {
        write_volatile(addr_of_mut!(CONFIG), config);
        write_volatile(descriptor, command);
        asm!("dsb sy", options(nostack, preserves_flags));
        write_volatile((FW_CFG + 16) as *mut u64, (descriptor as u64).to_be());
        for _ in 0..10_000 {
            let control = u32::from_be(read_volatile(addr_of_mut!((*descriptor).control)));
            if control == 0 {
                return true;
            }
            if control & 1 != 0 {
                return false;
            }
            core::hint::spin_loop();
        }
    }
    false
}

const BACKGROUND: u32 = 0xf2f3ed;
const INK: u32 = 0x152838;
const PAPER: u32 = 0xffffff;
const TEAL: u32 = 0x126d63;
const BLUE: u32 = 0x334f78;

/// Decimal text for 0..=65535, without leading zeros. The first byte of the
/// returned slice is `digits[start]`.
fn decimal_digits(value: u16) -> ([u8; 5], usize) {
    let mut digits = [0; 5];
    let mut rest = value;
    let mut count = 0;
    loop {
        digits[4 - count] = b'0' + (rest % 10) as u8;
        count += 1;
        rest /= 10;
        if rest == 0 {
            break;
        }
    }
    (digits, 5 - count)
}

fn rect(x: u16, y: u16, width: u16, height: u16, color: u32) {
    let right = x.saturating_add(width).min(WIDTH);
    let bottom = y.saturating_add(height).min(HEIGHT);
    for row in y..bottom {
        for col in x..right {
            let index = usize::from(row) * usize::from(WIDTH) + usize::from(col);
            // SAFETY: coordinates are clipped to FRAME and QEMU reads it as XRGB8888.
            unsafe { write_volatile(addr_of_mut!(FRAME.0).cast::<u32>().add(index), color) };
        }
    }
}

fn label(mut x: u16, y: u16, bytes: &[u8], scale: u16, color: u32) {
    for &ch in bytes {
        for (row, bits) in font::glyph(ch).into_iter().enumerate() {
            for col in 0..5 {
                if bits & (16 >> col) != 0 {
                    rect(x + col * scale, y + row as u16 * scale, scale, scale, color);
                }
            }
        }
        x += 6 * scale;
    }
}

const A_X: u16 = 48;
const B_X: u16 = 334;
const BUTTON_Y: u16 = 305;
const BUTTON_WIDTH: u16 = 258;
const BUTTON_HEIGHT: u16 = 86;

pub fn button(x: u16, y: u16) -> Option<u8> {
    if !(BUTTON_Y..BUTTON_Y + BUTTON_HEIGHT).contains(&y) {
        return None;
    }
    if (A_X..A_X + BUTTON_WIDTH).contains(&x) {
        Some(b'a')
    } else if (B_X..B_X + BUTTON_WIDTH).contains(&x) {
        Some(b'b')
    } else {
        None
    }
}

fn column(x: u16, accent: u32, name: &[u8], action: &[u8]) {
    rect(x, 157, BUTTON_WIDTH, 115, PAPER);
    rect(x, 157, BUTTON_WIDTH, 4, accent);
    label(x + 24, 177, name, 2, accent);
    rect(x, BUTTON_Y, BUTTON_WIDTH, BUTTON_HEIGHT, accent);
    rect(x + 24, 346, 20, 4, PAPER);
    rect(x + 32, 338, 4, 20, PAPER);
    label(x + 60, 338, action, 3, PAPER);
}

pub fn init() -> bool {
    let Some(key) = framebuffer_key() else {
        return false;
    };
    if !configure(key) {
        return false;
    }
    rect(0, 0, WIDTH, HEIGHT, BACKGROUND);
    rect(0, 0, WIDTH, 92, INK);
    rect(48, 28, 7, 30, 0x66d6bb);
    rect(59, 37, 7, 21, 0x66d6bb);
    rect(70, 46, 7, 12, 0x66d6bb);
    label(100, 29, b"SezgiOS", 5, PAPER);
    label(48, 114, b"KUYRUKLAR", 3, INK);
    column(A_X, TEAL, b"KUYRUK A", b"A EKLE");
    column(B_X, BLUE, b"KUYRUK B", b"B EKLE");
    rect(48, 418, 544, 2, 0xc4cec7);
    label(48, 439, b"KONSOLDA SIRA: NEXT", 2, INK);
    true
}

fn counter(x: u16, value: u8) {
    rect(x, 199, 108, 42, PAPER);
    let digits = [
        b'0' + value / 100,
        b'0' + (value / 10) % 10,
        b'0' + value % 10,
    ];
    let first = if value >= 100 {
        0
    } else if value >= 10 {
        1
    } else {
        2
    };
    label(x, 199, &digits[first..], 6, INK);
}

pub fn draw(a: u8, b: u8) {
    counter(A_X + 24, a);
    counter(B_X + 24, b);
}

#[cfg(test)]
mod digit_tests {
    #[test]
    fn decimal_covers_one_digit_through_u16_max() {
        let cases = [
            (0, "0"),
            (6, "6"),
            (59, "59"),
            (100, "100"),
            (999, "999"),
            (1000, "1000"),
            (65535, "65535"),
        ];
        for (value, text) in cases {
            let (digits, start) = super::decimal_digits(value);
            assert_eq!(&digits[start..], text.as_bytes(), "{value}");
        }
    }
}
