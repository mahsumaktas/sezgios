#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/doc_name.rs"]
mod doc_name;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn acceptance() {
        for b in 0..=255u8 {
            assert_eq!(doc_name::valid(&[b]), b.is_ascii_lowercase());
            assert_eq!(
                doc_name::valid(&[b'a', b]),
                b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_'
            );
        }
        for n in 0..=20 {
            assert_eq!(doc_name::valid(&[b'z'; 20][..n]), (1..=12).contains(&n));
        }
    }
}
