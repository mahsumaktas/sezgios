#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_checksum.rs"]
mod note_checksum;
#[path = "../../boot/note_pack.rs"]
mod note_pack;
#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        for (payload, hash) in [
            (&b""[..], 0x94c81e13u32),
            (b"Hi", 0x1c57b9ee),
            (&[b'~'; 64], 0x5104d8d3),
        ] {
            let mut wanted = [0; 512];
            wanted[..5].copy_from_slice(b"SZNT\x01");
            wanted[5] = payload.len() as u8;
            wanted[8..8 + payload.len()].copy_from_slice(payload);
            wanted[508..].copy_from_slice(&hash.to_le_bytes());
            let mut actual = [0xea; 512];
            assert!(note_pack::pack(payload, &mut actual));
            assert_eq!(actual, wanted);
        }
        for invalid in [&[b'x'; 65][..], b"bad\x7f"] {
            let mut sector = [0x55; 512];
            assert!(!note_pack::pack(invalid, &mut sector));
            assert_eq!(sector, [0x55; 512]);
        }
    }
}
