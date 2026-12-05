#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/frame_owner.rs"]
mod frame_owner;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let mut s = [2, 0, 0];
        assert_eq!(frame_owner::claim(&mut s, 0), None);
        assert_eq!(frame_owner::claim(&mut s, 1), Some(1));
        assert_eq!(frame_owner::claim(&mut s, 2), Some(2));
        assert_eq!(frame_owner::claim(&mut s, 1), None);
        for (index, owner) in [(1, 2), (usize::MAX, 2), (1, 0)] {
            assert!(!frame_owner::release(&mut s, index, owner));
            assert_eq!(s, [2, 1, 2]);
        }
        assert!(frame_owner::release(&mut s, 1, 1));
        assert!(!frame_owner::release(&mut s, 1, 1));
        assert!(!frame_owner::release(&mut s, 1, 0));
        assert_eq!(frame_owner::claim(&mut s, 255), Some(1));
        assert_eq!(s, [2, 255, 2]);
        assert_eq!(frame_owner::claim(&mut [], 2), None);
    }
}
