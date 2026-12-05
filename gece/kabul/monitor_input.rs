#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_input.rs"]
mod monitor_input;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for p in 0..=255 {
            for r in 0..=255 {
                assert_eq!(monitor_input::sample(p, r), (p.min(100), r.min(8)));
            }
        }
    }
}
