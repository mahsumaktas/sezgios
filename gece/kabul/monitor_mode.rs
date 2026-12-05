#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_mode.rs"]
mod monitor_mode;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for p in (0..=101).chain([u16::MAX]) {
            assert_eq!(monitor_mode::constrained(false, p), p >= 60);
            assert_eq!(monitor_mode::constrained(true, p), p > 35);
        }
    }
}
