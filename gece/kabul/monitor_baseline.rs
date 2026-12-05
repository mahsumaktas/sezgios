#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_baseline.rs"]
mod monitor_baseline;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for r in 0..=255 {
            assert_eq!(monitor_baseline::fixed(r), r.min(4));
        }
    }
}
