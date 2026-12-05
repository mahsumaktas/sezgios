#![no_std]
#![no_main]

use core::arch::{asm, global_asm};
use core::panic::PanicInfo;

mod console;
#[cfg(sezgi_screen)]
mod display;
#[cfg(sezgi_screen)]
mod pointer;
mod uart;

use console::{Console, Event, Line};
use uart::Uart;

global_asm!(include_str!("start.S"));

#[no_mangle]
pub extern "C" fn kernel_main() -> ! {
    let mut uart = Uart::enable();
    let mut line = Line::new();
    let mut console = Console::new();
    #[cfg(sezgi_screen)]
    let screen_ready = display::init();
    #[cfg(sezgi_screen)]
    let pointer_ready = screen_ready && pointer::init();
    #[cfg(sezgi_screen)]
    let mut painted = None;
    #[cfg(sezgi_screen)]
    if screen_ready {
        display::draw(0, 0);
        painted = Some(console.counts());
    }
    uart.text("SEZGI BOOT 1\r\nsezgi> ");

    loop {
        #[cfg(sezgi_screen)]
        if screen_ready {
            if pointer_ready {
                if let Some((x, y)) = pointer::poll(display::WIDTH, display::HEIGHT) {
                    match display::button(x, y) {
                        Some(b'a') => {
                            console.enqueue(sezgi_scheduler::Queue::A);
                        }
                        Some(b'b') => {
                            console.enqueue(sezgi_scheduler::Queue::B);
                        }
                        _ => {}
                    }
                }
            }
            let counts = console.counts();
            if painted != Some(counts) {
                display::draw(counts.0, counts.1);
                painted = Some(counts);
            }
        }
        let Some(byte) = uart.try_receive() else {
            core::hint::spin_loop();
            continue;
        };
        match line.feed(byte) {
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
