//! Bounded EL1 experiment for the single-core virt-10.0 board and its GICv2.
use core::arch::{asm, global_asm};
use core::ptr::{read_volatile, write_volatile};
use core::sync::atomic::{AtomicU64, Ordering::Relaxed};

global_asm!(include_str!("timer_vectors.S"));

pub struct Sample {
    pub ticks: u64,
    pub a: u64,
    pub b: u64,
}

#[repr(C)]
#[derive(Default)]
struct Counters {
    ticks: AtomicU64,
    a: AtomicU64,
    b: AtomicU64,
}

extern "C" {
    fn timer_switch(counters: *const Counters, period: u64, timeout: u64) -> u64;
}

const DIST: usize = 0x0800_0000;
const CPU: usize = 0x0801_0000;
const TIMER_IRQ: u32 = 1 << 30;
const SAMPLE_TICKS: u64 = 6;

// Each counter has a single writer. Both workers use integer registers only
// on our soft-float target. Neither asks to yield or calls a scheduler.
#[inline(always)]
fn count_until(counter: &AtomicU64, deadline: u64) {
    loop {
        counter.store(counter.load(Relaxed).wrapping_add(1), Relaxed);
        let now: u64;
        unsafe {
            asm!("mrs {}, cntpct_el0", out(reg) now, options(nomem, nostack, preserves_flags))
        };
        if (now.wrapping_sub(deadline) as i64) >= 0 {
            return;
        }
    }
}

#[no_mangle]
extern "C" fn timer_task_a(counters: &Counters, deadline: u64) {
    count_until(&counters.a, deadline);
}

#[no_mangle]
extern "C" fn timer_task_b(counters: &Counters, deadline: u64) {
    count_until(&counters.b, deadline);
}

// Called with IRQs masked. Return a task slot, or 2 to resume the console.
#[no_mangle]
extern "C" fn timer_next(counters: &Counters, current: usize) -> usize {
    let ticks = counters.ticks.load(Relaxed) + 1;
    counters.ticks.store(ticks, Relaxed);
    if ticks == SAMPLE_TICKS {
        2
    } else {
        current ^ 1
    }
}

fn interval(frequency: u64) -> Option<u32> {
    let period = frequency / 200;
    if period == 0 || period > i32::MAX as u64 {
        return None;
    }
    Some(period as u32)
}

fn read(address: usize) -> u32 {
    // All callers supply an aligned GICv2 register on the fixed virt board.
    unsafe { read_volatile(address as *const u32) }
}

fn write(address: usize, value: u32) {
    unsafe { write_volatile(address as *mut u32, value) }
}

pub fn run() -> Result<Sample, &'static str> {
    let (el, masks, bank): (u64, u64, u64);
    unsafe {
        asm!("mrs {}, CurrentEL", "mrs {}, DAIF", "mrs {}, SPSel",
             out(reg) el, out(reg) masks, out(reg) bank, options(nomem, nostack));
    }
    if el != 4 || bank != 1 || masks & 0x3c0 != 0x3c0 {
        return Err("EL1h masked required");
    }

    let (frequency, control, compare): (u64, u64, u64);
    unsafe {
        asm!("mrs {}, cntfrq_el0", "mrs {}, cntp_ctl_el0", "mrs {}, cntp_cval_el0",
             out(reg) frequency, out(reg) control, out(reg) compare, options(nomem, nostack));
    }
    let period = interval(frequency).ok_or("timer frequency")?;
    // This experiment owns an idle controller. The console polls its devices.
    if control & 1 != 0
        || read(DIST) != 0
        || read(CPU) != 0
        || (read(DIST + 0x100) | read(DIST + 0x200) | read(DIST + 0x300)) & TIMER_IRQ != 0
    {
        return Err("timer busy");
    }
    let mask = read(CPU + 4);
    let priority = (DIST + 0x400 + 30) as *mut u8;
    let saved_priority = unsafe { read_volatile(priority) };
    unsafe { write_volatile(priority, 0x80) };
    write(CPU + 4, 0xff);
    write(DIST + 0x100, TIMER_IRQ);
    write(DIST, 1);
    write(CPU, 1);
    let counters = Counters::default();
    // Both workers and the interrupt handler finish before this borrow ends.
    let status = unsafe { timer_switch(&counters, period.into(), frequency) };

    write(CPU, 0);
    write(DIST, 0);
    write(DIST + 0x180, TIMER_IRQ);
    write(DIST + 0x280, TIMER_IRQ);
    unsafe { write_volatile(priority, saved_priority) };
    write(CPU + 4, mask);
    unsafe {
        asm!("msr cntp_cval_el0, {}", "msr cntp_ctl_el0, {}", "dsb sy", "isb",
             in(reg) compare, in(reg) control, options(nostack));
    }
    let sample = Sample {
        ticks: counters.ticks.load(Relaxed),
        a: counters.a.load(Relaxed),
        b: counters.b.load(Relaxed),
    };
    match status {
        0 if sample.a > 0 && sample.b > 0 => Ok(sample),
        0 => Err("task stalled"),
        1 => Err("timer timeout"),
        _ => Err("unexpected exception"),
    }
}
