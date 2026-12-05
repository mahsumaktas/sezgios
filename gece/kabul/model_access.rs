#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/fault_account.rs"]
mod fault_account;
#[path = "../../boot/model_access.rs"]
mod model_access;
#[path = "../../boot/page_offset.rs"]
mod page_offset;
#[path = "../../boot/page_rights.rs"]
mod page_rights;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        use model_access::access;
        let (mut c, mut h) = ([0, 0], [false, false]);
        let a = (1, 4096, 8192, 3);
        let b = (2, 4096, 16384, 5);
        assert_eq!(access(&mut c, &mut h, usize::MAX, a, 4096, 1), None);
        assert_eq!(access(&mut c, &mut h, 0, a, 4097, 2), Some(8193));
        assert_eq!(access(&mut c, &mut h, 0, b, 4097, 1), None);
        assert_eq!((c, h), ([1, 0], [false, false]));
        assert_eq!(access(&mut c, &mut h, 0, a, 8192, 1), None);
        assert_eq!(access(&mut c, &mut h, 0, a, 4096, 1), None);
        assert_eq!(access(&mut c, &mut h, 1, b, 8191, 4), Some(20479));
        assert_eq!((c, h), ([2, 0], [true, false]));
        assert_eq!(access(&mut c, &mut h, 1, b, 4096, 2), None);
        assert_eq!((c, h), ([2, 1], [true, false]));
    }
}
