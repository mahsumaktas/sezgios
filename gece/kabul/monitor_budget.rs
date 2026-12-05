#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_budget.rs"]
mod monitor_budget;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for r in 0..=255 {
            assert_eq!(monitor_budget::hint(false, r), r.min(6));
            assert_eq!(monitor_budget::hint(true, r), r.min(2));
        }
    }
}
