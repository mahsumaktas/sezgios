#![no_std]
#![forbid(unsafe_code)]

use core::mem::DropGuard;

// A returned error drops the guard and restores the byte.
pub fn update(slot: &mut u8, proposed: u8, accept: bool) -> Result<(), ()> {
    let previous = *slot;
    let mut guard = DropGuard::new(slot, move |byte| *byte = previous);
    **guard = proposed;
    if !accept {
        return Err(());
    }
    DropGuard::dismiss(guard);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::update;

    #[test]
    fn rejected_change_restores_original_byte() {
        let mut slot = 7;
        assert_eq!(update(&mut slot, 29, false), Err(()));
        assert_eq!(slot, 7);
    }

    #[test]
    fn accepted_change_keeps_new_byte() {
        let mut slot = 7;
        assert_eq!(update(&mut slot, 29, true), Ok(()));
        assert_eq!(slot, 29);
    }
}
