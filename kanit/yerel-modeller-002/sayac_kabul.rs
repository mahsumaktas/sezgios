#![no_std]

extern crate candidate;
use candidate::ticks::remaining;

const fn check(now: u32, deadline: u32) {
    let distance = ((1u64 << 32) + deadline as u64 - now as u64) % (1u64 << 32);
    match remaining(now, deadline) {
        Some(value) => assert!(distance < (1u64 << 31) && value as u64 == distance),
        None => assert!(distance >= (1u64 << 31)),
    }
}

const _: () = {
    let starts: [u32; 6] = [0, 1, 99, 0x7fff_ffff, 0xffff_fffe, u32::MAX];
    let offsets = [0, 1, 2, 0x7fff_fffe, 0x7fff_ffff, 0x8000_0000, 0x8000_0001, 0xffff_fffe, u32::MAX];
    let mut i = 0;
    while i < starts.len() {
        let mut j = 0;
        while j < offsets.len() {
            check(starts[i], starts[i].wrapping_add(offsets[j]));
            j += 1;
        }
        i += 1;
    }
    let mut state: u32 = 36501;
    let mut n = 0;
    while n < 192 {
        let now = state.wrapping_mul(1664525).wrapping_add(1013904223);
        state = now.wrapping_mul(1664525).wrapping_add(1013904223);
        check(now, state);
        n += 1;
    }
};
