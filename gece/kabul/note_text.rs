#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        assert!(note_text::valid(b""));
        assert!(note_text::valid(&[b' '; 64]));
        assert!(!note_text::valid(&[b' '; 65]));
        for byte in 0..=255 {
            assert_eq!(note_text::valid(&[b'A', byte]), (32..=126).contains(&byte));
        }
    }
}
