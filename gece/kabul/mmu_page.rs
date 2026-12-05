#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#[path = "../../boot/mmu_page.rs"]
mod mmu_page;
pub use mmu_page::data_page;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        for frame in [0, 4096, 0x4012_3000, 0xffff_f000] {
            assert_eq!(data_page(frame, false), Some(frame | 0x0060_0000_0000_0703));
            assert_eq!(data_page(frame, true), Some(frame | 0x0060_0000_0000_0743));
        }
        for bit in (0..12).chain(32..64) {
            assert_eq!(data_page(1 << bit, false), None);
            assert_eq!(data_page(1 << bit, true), None);
        }
    }
}
