use sezgi_scheduler::{decide, Policy, Queue};

#[test]
fn both_empty_is_idle_even_at_the_largest_index() {
    for policy in [Policy::Fixed, Policy::Lend] {
        assert_eq!(decide(policy, usize::MAX, false, false).selected, None);
    }
}

#[test]
fn lending_a_slot_preserves_the_fixed_cycle() {
    for (slot, reserved) in [Queue::A, Queue::A, Queue::B, Queue::A]
        .into_iter()
        .enumerate()
    {
        let decision = decide(Policy::Lend, slot, false, true);
        assert_eq!(decision.reserved, reserved);
        assert_eq!(decision.selected, Some(Queue::B));
    }
    assert_eq!(decide(Policy::Fixed, 0, false, true).selected, None);
}
