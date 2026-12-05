#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/doc_name.rs"]
mod doc_name;
#[path = "../../boot/doc_pack.rs"]
mod doc_pack;
#[path = "../../boot/note_checksum.rs"]
mod note_checksum;
#[path = "../../boot/note_pack.rs"]
mod note_pack;
#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;
    fn checksum(s: &[u8]) -> u32 {
        s.iter()
            .fold(2166136261u32, |h, b| (h ^ *b as u32).wrapping_mul(16777619))
    }
    fn seal(s: &mut [u8; 512]) {
        let h = checksum(&s[..508]);
        s[508..].copy_from_slice(&h.to_le_bytes());
    }
    fn fixture(name: &[u8], text: &[u8]) -> [u8; 512] {
        let mut inner = [0; 512];
        inner[..5].copy_from_slice(b"SZNT\x01");
        inner[5] = text.len() as u8;
        inner[8..8 + text.len()].copy_from_slice(text);
        seal(&mut inner);
        let mut s = [0; 512];
        s[..4].copy_from_slice(b"SZD1");
        s[4] = name.len() as u8;
        s[5..5 + name.len()].copy_from_slice(name);
        s[20..92].copy_from_slice(&inner[..72]);
        s[92..96].copy_from_slice(&inner[508..]);
        seal(&mut s);
        s
    }
    #[test]
    fn acceptance() {
        for name in [&b"x"[..], b"a123456789_z"] {
            for len in 0..=64 {
                let mut s = [0xee; 512];
                let t = &[b'~'; 64][..len];
                assert!(doc_pack::pack(name, t, &mut s));
                assert_eq!(s, fixture(name, t));
            }
        }
        for (name, text) in [
            (&b"1"[..], &b""[..]),
            (b"ok", b"bad\x7f"),
            (b"ok", &[b' '; 65]),
        ] {
            let mut s = [0xa5; 512];
            assert!(!doc_pack::pack(name, text, &mut s));
            assert_eq!(s, [0xa5; 512]);
        }
    }
}
