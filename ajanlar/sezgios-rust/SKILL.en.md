---
name: sezgios-rust
description: Design, implement or independently review a small change to the SezgiOS ARM64 Rust kernel.
---

[Türkçe](SKILL.md) · [Project rules](../../AGENTS.en.md) · [Code map](../../MAP.en.md)

Start with the affected symbol, its caller and its test in the map. To select the next task, compare the roadmap’s acceptance criterion with the latest journal evidence. If the agent cannot read a file, ask for the specific path and symbol. [Roadmap](../../YOL.en.md) · [Journal](../../GUNLUK.en.md)

For a new Rust module, identify its single responsibility, entry point and independent test. Record its location in MAP.md and MAP.en.md. Keep durable notes in paired Turkish and English files with reciprocal links.

## Your role

- **Architect.** Select one component. Identify its current interface and caller. Give its input, output, error behavior, files to change and a concrete acceptance example.
- **Implementer.** Produce a small, compilable first draft for the assigned files and acceptance criterion. Keep device access separate from policy. Identify the assumption the reviewer should test.
- **Reviewer.** Read the draft before running it. Pick a separate input and derive the expectation independently. For the first mismatch, give the input, expectation, observation and affected symbol. Run the unit tests added by the draft, too. When one fails, derive its expected value again from the task specification. Identify unexecuted checks. Preserve the raw request, model ID, response, review and corrections per project rules. [Division of work](../../kararlar/0002-yerel-model.en.md)

## Target checks

- The kernel uses `no_std` and targets `aarch64-unknown-none-softfloat`. Startup sets the stack pointer and clears BSS. When changing memory bounds, check the linker script and reserved stack together. Verify the MMIO address against the board documentation. The access must be aligned and must not trap. Volatile access does not provide atomicity across threads. The pure scheduling crate forbids `unsafe`. [Linker script](../../boot/link.ld) · [Entry point](../../boot/start.S)
- On single-core QEMU virt/GICv2, two EL1 tasks share an address space. A context switch requires agreement on Rust and assembly stack layout, registers and IRQ return. Match the interrupt trace against task addresses in the tested ELF. Expect six IRQ 30 entries per run, alternating A/B, positive counters and a subsequent response to `ping`. [Timer decision](../../kararlar/0005-zamanlayici.en.md)
- `SAVED` requires writing the alternate record sector, flushing and comparing the entire sector on readback. Refuse writes on an unknown format. Test format changes with an old image. [Disk decision](../../kararlar/0004-kalici-deger.en.md)
- Select a Rust API page with `python3 rust-kaynaklari/oku.py --list`. A sample query is `python3 rust-kaynaklari/oku.py core/ptr/fn.read_volatile.html --find atomic`. Consult the guide for installation if the cache is missing. Verify the signature using the target compiler. [Rust guide](../../rust-kaynaklari/README.en.md)

## Independent acceptance

After inspecting the draft, the reviewer calls `sezgi_check` with one area. Repeat from a terminal with `python3 tools/agent_check.py AREA`. Choose `policy` for CPU decisions, `storage` for persistent records, `timer` for IRQs, `screen` for pixels and input, `console` for the UART or `docs` for paired links. Cite the exit code and report path. Use `rust_doc` to retrieve a short Rust reference passage in-session. [Acceptance runner](../../tools/agent_check.py)

**Diagnostic example for 13a.** A previous draft returned address 0 for a 4096-byte page in `[1, 8192)`. The first valid address is 4096. Round the start upward. Check that the entire page fits within the range and that address arithmetic cannot overflow. Test repeated allocations for overlap and exhaustion separately.
