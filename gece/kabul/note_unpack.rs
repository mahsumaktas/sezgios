#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_checksum.rs"]
mod note_checksum;
#[path = "../../boot/note_text.rs"]
mod note_text;
#[path = "../../boot/note_unpack.rs"]
mod note_unpack;

#[cfg(test)]
mod tests {
    use super::*;

    fn seal(sector: &mut [u8; 512]) {
        let hash = sector[..508].iter().fold(2166136261u32, |h, &b| {
            (h ^ u32::from(b)).wrapping_mul(16777619)
        });
        sector[508..].copy_from_slice(&hash.to_le_bytes());
    }
    #[test]
    fn acceptance() {
        let mut good = [0; 512];
        good[..6].copy_from_slice(b"SZNT\x01\x02");
        good[8..10].copy_from_slice(b"Hi");
        seal(&mut good);
        let mut out = [0xaa; 64];
        assert_eq!(note_unpack::unpack(&good, &mut out), Some(2));
        assert_eq!(&out[..2], b"Hi");
        assert_eq!(out[2..], [0; 62]);
        for (index, byte) in [
            (0, 0),
            (4, 2),
            (5, 65),
            (5, 255),
            (6, 1),
            (7, 2),
            (8, 31),
            (9, 127),
            (10, 1),
            (71, 1),
            (72, 1),
            (507, 1),
        ] {
            let mut invalid = good;
            invalid[index] = byte;
            seal(&mut invalid);
            out.fill(0xde);
            assert_eq!(note_unpack::unpack(&invalid, &mut out), None);
            assert_eq!(out, [0xde; 64]);
        }
        for invalid in [[0; 512], {
            good[508] ^= 1;
            good
        }] {
            out.fill(0xde);
            assert_eq!(note_unpack::unpack(&invalid, &mut out), None);
            assert_eq!(out, [0xde; 64]);
        }
    }
}
