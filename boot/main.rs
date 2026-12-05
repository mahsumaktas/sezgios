#![no_std]
#![no_main]

use core::arch::{asm, global_asm};
use core::panic::PanicInfo;

mod console;
mod uart;

use console::{Console, Event, Line};
use uart::Uart;

global_asm!(include_str!("start.S"));

#[no_mangle]
pub extern "C" fn kernel_main() -> ! {
    let mut uart = Uart::enable();
    let mut line = Line::new();
    let mut console = Console::new();
    uart.text("SEZGI BOOT 1\r\nsezgi> ");

    loop {
        match line.feed(uart.receive()) {
            Event::None => {}
            Event::Insert(byte) => uart.send(byte),
            Event::Erase => uart.text("\x08 \x08"),
            event => {
                uart.text("\r\n");
                if matches!(event, Event::TooLong) {
                    uart.text("ERR line\r\n");
                } else {
                    // The PL011 writer polls until it transmits every byte.
                    let _ = console.execute(line.value(), &mut uart);
                }
                line.clear();
                uart.text("sezgi> ");
            }
        }
    }
}

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    let mut uart = Uart::enable();
    uart.text("\r\nSEZGI PANIC\r\n");
    loop {
        // SAFETY: WFE only waits for an event; this panic path never resumes Rust work.
        unsafe { asm!("wfe", options(nomem, nostack, preserves_flags)) };
    }
}
