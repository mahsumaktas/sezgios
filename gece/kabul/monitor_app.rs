#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_app.rs"]
mod monitor_app;
#[path = "../../boot/monitor_budget.rs"]
mod monitor_budget;
#[path = "../../boot/monitor_filter.rs"]
mod monitor_filter;
#[path = "../../boot/monitor_input.rs"]
mod monitor_input;
#[path = "../../boot/monitor_metrics.rs"]
mod monitor_metrics;
#[path = "../../boot/monitor_mode.rs"]
mod monitor_mode;
pub fn guest_ok() -> bool {
    let mut state = [0; 4];
    for (p, h, want) in [
        (100, 6, [50, 0, 1, 6]),
        (100, 2, [75, 1, 2, 8]),
        (0, 2, [37, 1, 3, 10]),
        (0, 6, [18, 0, 4, 16]),
    ] {
        if monitor_app::update(&mut state, p, 8) != h || state != want {
            return false;
        }
    }
    true
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        assert!(guest_ok());
        let mut a = [41, 7, 65534, 65533];
        let mut b = [0; 4];
        assert_eq!(monitor_app::update(&mut a, 40, 255), 2);
        assert_eq!(a, [40, 1, 65535, 65535]);
        assert_eq!(monitor_app::update(&mut b, 255, 0), 0);
        assert_eq!(b, [50, 0, 1, 0]);
        assert_eq!(monitor_app::update(&mut a, 0, 1), 1);
        assert_eq!(a, [20, 0, 65535, 65535]);
    }
}
