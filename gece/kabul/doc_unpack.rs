#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/doc_name.rs"]
mod doc_name;
#[path = "../../boot/doc_unpack.rs"]
mod doc_unpack;
#[path = "../../boot/note_checksum.rs"]
mod note_checksum;
#[path = "../../boot/note_text.rs"]
mod note_text;
#[path = "../../boot/note_unpack.rs"]
mod note_unpack;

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
    fn rejects(s: &[u8; 512]) {
        let mut name = [0xab; 12];
        let mut text = [0xcd; 64];
        assert_eq!(doc_unpack::unpack(s, &mut name, &mut text), None);
        assert_eq!(name, [0xab; 12]);
        assert_eq!(text, [0xcd; 64]);
    }
    #[test]
    fn acceptance() {
        for key in [&b"a"[..], b"a123456789_z"] {
            for n in 0..=64 {
                let t = &[b'~'; 64][..n];
                let mut name = [0xaa; 12];
                let mut text = [0xdd; 64];
                assert_eq!(
                    doc_unpack::unpack(&fixture(key, t), &mut name, &mut text),
                    Some((key.len(), n))
                );
                assert_eq!(&name[..key.len()], key);
                assert!(name[key.len()..].iter().all(|&b| b == 0));
                assert_eq!(&text[..n], t);
                assert!(text[n..].iter().all(|&b| b == 0));
            }
        }
        let s = fixture(b"a", b"ok");
        for i in 0..512 {
            let mut bad = s;
            bad[i] ^= 1;
            rejects(&bad);
        }
        for (i, b) in [
            (0, 0),
            (4, 255),
            (4, 0),
            (5, b'!'),
            (6, 33),
            (17, 1),
            (20, 0),
            (25, 65),
            (28, 0),
            (92, 0x35),
            (96, 42),
            (507, 1),
        ] {
            let mut bad = s;
            bad[i] = b;
            seal(&mut bad);
            rejects(&bad);
        }
        rejects(&[0; 512]);
    }
}
