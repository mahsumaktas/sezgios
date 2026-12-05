#![no_std]
#![no_main]

use core::arch::{asm, global_asm};
use core::panic::PanicInfo;

mod block;
mod console;
mod disk_commands;
#[cfg(sezgi_screen)]
mod display;
#[cfg(sezgi_screen)]
mod pointer;
mod store;
mod timer;
mod uart;

use console::{Event, Line};
#[cfg(not(sezgi_product))]
use console::Console;
#[cfg(sezgi_product)]
#[path = "../gece/urun/console.rs"]
mod product_console;
#[cfg(sezgi_product)]
use product_console::Console;
use uart::Uart;

global_asm!(include_str!("start.S"));

impl store::Sectors for block::Block {
    fn read(&mut self, sector: u64, data: &mut [u8; 512]) -> Result<(), ()> {
        block::Block::read(self, sector, data)
    }

    fn write(&mut self, sector: u64, data: &[u8; 512]) -> Result<(), ()> {
        block::Block::write(self, sector, data)
    }

    fn flush(&mut self) -> Result<(), ()> {
        block::Block::flush(self)
    }
}

#[no_mangle]
pub extern "C" fn kernel_main() -> ! {
    let mut uart = Uart::enable();
    let mut line = Line::new();
    let mut console = Console::new();
    let mut disk = block::Block::probe();
    #[cfg(sezgi_screen)]
    let screen_ready = display::init();
    #[cfg(sezgi_screen)]
    let pointer_ready = screen_ready && pointer::init();
    #[cfg(sezgi_screen)]
    let mut painted = None;
    #[cfg(sezgi_screen)]
    if screen_ready {
        display::draw(0, 0);
        #[cfg(sezgi_product)]
        console.draw();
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
                    let _ = console.execute(line.value(), disk.as_mut(), &mut uart);
                    #[cfg(sezgi_product)]
                    if screen_ready {
                        console.draw();
                    }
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
