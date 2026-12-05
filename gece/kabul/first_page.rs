#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/first_page.rs"]
mod first_page;

pub fn guest_ok() -> bool {
    first_page::first_page(1, 8192) == Some(4096)
        && first_page::first_page(4096, 8191).is_none()
        && first_page::first_page(u64::MAX - 4095, u64::MAX).is_none()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        assert!(guest_ok());
        for (start, end, expected) in [
            (0, 4096, Some(0)), (1, 8192, Some(4096)), (4096, 8191, None),
            (8192, 32768, Some(8192)), (17, 17, None), (8192, 0, None),
            (u64::MAX - 8191, u64::MAX, Some(u64::MAX - 8191)),
            (u64::MAX - 4095, u64::MAX, None), (u64::MAX, u64::MAX, None),
        ] {
            assert_eq!(first_page::first_page(start, end), expected, "{start}..{end}");
        }
    }
}
