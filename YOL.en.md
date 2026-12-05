# SezgiOS development sequence

[Türkçe](YOL.md) · [Code map](MAP.en.md) · [Experiment log](GUNLUK.en.md)

The first user exercise is to open a virtual ARM64 board on the MacBook and operate two work queues from its console. After each step, check the output against an independent expectation and preserve it. Keep failed runs and retry with a small correction. Initially, counted work items make the scheduling decision visible.

| Step | Smallest deliverable | Passing observation |
|---|---|---|
| 1 | Run the existing Rust policy on the host. | Tests cover the A, A, B cycle and empty queues. |
| 2 | Produce one Rust image with an entry address. | The ELF header identifies 64-bit Arm and its executable entry. |
| 3 | Start the virtual CPU and write one serial line. | The console emits `SEZGI BOOT 1` and a prompt before receiving any input. |
| 4 | Read one command and respond. | Typing `ping` and pressing Enter produces `pong`. |
| 5 | Recover from an unknown or oversized line. | The console reports the error and accepts a subsequent `ping`. |
| 6 | Enqueue an item in B and select a slot. | An empty reserved A slot makes B wait under the fixed policy. Lending selects the ready B when appropriate. |
| 7 | Stop the virtual board and start fresh. | Queue counts reset. The boot health check rejects a silent test image. |
| 8 | Draw the first solid area on a virtual display. | Pixels sampled from an emulator screenshot match the expected color. |
| 9 | Draw text and queue counts on the display. | Adding a job changes the corresponding count. |
| 10 | Connect the first graphical input event. | A test click adds exactly one job. |
| 11 | Save the first user value to a virtual disk and read it back. | The value and its integrity check survive a restart. |
| 12 | Add a timer interrupt and two real execution contexts. | Both tasks progress and the serial trace confirms their counters. |
| 13a | Allocate one page at a time from a bounded region. | Each page is aligned, lies within bounds and does not overlap earlier allocations. Allocation fails at exhaustion. |
| 13b | Isolate processes and trigger a fault in one. | The other task continues after the fault. |
| 14 | Compare two simple policies under memory pressure. | Latency, lost work and memory cost can be compared on the same workload. A model can then be considered. |
| 15 | Repeat first boot on a physical development board. | Record separate evidence for serial startup, input and reboot. |
| 16 | Test recovery, boot, display and touch in order on a phone. | Each feature produces device-specific evidence. |

Steps 1–7 deliver the interactive console. The later sequence can change with the evidence. The log identifies the latest verified step and the hardware used.

Steps 1–12 passed on the virtual board on 5 December 2026. Six timer interrupts alternated between two EL1 tasks sharing an address space. Step 13a will test single-page allocation and its boundaries. [Serial evidence](kanit/arm64-ilk-001/seri-001/report.json) · [Graphics evidence](kanit/arm64-ekran-001/gorsel-002/report.json) · [QEMU acceptance](kanit/arm64-disk-001/vm-01/report.json) · [IRQ trace](kanit/arm64-gorev-001/vm-02/cold.irq)

The 0.1-alpha plan develops memory, editable notes, named documents, resource monitoring and system-call experiments together. The release gate tests the display, disk and recovery behavior in one image. [Two-month local queue](gece/README.en.md)
