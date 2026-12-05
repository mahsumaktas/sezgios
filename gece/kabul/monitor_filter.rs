#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_filter.rs"]
mod monitor_filter;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        let mut v = 0;
        for (p, want) in [(100, 50), (100, 75), (0, 37), (0, 18)] {
            v = monitor_filter::smooth(v, p);
            assert_eq!(v, want);
        }
        for old in (0..=101).chain([u16::MAX]) {
            for p in 0..=255 {
                assert_eq!(
                    monitor_filter::smooth(old, p),
                    (old.min(100) + u16::from(p.min(100))) / 2
                );
            }
        }
    }
}
