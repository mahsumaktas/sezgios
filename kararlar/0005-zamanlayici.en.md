# 0005 · Timer-driven task switching

[Türkçe](0005-zamanlayici.md)

**Date** 5 December 2026 · **Status** Accepted

On the single-core QEMU Cortex-A53 (virt-10.0, GICv2), `tasks` arms the EL1 physical timer for a nominal 5 ms per interrupt. A bounded run lets us check preemption and confirm the console accepts commands again. Both Rust tasks run at EL1 in the same address space, each with its own 2 KiB stack. [Board device tree](../kanit/arm64-gorev-001/kart.json)

The IRQ vector saves the interrupted registers and return state on the current stack, acknowledges IRQ 30, rearms the timer and calls the Rust policy. The policy alternates tasks until the sixth interrupt, when it returns control to the console. The acceptance test requires two positive iteration counts and compares QEMU’s interrupted instruction addresses with the task symbol ranges in the tested ELF. Counter values vary with timing. [QEMU acceptance](../kanit/arm64-gorev-001/vm-02/report.json)

To change the switching policy, update `timer_next` and the expected order in the acceptance test. Changes to the stack layout or target ABI also require reviewing the assembly context frame. [Policy and tasks](../boot/timer.rs) · [Context switch](../boot/timer_vectors.S) · [Test](../tools/test_tasks.py)
