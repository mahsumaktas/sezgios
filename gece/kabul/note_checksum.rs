#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_checksum.rs"]
mod note_checksum;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        for (bytes, hash) in [
            (&b""[..], 0x811c9dc5),
            (b"a", 0xe40c292c),
            (b"foobar", 0xbf9cf968),
            (&[0xff, 0, 0x80], 0xa36cd47e),
        ] {
            assert_eq!(note_checksum::checksum(bytes), hash);
        }
    }
}
