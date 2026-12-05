#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_checksum.rs"]
mod note_checksum;
#[path = "../../boot/note_pack.rs"]
mod note_pack;
#[path = "../../boot/note_record.rs"]
mod note_record;
#[path = "../../boot/note_text.rs"]
mod note_text;
#[path = "../../boot/note_unpack.rs"]
mod note_unpack;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let mut expected = [b' '; 64];
        for (i, b) in expected.iter_mut().enumerate() {
            *b += i as u8;
        }
        for n in 0..=64 {
            let mut disk = [0x81; 512];
            assert!(note_record::encode(&expected[..n], &mut disk));
            let mut reopened = [0xab; 64];
            assert_eq!(note_record::decode(&disk, &mut reopened), Some(n));
            assert_eq!(&reopened[..n], &expected[..n]);
            assert!(reopened[n..].iter().all(|&v| v == 0));
        }
        let mut out = [0xcd; 64];
        assert_eq!(note_record::decode(&[0; 512], &mut out), None);
        assert_eq!(out, [0xcd; 64]);
    }
    #[test]
    fn detects_single_bit_damage_and_preserves_previous_state() {
        let mut disk = [0; 512];
        assert!(note_record::encode(b"boot memo!", &mut disk));
        let saved = disk;
        assert!(!note_record::encode(b"bad\x1b", &mut disk));
        assert_eq!(disk, saved);
        for i in 0..512 {
            let mut damaged = saved;
            damaged[i] ^= 1 << (i % 8);
            let mut out = [0xaa; 64];
            assert_eq!(note_record::decode(&damaged, &mut out), None, "byte {i}");
            assert_eq!(out, [0xaa; 64]);
        }
    }
}
