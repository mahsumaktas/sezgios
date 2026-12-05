#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/page_rights.rs"]
mod page_rights;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let allowed = [(1, 1), (2, 2), (3, 1), (3, 2), (4, 4), (5, 1), (5, 4)];
        for mask in 0..=255 {
            for access in [0, 1, 2, 3, 4, 5, 6, 7, 8, 255] {
                assert_eq!(
                    page_rights::permits(9, 9, mask, access),
                    allowed.contains(&(mask, access))
                );
                assert!(!page_rights::permits(9, 1, mask, access));
            }
        }
        assert!(!page_rights::permits(0, 0, 1, 1));
    }
}
