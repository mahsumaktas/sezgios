#![no_std]
#![no_main]

use core::arch::global_asm;
use core::panic::PanicInfo;
mod uart;
global_asm!(include_str!("start.S"));

#[no_mangle]
pub extern "C" fn kernel_main() -> ! {
    let mut port = uart::Uart::enable();
    let result = if gece_probe::guest_ok() { "PASS" } else { "FAIL" };
    port.text("SEZGI GUEST ");
    port.text(result);
    port.text("\r\n");
    loop { core::hint::spin_loop(); }
}

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    uart::Uart::enable().text("SEZGI GUEST PANIC\r\n");
    loop { core::hint::spin_loop(); }
}
