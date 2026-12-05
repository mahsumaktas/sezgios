#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/doc_name.rs"]
mod doc_name;
#[path = "../../boot/doc_slot.rs"]
mod doc_slot;

#[cfg(test)]
mod tests {
    use super::*;
    fn key(name: &[u8]) -> [u8; 12] {
        let mut key = [0; 12];
        key[..name.len()].copy_from_slice(name);
        key
    }
    #[test]
    fn acceptance() {
        let mut entries = [[0xff; 12], [0; 12], key(b"abc"), key(b"abcd")];
        for create in [false, true] {
            assert_eq!(doc_slot::select(&entries, b"abc", create), Ok(2));
            assert_eq!(doc_slot::select(&entries, b"abcd", create), Ok(3));
            assert_eq!(doc_slot::select(&entries, b"_x", create), Err(4));
        }
        assert_eq!(doc_slot::select(&entries, b"a", false), Err(1));
        assert_eq!(doc_slot::select(&entries, b"a", true), Ok(1));
        entries[1] = key(b"abc");
        for c in [false, true] {
            assert_eq!(doc_slot::select(&entries, b"abc", c), Err(3));
        }
        assert_eq!(doc_slot::select(&entries, b"other", true), Err(2));
        assert_eq!(doc_slot::select(&[[0; 12]; 4], b"a", true), Ok(0));
    }
}
