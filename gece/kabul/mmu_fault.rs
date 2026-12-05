#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#[path = "../../boot/mmu_page.rs"]
mod mmu_page;
#[path = "../../boot/mmu_fault.rs"]
mod mmu_fault;
pub use mmu_fault::denied_read;
pub use mmu_page::data_page;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let address = 0x1234_abcd;
        let valid = (0x24 << 26) | 15;
        assert!(denied_read(valid, address, address));
        assert!(!denied_read(valid, address + 1, address));
        for bit in 0..64 {
            let significant = bit <= 10 || (26..32).contains(&bit);
            assert_eq!(denied_read(valid ^ (1 << bit), address, address), !significant);
        }
    }
}
