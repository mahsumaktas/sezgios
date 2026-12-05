#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/compare_replay.rs"]
mod compare_replay;
#[path = "../../boot/page_budget.rs"]
mod page_budget;
#[path = "../../boot/pressure_replay.rs"]
mod pressure_replay;

pub fn guest_ok() -> bool {
    let trace = [(1, 4), (0, 2), (1, -2), (0, -2)];
    compare_replay::difference(4, &trace) == (0, -2, 0)
        && compare_replay::difference(4, &trace[..1]) == (-2, 0, 2)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        assert!(guest_ok());
        use compare_replay::difference;
        let early = [(1, 4), (0, 2)];
        assert_eq!(difference(4, &early[..1]), (-2, 0, 2));
        assert_eq!(difference(4, &early), (0, -2, 0));
        let released = [(1, 4), (0, 2), (1, -2), (0, -2)];
        for _ in 0..2 {
            assert_eq!(difference(4, &released), (0, -2, 0));
        }
        assert_eq!(difference(0, &early), (0, 0, 0));
        assert_eq!(difference(4, &[]), (0, 0, 0));
    }
}
