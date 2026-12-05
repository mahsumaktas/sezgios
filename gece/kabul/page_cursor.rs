#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/first_page.rs"]
mod first_page;
#[path = "../../boot/page_cursor.rs"]
mod page_cursor;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let mut cursor = 5;
        for p in [4096, 8192, 12288] {
            assert_eq!(page_cursor::take_page(&mut cursor, 16400), Some(p));
            assert_eq!(cursor, p + 4096);
        }
        for _ in 0..2 {
            assert_eq!(page_cursor::take_page(&mut cursor, 16400), None);
            assert_eq!(cursor, 16384);
        }
        for (mut c, end) in [(u64::MAX - 32, u64::MAX), (9, 8)] {
            let original = c;
            assert_eq!(page_cursor::take_page(&mut c, end), None);
            assert_eq!(original, c);
        }
    }
}
