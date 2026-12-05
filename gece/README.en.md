# Two months of local SezgiOS development

[Türkçe](README.md)

The plan runs from 5 December 2026 through 4 February 2027. Its ten tasks explore physical-page allocation, permission and fault models, and measurable memory policies. The dates are planning windows. Tasks run as soon as their prerequisites pass and the Mac is available. Completing the queue can take less calendar time.

| Window | Goal |
|---|---|
| 2026-12-05 – 2026-12-11 | **Page boundaries**. Select complete pages in order until the range is exhausted. |
| 2026-12-12 – 2026-12-18 | **Frame ownership**. Release frames after verifying the owner. |
| 2026-12-19 – 2026-12-25 | **Address mapping model**. Translate virtual page offsets into a physical frame. |
| 2026-12-26 – 2027-01-01 | **Access permission model**. Check ownership and read, write and execute permissions. |
| 2027-01-02 – 2027-01-08 | **Fault accounting model**. Track faults and suspension independently for two task records. |
| 2027-01-09 – 2027-01-15 | **Memory pressure policies**. Measure grants under fixed and shared quotas on the same request. |
| 2027-01-16 – 2027-01-22 | **Workload replay**. Measure dropped pages, wait and peak usage on demand traces. |
| 2027-01-23 – 2027-01-29 | **Access model integration**. Combine permissions, translation and fault records and verify the second task can still access its page. |
| 2027-01-30 – 2027-02-04 | **Acceptance replay**. Reproduce the numerical differences between fixed and shared quotas on the same trace. |

## Start, stop and resume

Double-click `Gece.command` or run the first command below from the project. It processes eligible tasks successively in the foreground. Ctrl+C pauses work. Run the same command to resume the last unfinished stage. Keep Terminal open and the Mac awake. The launcher inhibits idle sleep during a run. Power loss, closing the lid and reboot can interrupt processing. After an interruption the last completed checkpoint is available on disk.

```sh
./Gece.command
./Gece.command --durum
./Gece.command --dakika 90
./Gece.command --adet 1
```

The last two examples limit a session to 90 minutes or one more acceptance. `./Gece.command --prova` uses a separate persistent queue for the first two dependent tasks. Add `--durum` to inspect that pilot. [Launcher](../Gece.command) · [Machine-readable plan and acceptance summaries](plan.json)

## How one task advances

1. Inkling receives the exact Rust interface, repository rules and accepted source dependencies. When earlier modules total over 8 KiB, the model receives their verified API contracts and source digests. The compiler always uses their full sources. Inkling supplies a design and a boundary example.
2. Qwen4 creates a draft in a private Git worktree. Its only writable model output is the Rust file named by the task.
3. A fresh Qwen4 review reads the code before execution. The controller builds it with pinned Rust on the bare-metal ARM64 target, runs the fixed acceptance test and the draft’s own tests in a macOS sandbox. The first and last tasks also boot a dedicated QEMU guest. A passing serial marker records the result of the guest-side assertions.
4. The reviewer receives the observed results. On acceptance the controller creates paired module notes, updates both code maps and commits the verified tree. The next task starts from that commit. An unsuccessful attempt records its actual error for the next draft. After three failed attempts in one invocation, other independent tasks can proceed. The next invocation retries outstanding tasks. The queue exits when complete or when every remaining task depends on a blocked task.

The permissions and task faults in the plan are software models. Passing an ARM64 guest test demonstrates that the selected module executes on that virtual CPU. Enabling real process isolation through EL0 and page tables, and booting physical hardware, remain separate milestones.

## Find the output

After the first run, open `.sezgios/gece/ana/RAPOR.md`. It links to the most recent accepted worktree. The JSON checkpoint is `durum.json`, ordered events are in `olaylar.jsonl`, and the model requests, visible replies, compiler reports and serial output are under `denemeler/`. The pilot uses `.sezgios/gece/prova/`. Accepted history is available with `git --git-dir=.sezgios/gece/ana/depo.git log kabul --oneline`. Each acceptance stays in the project’s private Git repository and can be inspected while ordinary development continues in the main checkout.

All task changes and evidence are local to the project. The controller reads the installed toolchain, model runtimes and weights from their existing locations. It passes only selected project text to a loopback model server. Models have no shell, arbitrary file browser or remote API. This setup was built for the configured Apple Silicon Mac.
