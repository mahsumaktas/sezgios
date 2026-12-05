use core::fmt;
use core::hint::spin_loop;
use core::ptr::{read_volatile, write_volatile};

// QEMU virt's first PL011, addressed directly with the MMU off.
const BASE: usize = 0x0900_0000;
const DATA: usize = 0x00;
const FLAGS: usize = 0x18;
const CONTROL: usize = 0x30;
const RX_EMPTY: u32 = 1 << 4;
const TX_FULL: u32 = 1 << 5;

pub struct Uart;

fn read(offset: usize) -> u32 {
    // SAFETY: callers use aligned, readable 32-bit registers of the mapped PL011.
    unsafe { read_volatile((BASE + offset) as *const u32) }
}

fn write(offset: usize, value: u32) {
    // SAFETY: callers use aligned, writable 32-bit registers on this single-core board.
    unsafe { write_volatile((BASE + offset) as *mut u32, value) }
}

impl Uart {
    pub fn enable() -> Self {
        write(CONTROL, (1 << 9) | (1 << 8) | 1); // RXE, TXE, UARTEN
        Self
    }

    pub fn try_receive(&mut self) -> Option<u8> {
        if read(FLAGS) & RX_EMPTY != 0 {
            return None;
        }
        Some(read(DATA) as u8)
    }

    pub fn send(&mut self, byte: u8) {
        while read(FLAGS) & TX_FULL != 0 {
            spin_loop();
        }
        write(DATA, u32::from(byte));
    }

    pub fn text(&mut self, message: &str) {
        for byte in message.bytes() {
            self.send(byte);
        }
    }
}

impl fmt::Write for Uart {
    fn write_str(&mut self, message: &str) -> fmt::Result {
        self.text(message);
        Ok(())
    }
}
