# SezgiOS 0.1-alpha · Two-month release plan

[Türkçe](README.md)

**Acceptance on 4 February 2027:** boot the virtual ARM64 board on a Mac, edit a note and save two named documents. Close the VM, reopen it and read the right document. The resource monitor and onscreen queues must respond to input. Recover the last valid note. A single kernel image must pass this workflow. A separate ARM64 image tests a system call from user mode.

## Start and use

To pause the active main queue from Finder, double-click [Duraklat.command](../Duraklat.command). Use `./Gece.command --duraklat` from another Terminal for the same action. When it prints `paused`, the runner has stopped and saved its checkpoint. Accepted tasks are preserved. An unfinished model response is generated again on resume. Run [Gece.command](../Gece.command) to continue.

```sh
./Gece.command --onizleme
./Gece.command
./Gece.command --durum
./Gece.command --ac
```

The first command opens the reference preview prepared on this Mac. The second starts the local agents producing the release. The third shows progress. The last opens the accepted product. The window displays the note and counters. Enter text in the Terminal that opened it. Try `set merhaba`, `put ilk`, `list` and `get ilk` in order. The preview and the accepted release have separate virtual disks.

You can also double-click [Gece.command](../Gece.command) in Finder to start the queue. Ctrl+C pauses it. The same command resumes the saved stage. Keep the Mac and Terminal open while it runs. Use `--adet 1` to stop after one further acceptance or `--dakika 90` for a 90-minute session. To leave the interactive VM, press Ctrl+A, then x in Terminal.

## Schedule and acceptance

The period from 5 December 2026 through 4 February 2027 has **35 development tasks and one integrated release test**. Dates are review windows. An eligible task runs immediately. Actual progress depends on available Mac time and the number of fixes and retests. Run `./Gece.command --plan` for every task and its Turkish and English titles.

| Window | Observable outcome |
|---|---|
| 5–11 December | Allocate successive complete aligned pages. Define accepted note text and editor commands. |
| 12–18 December | Check frame ownership. Preserve the note on buffer overflow. Bound monitor inputs. |
| 19–25 December | Combine set, append and clear. Verify the record checksum and the pressure filter independently. |
| 26 December–1 January | Check write permissions, system-call rights and document names. Test pressure-driven budgets and the first storage record. |
| 2–8 January | Detect damaged notes. Track task faults, call accounting and monitor measurements. |
| 9–15 January | Produce named-document and note records. Test quota, fixed budgets and ARM64 page descriptors at boundary values. |
| 16–22 January | Decode a stored document. Run the monitor and replay memory demand. Call the kernel from user mode and return to user mode in a dedicated QEMU image. |
| 23–29 January | Manage four named documents and compare policies on an identical trace. Classify page permission fault records against known examples. |
| 30 January–4 February | Repeat the final policy comparison. Build a single image from accepted sources. Verify the display, interaction, documents, reboot and recovery together. |

The 35 tasks cover memory (10), editing (8), monitoring (8), named documents (4), system calls (3) and page descriptors and fault diagnostics (2). [Release definition](alfa.json) · [Memory](plan.json) · [Notes](tracks/notes.json) · [Monitor](tracks/monitor.json) · [Documents](tracks/files.json) · [System calls](tracks/svc.json) · [MMU](tracks/mmu.json)

## Handoffs

1. Inkling receives the project instructions, required Rust interfaces and accepted dependencies. It supplies the design and one boundary case. If Inkling's answer is unusable, Qwen4 writes the design.
2. Qwen4 writes the assigned Rust module. The draft contains no tests. Large dependencies are represented by their API and source digest. The compiler uses every complete source file.
3. A fresh Qwen4 session reads the draft. The pinned compiler builds for bare-metal ARM64. The fixed acceptance test and the tests of previously accepted modules run in a macOS sandbox. Tasks that require board behavior also verify QEMU serial output.
4. The reviewer receives observed results. An acceptance creates bilingual module notes, code map entries and a local Git commit. Failures feed the next revision. After three failed attempts, independent work proceeds. When nothing else can proceed, the same run opens up to three rounds for stalled tasks. The next invocation retries outstanding work. [Decision](../kararlar/0008-gece-istemi-ve-pencere.en.md)
5. After the final task, the controller builds the product from the accepted Git commit. It tests a private scratch disk and screen in QEMU, then rebuilds from the same sources in a second clean directory. Both images must have identical SHA-256 digests. If the release fails, the next invocation retries it and retains accepted module commits.

## Output and scope

`.sezgios/gece/alfa/RAPOR.md` links to the accepted tree and release evidence. `durum.json` stores the checkpoint, `olaylar.jsonl` the ordered events, and `denemeler/` the model requests, visible replies and compiler logs. Changes, temporary files and disks stay inside the project. Agents use the installed models and toolchain locally. The original two-task pilot and the ten-task memory queue retain their records under `--prova` and `--onceki` respectively.

This alpha is a single-user ARM64 development environment. It supports four named documents of up to 64 bytes of printable ASCII each. The monitor observes note-buffer occupancy and the work queues. An independent QEMU image verifies an EL0 caller can enter the kernel and return. The experiment with hardware-isolated address spaces failed. Process isolation remains an open acceptance criterion. A general process manager, filesystem, networking and a modern web browser are subsequent product decisions. Physical Raspberry Pi and Redmi ports need separate boot, driver and recovery evidence.

**If the alpha lands early**, the next target is to open two separate user applications, stop one while writing in the other, and restart with both documents intact. Larger files and interrupted multi-sector updates follow. These are acceptance goals for the following release. The current command ends when 0.1-alpha passes.
