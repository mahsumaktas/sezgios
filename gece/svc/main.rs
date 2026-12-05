#![no_std]
#![no_main]

use core::arch::global_asm;
use core::panic::PanicInfo;
mod uart;

global_asm!(include_str!("start.S"));
global_asm!(include_str!("entry.S"));

#[repr(C)]
pub struct State {
    calls: u32,
    total: u32,
}

extern "C" {
    fn svc_enter(state: *mut State) -> !;
}

#[no_mangle]
pub extern "C" fn kernel_main() -> ! {
    let mut state = State { calls: 0, total: 10 };
    // The entry routine keeps this frame alive. Only the EL1 handler accesses state.
    unsafe { svc_enter(&mut state) }
}

#[no_mangle]
pub extern "C" fn svc_request(number: u64, amount: u32, state: &mut State) -> i64 {
    state.calls += 1;
    gece_probe::dispatch(number, 2, &mut state.total, amount)
}

#[no_mangle]
pub extern "C" fn svc_complete(user_ok: u64, state: &State) -> ! {
    if user_ok == 1 && state.calls == 4 && state.total == 24 {
        uart::Uart::enable().text("SEZGI EL0 SVC PASS\r\n");
        halt()
    }
    svc_fail()
}

#[no_mangle]
pub extern "C" fn svc_fail() -> ! {
    uart::Uart::enable().text("SEZGI EL0 SVC FAIL\r\n");
    halt()
}

fn halt() -> ! {
    loop { core::hint::spin_loop(); }
}

#[panic_handler]
fn panic(_: &PanicInfo) -> ! { svc_fail() }
