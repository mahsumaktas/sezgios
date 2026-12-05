#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#[path = "../../boot/svc_permission.rs"]
mod svc_permission;

#[cfg(test)]
mod tests {
    use super::svc_permission::check;

    #[test]
    fn acceptance() {
        for rights in 0..=255 {
            for (number, bit) in [(1, 1), (2, 2)] {
                assert_eq!(check(number, rights), if rights & bit == 0 { Err(-13) } else { Ok(()) });
            }
            for number in [0, 3, 255, (1 << 32) + 1, u64::MAX] {
                assert_eq!(check(number, rights), Err(-38));
            }
        }
    }
}
