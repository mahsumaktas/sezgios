#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/page_offset.rs"]
mod page_offset;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let last = u64::MAX - 4095;
        for (v, p, a, expected) in [
            (8192, 0, 8192, Some(0)),
            (8192, 4096, 12287, Some(8191)),
            (8192, 0, 8191, None),
            (8192, 0, 12288, None),
            (1, 0, 1, None),
            (0, 1, 4, None),
            (last, last, u64::MAX, Some(u64::MAX)),
            (0, last, 4095, Some(u64::MAX)),
            (last, 0, 0, None),
        ] {
            assert_eq!(page_offset::translate(v, p, a), expected);
        }
    }
}
