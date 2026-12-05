#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#[path = "../../boot/svc_account.rs"]
mod svc_account;

#[cfg(test)]
mod tests {
    use super::svc_account::add;

    #[test]
    fn acceptance() {
        let mut total = 0;
        for (delta, expected) in [(0, 0), (7, 7), (9, 16), (u32::MAX - 17, u32::MAX - 1),
                                  (6, u32::MAX), (1, u32::MAX)] {
            assert_eq!(add(&mut total, delta), expected);
            assert_eq!(total, expected);
        }
    }
}
