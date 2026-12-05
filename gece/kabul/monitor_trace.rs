#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]
#[path = "../../boot/monitor_app.rs"]
mod monitor_app;
#[path = "../../boot/monitor_baseline.rs"]
mod monitor_baseline;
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
#[path = "../../boot/monitor_trace.rs"]
mod monitor_trace;
pub fn guest_ok() -> bool {
    monitor_trace::compare(&[(100, 8), (100, 8), (100, 8), (0, 0)]) == [10, 12, 3]
        && monitor_trace::compare(&[(0, 8); 3]) == [18, 12, 0]
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        assert!(guest_ok());
        assert_eq!(monitor_trace::compare(&[]), [0, 0, 0]);
        assert_eq!(monitor_trace::compare(&[(100, 8); 3]), [10, 12, 2]);
        assert_eq!(
            monitor_trace::compare(&[(100, 8), (100, 0), (0, 1), (0, 3)]),
            [10, 8, 2]
        );
        let trace = vec![(100, 255); 70000];
        assert_eq!(monitor_trace::compare(&trace), [140004, 280000, 69999]);
    }
}
