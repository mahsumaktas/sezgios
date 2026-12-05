#![no_std]
#![forbid(unsafe_code)]

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Queue {
    A,
    B,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Fixed,
    Lend,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Decision {
    pub reserved: Queue,
    pub selected: Option<Queue>,
}

/// Select a queue in the zero-based A,A,B cycle. The caller advances the slot
/// and removes the job. When both queues are empty the selected queue is None.
pub fn decide(policy: Policy, slot_index: usize, a_ready: bool, b_ready: bool) -> Decision {
    let (reserved, ready, other, other_ready) = match slot_index % 3 {
        0 | 1 => (Queue::A, a_ready, Queue::B, b_ready),
        _ => (Queue::B, b_ready, Queue::A, a_ready),
    };
    let selected = if ready {
        Some(reserved)
    } else if policy == Policy::Lend && other_ready {
        Some(other)
    } else {
        None
    };
    Decision { reserved, selected }
}
