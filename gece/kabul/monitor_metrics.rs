#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_metrics.rs"]
mod monitor_metrics;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for (mut n, mut s, h, want) in [
            (0, 0, 0, (1, 0)),
            (19, 37, 6, (20, 43)),
            (65535, 5, 3, (65535, 8)),
            (77, 65534, 2, (78, 65535)),
            (65534, 65535, 255, (65535, 65535)),
        ] {
            monitor_metrics::record(&mut n, &mut s, h);
            assert_eq!((n, s), want);
        }
    }
}
