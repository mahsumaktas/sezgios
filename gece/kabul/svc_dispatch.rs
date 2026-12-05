#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#[path = "../../boot/svc_permission.rs"]
mod svc_permission;
#[path = "../../boot/svc_account.rs"]
mod svc_account;
#[path = "../../boot/svc_dispatch.rs"]
mod svc_dispatch;

pub use svc_dispatch::dispatch;

pub fn guest_ok() -> bool {
    let mut total = 17;
    dispatch(1, 1, &mut total, 88) == 17 && total == 17
        && dispatch(2, 1, &mut total, 99) == -13 && total == 17
        && dispatch(256, 3, &mut total, 99) == -38 && total == 17
        && dispatch(2, 2, &mut total, u32::MAX) == i64::from(u32::MAX)
        && total == u32::MAX
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        assert!(guest_ok());
        for rights in 0..=255 {
            for (number, expected) in [
                (1, if rights & 1 == 0 { -13 } else { 9 }),
                (2, if rights & 2 == 0 { -13 } else { 14 }),
                ((1 << 32) + 2, -38),
            ] {
                let mut total = 9;
                assert_eq!(dispatch(number, rights, &mut total, 5), expected);
                assert_eq!(total, if expected == 14 { 14 } else { 9 });
            }
        }
    }
}
