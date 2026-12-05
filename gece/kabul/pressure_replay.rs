#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/page_budget.rs"]
mod page_budget;
#[path = "../../boot/pressure_replay.rs"]
mod pressure_replay;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        use pressure_replay::replay;
        let trace = [(1, 4), (0, 2), (1, -2), (0, -2)];
        assert_eq!(replay(false, 4, &trace), (0, 4, 4));
        assert_eq!(replay(true, 4, &trace), (0, 2, 4));
        assert_eq!(replay(false, 4, &[(1, 4)]), (2, 0, 2));
        assert_eq!(replay(false, 4, &[(1, 4), (99, 50)]), (2, 2, 2));
        assert_eq!(replay(true, 0, &[(0, 2), (1, 3)]), (5, 2, 0));
        assert_eq!(
            replay(true, 65535, &[(0, 32767), (0, i16::MIN), (1, 1)]),
            (0, 0, 32767)
        );
        assert_eq!(replay(true, 5, &[]), (0, 0, 0));
        let contention = [(1, 4), (0, 2), (1, 2), (1, -2), (0, -2)];
        assert_eq!(replay(true, 4, &contention), (0, 8, 4));
    }
}
