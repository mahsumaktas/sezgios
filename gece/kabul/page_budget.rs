#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/page_budget.rs"]
mod page_budget;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        use page_budget::grant;
        for (shared, cap, used, t, n, expected) in [
            (false, 5, [1, 0], 0, 9, 2),
            (false, 5, [1, 0], 1, 9, 2),
            (true, 5, [1, 0], 1, 9, 4),
            (false, 5, [4, 0], 1, 7, 1),
            (false, 5, [4, 0], 0, 7, 0),
            (true, 5, [1, 0], 0, 1, 1),
            (true, 5, [0, 6], 1, 1, 0),
            (true, 9, [0, 0], 2, 5, 0),
            (true, 0, [0, 0], 0, 8, 0),
            (false, u16::MAX, [0, 0], 0, u16::MAX, 32768),
            (true, u16::MAX, [u16::MAX, 1], 0, 10, 0),
        ] {
            assert_eq!(grant(shared, cap, used, t, n), expected);
        }
    }
}
