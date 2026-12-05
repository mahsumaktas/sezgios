#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/fault_account.rs"]
mod fault_account;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let (mut c, mut h) = ([1, 254], [false, false]);
        assert!(!fault_account::fault(&mut c, &mut h, usize::MAX, 1));
        assert!(!fault_account::fault(&mut c, &mut h, 0, 0));
        assert!(fault_account::fault(&mut c, &mut h, 0, 3));
        assert_eq!((c, h), ([2, 254], [false, false]));
        assert!(fault_account::fault(&mut c, &mut h, 0, 3));
        assert!(!fault_account::fault(&mut c, &mut h, 0, 3));
        assert_eq!((c, h), ([3, 254], [true, false]));
        assert!(fault_account::fault(&mut c, &mut h, 1, 255));
        assert_eq!((c, h), ([3, 255], [true, true]));
        h[1] = false;
        assert!(fault_account::fault(&mut c, &mut h, 1, 2));
        assert_eq!((c, h), ([3, 255], [true, true]));
    }
}
