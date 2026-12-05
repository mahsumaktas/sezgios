# Project log

[Türkçe](GUNLUK.md)

## 5 December 2026 · Getting started

We created a local repository to investigate how a system can adjust its resources as its workload changes. Our first question was whether someone else could inspect an experiment’s source files, follow its decisions, see what went wrong and verify a repeat run. [Decision 0001](kararlar/0001-kayit-temeli.en.md)

| Run | Observation | Evidence |
|---|---|---|
| First successful run | Eight jobs finished in nine time slices. The eighth slice was reserved for A. A was empty, and B3 waited its turn. | [All nine decisions](kosular/20261204T232839Z-133538239a37/ciktilar/kararlar.jsonl) · [Input and version details](kosular/20261204T232839Z-133538239a37/baslangic.json) |
| Deliberate failure | We expected zero idle slices and measured one. The experiment recorded both values and exited with code 1. | [Error message](kosular/20261204T232839Z-6aa26d927350/stderr.log) · [Run summary](kosular/20261204T232839Z-6aa26d927350/ozet.json) |
| Repeat of the first run | With the archived code and input, the log of all nine decisions and the results file matched the originals byte for byte. | [Origin of the repeat run](kosular/20261204T232843Z-3aa08fb7b4bf/baslangic.json) · [Result](kosular/20261204T232843Z-3aa08fb7b4bf/ciktilar/sonuc.json) |

We verified the SHA-256 hashes of 11 files in each of the three runs. The first event log shows the four stages the recorder tracked and when each occurred. [First event log](kosular/20261204T232839Z-133538239a37/olaylar.jsonl)

We cloned the repository into a clean directory. All six tests passed, and all three archived runs passed verification. A fresh run in the clean copy also reproduced the first run’s decisions and results byte for byte. [Commands and output](kanit/ilk-temiz-kopya.txt)

**Next experiment.** Give a slice to B when A is empty and B has work. Use the same input to compare the total number of slices and the time each job spends waiting. With a second input, check whether each queue retains its fixed share while both have work.

## 5 December 2026 · SezgiOS and the local model’s first code

We began using SezgiOS as the project’s working name. Inkling wrote an experiment that lends an idle CPU slice to the other queue. The first complete draft produced the expected total slice counts but ran the jobs in the wrong order. Inkling revised the code after Codex reviewed it. During acceptance testing, a further test caught a misleading log entry. [Generation and review record](kanit/yerel-model-001/INCELEME.en.md)

| Jobs ready at the same time | Fixed A,A,B cycle | Lend idle slices | Evidence |
|---|---|---|---|
| 5 in A, 3 in B | 9 slices, total wait of 29 slices | 8 slices, total wait of 28 slices | [Result](kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/sonuc.json) · [Wait for each job](kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/kararlar.jsonl) |
| 4 in A, 2 in B | 6 slices, total wait of 15 slices | 6 slices, total wait of 15 slices | [Result](kosular/20261204T235448Z-eebf365e1585/ciktilar/sonuc.json) |

With the first input, only B3 ran earlier, by one slice. With the second input, both policies ran every job in the same slice. Ten tests passed on two Python versions. The repeat run reproduced the decision log and the results file byte for byte. [Test output](kanit/yerel-model-001/kabul.txt) · [Repeat run record](kosular/20261204T235453Z-64d0bdf37500/baslangic.json)

**Next question.** If a job arrives in B after the run begins, how many slices does it wait from the moment it arrives? The next experiment could measure this with a separate input.

## 5 December 2026 · Finding and testing modules independently

All eight project notes now have Turkish and English editions. The code map links each component to its entry point and test. During acceptance testing, the default Python search listed six active files. Searching the archives explicitly surfaced 27 additional Python copies. [Code map](MAP.en.md) · [Language and module decision](kararlar/0003-moduller-ve-diller.en.md)

The local Inkling model wrote queue selection as a standalone function. Codex documented its precondition, integrated it with the simulation and tested that it selects a queue without mutating either queue. The decisions and results on two workloads matched the previous version byte for byte. Fourteen tests passed on Python 3.9.6 and 3.15.2. [Model input and response](kanit/yerel-model-002/uretim.json) · [Commands and evidence](kanit/yerel-model-002/kabul.txt)

## 5 December 2026 · First system component running in Rust

Inkling wrote the first `no_std` Rust draft of the CPU slot selection rule. Codex simplified repeated queue matching, documented the interface and added the host-side comparison example. The module requires no external packages, file access or allocator. [Source](crates/scheduler/src/lib.rs) · [Model input and response](kanit/yerel-model-003/uretim.json)

Two Rust tests and 15 tests launched from Python passed from a clean source copy. The parity test compared the reserved queue, selected queue, job, slot number and wait on every slot across 28 queue pairs and two policies. All 56 scenarios matched. The build and run used an ARM64 macOS host. Standalone OS boot still requires a separate test. [Acceptance output](kanit/yerel-model-003/kabul.txt)

## 5 December 2026 · Timing Rust and Python scheduling decisions

**Question.** How do the costs of queue selection, generating a reason and logging each decision vary across the two languages? We expected the timing ratio to narrow as logging took a larger share of the work.

The host was an Apple M5 running CPython 3.15.2 and Rust 1.100.0 with an optimized `release` build. The same 150,000 fixed-seed inputs covered two policies and three valid queue states. The inputs were in memory before timing began. Each scenario had one warm-up pair followed by 12 measured pairs in alternating order. The experiment was run twice. The table reports median wall-clock time for 150,000 decisions across 24 samples per language. Compilation, process startup, input loading and verification were outside the timed region.

| Scenario | Rust | Python | Python time / Rust time |
|---|---:|---:|---:|
| Queue selection | 0.161 ms | 20.17 ms | 125.2 |
| Selection and the same Turkish reason | 5.09 ms | 25.82 ms | 5.07 |
| Selection, reason and a file write per line | 295.19 ms | 359.46 ms | 1.22 |

The first row calls Rust's `decide` directly and measures an equivalent selection-only version of the Python reference. The other rows call the existing Python `choose_queue` and generate the same explanation in Rust. The complete output decision sequence from every timed sample matched the Python reference. Each 7,999,462-byte UTF-8 trace in the last row had the same SHA-256 digest. Each line flushed the userspace buffer. The benchmark did not call `fsync`. Rust took less time in all 24 selection pairs and in 21 of the file-writing pairs.

This measures throughput over ready inputs. Interrupt response time, battery consumption and OS boot time each require a separate measurement. Reproduce from the repository root with `python3 kanit/rust-python-zaman-001/bench.py`. [Benchmark driver](kanit/rust-python-zaman-001/bench.py) · [Rust timing loop](crates/scheduler/examples/time_policy.rs) · [First series](kanit/rust-python-zaman-001/ham.json) · [Second series](kanit/rust-python-zaman-001/tekrar.json)

## 5 December 2026 · Offline Rust references for agents

We verified the official manual matching the installed 1.100.0 compiler and the published source of three crates. Fourteen page lookups ran offline. The large files stay local. A fresh checkout can retrieve the same contents through the installer. [Rust guide](rust-kaynaklari/README.en.md) · [Integrity and lookup record](kanit/rust-kaynaklari-001/kabul.json)

Local Inkling answered the same ARM64 question first without a reference, then with a manually selected excerpt. The score went from 3/4 to 4/4. The difference was Rust's default linker, `lld`. In a separate task we requested `no_std` Rust code. Both first attempts failed to compile. The response with documentation called `dismiss` as a method. Codex corrected the example and its commit and rollback tests passed. Each task used one model and a fixed seed. [Question and scoring](kanit/rust-kaynaklari-001/ajan.json) · [Code, prompts and diagnostics](kanit/rust-kaynaklari-001/kod.json) · [Working example](rust-kaynaklari/ornekler/drop_guard.rs)

## 5 December 2026 · External Rust knowledge pack

We checked the integrity of all 2,612 files and added 247 files from five sections to the local references. Four files matched pinned upstream revisions. The installed compiler reported E0277 in the pack’s async example and accepted the corrected signature. [Review and usage](rust-kaynaklari/paket-2026-12-05.en.md) · [Evidence](kanit/rust-paket-001/inceleme.json)

## 5 December 2026 · First ARM64 boot and interactive console

We tested the A, A, B policy on the host, then verified the ELF entry address and the virtual board's serial port. The Rust image printed its boot line and prompt before any input. Homebrew also upgraded glib and zstd when installing QEMU. [Baseline](kanit/arm64-ilk-001/baslangic.json) · [Board](kanit/arm64-ilk-001/kart.json) · [Tools](kanit/arm64-ilk-001/araclar.txt) · [ELF](kanit/arm64-ilk-001/imaj.json) · [First boot](kanit/arm64-ilk-001/ilk-acilis.json)

The virtual board passed checks for command input, line limits, both scheduling policies and cold boot reset. A silent image failed the boot health check as expected. We corrected a local model draft that could interpret the end of an oversized line as a new command. A real terminal test exposed an extra carriage return on the host. This version represents queue entries as counters and advances the policy with `next`. [Serial checks](kanit/arm64-ilk-001/seri-001/report.json) · [Guest model draft](kanit/arm64-ilk-001/yerel-model.json) · [Host model draft](kanit/arm64-ilk-001/host-model.json) · [Development sequence](YOL.en.md)

## 5 December 2026 · First graphical display and click

Rust code draws the 640×480 guest display. The first run checked the background, both button colors and the bitmap digits pixel by pixel. The board uses ramfb for output and a virtio tablet for clicks. The scheduling policy, graphical window and serial console share the same two counters. The prototype polls devices while waiting for input. [First run](kanit/arm64-ekran-001/gorsel-001/report.json) · [Display draft](kanit/arm64-ekran-001/yerel-model.json) · [Test draft](kanit/arm64-ekran-001/test-model.json)

A click on the first pixel of the A button rounded one pixel outside it. After the fix, real QEMU input exercised held presses, blank areas, button edges and repeated clicks. Final acceptance observed A/B counts 0/0, 1/0, 1/1 and 2/1. The Mac launcher opened the graphical configuration with a responding console and a working exit shortcut. [Boundary fix and raw inputs](kanit/arm64-ekran-001/pointer-model.json) · [Final graphics run](kanit/arm64-ekran-001/gorsel-002/report.json) · [Mac launcher](kanit/arm64-ekran-001/mac-pencere.json) · [Repeated serial tests](kanit/arm64-ekran-001/seri-tekrar/report.json)

A clean source checkout reproduced both images and all four screenshots byte for byte. The host also passed 24 Python tests and two Rust policy tests. [Clean checkout record](kanit/arm64-ekran-001/temiz-kopya.json)

## 5 December 2026 · First user value on the virtual disk

In the first run, `load` returned `ERR command`. The new image saved 42. After `SAVED 42`, the test killed QEMU and the restarted guest returned `VALUE 42`. The acceptance test compared the disk bytes against an independent expectation. On the second Mac launcher run the value was also 42 and the queues were 0/0. [First run](kanit/arm64-disk-001/vm-00/report.json) · [QEMU acceptance](kanit/arm64-disk-001/vm-01/report.json) · [Mac launcher](kanit/arm64-disk-001/mac-baslatici.json)

A clean checkout rebuilt both images. Across 12 QEMU processes, 41 serial console checks and 12 whole-disk comparisons passed. [Clean checkout record](kanit/arm64-disk-001/temiz-kopya.json)

## 5 December 2026 · Two tasks preempted by the timer

The baseline returned `ERR command` for `tasks`. The first working image used assembly workers. The accepted image uses Rust for both workers and the switching policy. The test ran twice in one boot and once after a fresh boot. In the cold run QEMU recorded IRQ 30 six times. The interrupted instruction alternated between `0x400835d0` in A and `0x400835ec` in B. The guest counted 262449 iterations for A and 273906 for B, then answered `ping` and read back disk value 73. [Baseline](kanit/arm64-gorev-001/vm-00/report.json) · [Assembly run](kanit/arm64-gorev-001/vm-01/report.json) · [QEMU acceptance](kanit/arm64-gorev-001/vm-02/report.json) · [IRQ trace](kanit/arm64-gorev-001/vm-02/cold.irq) · [Serial console](kanit/arm64-gorev-001/vm-02/cold.serial)

Masking the timer produced zero IRQs and `ERR tasks timer timeout`. Keeping A selected produced six IRQs and `ERR tasks task stalled`. Both guests answered `ping` afterward. [Negative controls](kanit/arm64-gorev-001/olumsuz-02/report.json)

The first clean-checkout launcher test timed out waiting for exit after saving 92. The revised test read the pseudo-terminal while sending Ctrl+A and then x. Both launches exited with status 0. The second launch read back 92 and ran `tasks` again. [First attempt](kanit/arm64-gorev-001/temiz-kopya.json) · [Clean checkout and Mac launcher](kanit/arm64-gorev-001/temiz-kopya-02.json)

## 5 December 2026 · Local Rust agents

We introduced the same scheduling regression in two separate source copies and ran Pi Coding Agent 1.8.0 for acceptance. Qwen3.8-27B read and fixed `decide` on the first request. Inkling-2-Mini called an unavailable tool and reached the response limit on two attempts. It fixed the regression when given the file, symbol and `read` → `edit` sequence. Both repairs passed the independent Rust tests and the 56-case Rust/Python comparison. We also verified that the 28 relevant source and test files matched the prior commit byte for byte. [Preregistered task](kanit/yerel-ajan-001/deney.json) · [Tool calls, initial failures and independent results](kanit/yerel-ajan-001/zamanlama.json)

Inkling’s first local service identity check returned `False` for every input. The accepted implementation checks for the expected ID in the response’s model list. [Raw draft](kanit/yerel-ajan-001/yerel-taslak.json) · [Service tests](tests/test_local_backend.py)

In the architect role, Inkling looked up the local Rust documentation and explained that volatile access does not provide atomicity. We added the requirement that the address be valid for the device to the role instructions. The initial Qwen review ended after a long read with one output token. We repeated the same Turkish request with paginated reads and local token counting. Qwen read all 143 lines in five calls, ran the `timer` check and returned the actual report path. All six acceptance areas and 39 Python tests passed. [Session results](kanit/yerel-ajan-001/kabul.json) · [QEMU test](kanit/yerel-ajan-001/qemu-inceleme.json) · [Serial output](kanit/yerel-ajan-001/qemu/cold.serial)

We repeated the original request unchanged in a fresh broken checkout using the final configuration. Inkling read the file in two parts and edited it without a further hint. The initial test failed with exit code 101 and all 56 input combinations passed after the edit. This result applies to the small task tested. [Final Inkling replay](kanit/yerel-ajan-001/son-tekrar.json)

## 5 December 2026 · Four local models for Rust development

Qwen4-35B-A3B and Ternary-Bonsai-2.5-27B were installed on the 32 GiB M5 Mac. Four Pi agent profiles ran 12 first attempts against frozen inputs. Qwen4 became the default for implementation and review, and Inkling for architecture. The Qwen4 and Bonsai functions passed 246 independent inputs on the ARM64 target. Two expectations in Qwen4’s own first-draft unit tests were wrong. Bonsai’s Turkish note was written in English. [Selection rationale](kararlar/0007-model-secimi.en.md) · [Comparison](kanit/yerel-modeller-002/sonuc.json) · [File verification](kanit/yerel-modeller-002/dosyalar.json)

Each profile’s tool calls, final answers and source changes were recorded separately. [Qwen4](kanit/yerel-modeller-002/qwen4.json) · [Inkling](kanit/yerel-modeller-002/inkling.json) · [Bonsai](kanit/yerel-modeller-002/bonsai.json) · [Qwen3.8](kanit/yerel-modeller-002/qwen.json)

## 5 December 2026 · The first two tasks of the two-month queue

Inkling designed both modules. Qwen4 wrote the Rust and reviewed it in separate sessions. The first module found the first full page in an address range. Eleven tests passed on the host Mac, and the module emitted a success marker on a virtual ARM64 board. The second module called the first to allocate consecutive pages. We sent SIGTERM after the code was written. The same command resumed at source review in the same worktree. Nineteen tests passed, including the earlier module’s tests. Relaunching the completed pilot emitted no new events. The main queue is ready for its first user-initiated run. [Plan](gece/README.en.md) · [Trial records](kanit/gece-001/sonuc.json) · [Source changes for both modules](kanit/gece-001/moduller.patch) · [Serial output](kanit/gece-001/ilk.serial)

## 5 December 2026 · Usable alpha rehearsal

We ran the 35-task queue end to end with reference Rust implementations. The accepted modules from its private Git history formed a bootable ARM64 image. A second clean build produced the same SHA-256 as the preview. Nine QEMU boots verified 75 console checks, pointer input and two screenshots. The checks covered saving and reopening four short documents by name, recovering the previous note, and running queued work within the observed budget. In a separate live trial, Inkling and Qwen4 completed the monitor-mode task. Eleven host tests, including the fixed acceptance test, passed and the module compiled for bare-metal ARM64.

The user-mode system-call experiment accepted its working implementation and rejected the wrong return value on the virtual CPU. The separate two-address-space experiment returned `SEZGI EL0 MMU FAIL`. Process isolation remains open. The Python suite passed 77 tests and the Rust suite passed two. The main agent queue is ready for its first user-initiated run. [Tasks and criteria](gece/README.en.md) · [Rehearsal report](kanit/alfa-001/sonuc.json) · [Screen](kanit/alfa-001/ekran.png) · [Reopening documents](kanit/alfa-001/belgeler.serial) · [Recovering a note](kanit/alfa-001/kurtarma.serial)

## 5 December 2026 · Two stalled tasks, a 32K window and hardware references

The main queue had stalled on two tasks after 8 acceptances. The records showed four causes: drafts wrote `#[no_mangle]`, which `-F unsafe-code` forbids; the failure digest carried only the trailing note; the verifier rejected a correct draft by blaming the frozen acceptance probe; and both roles exhausted their answer budgets computing FNV-1a constants by hand. The developer prompt now lists the authorized paths and four rules. The digest carries the first `error` lines and the `left`/`right` values. [Decision](kararlar/0008-gece-istemi-ve-pencere.en.md) · [Stall evidence](kanit/gece-002/takilma.json)

We measured the Qwen4 window. The first run did not trim the prompt and exceeded the window in all four configurations. In the corrected run the number at the start of the prompt was recalled at 8K, 16K and 32K. A 32,571-token prompt was answered in 81 seconds with a q8_0 cache. Qwen4 now starts with 32,768 tokens and a q8_0 cache. [First run](kosular/20261205T174728Z-e94f7ccc81ba/ozet.json) · [Measurement](kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl)

Seventeen hardware references and the device tree generated by the installed QEMU are now installed with fixed SHA-256 values for the agents: Arm memory management, the exception model, the Generic Timer, GICv2, PL011, the Arm Architecture Reference Manual, virtio 1.2, the Devicetree specification, QEMU `virt`, Raspberry Pi 5 RP1 and boot pages, and the BCM2712 kernel device trees. [Guide](rust-kaynaklari/README.en.md#hardware-references) · [Evidence](kanit/donanim-belgeleri-001/inceleme.json)

After the fixes the queue was paused and resumed on new code five times. Each round exposed a new stall cause and the record keeps it. Once the rules were in place, every remaining failure sat in the draft's own test code: hand-computed FNV-1a vectors, a test name starting with a digit, miscounted strings and `&[u8; N]` type mismatches. The functions passed the independent probe. Drafts now carry no tests and the frozen acceptance probe does the testing. Next, on two tasks both Inkling as architect and the Qwen4 fallback wrote a whole module with tests into the design and overran the 650-token answer. The architect now returns a design of at most 150 words without code. All three stalled tasks were accepted. The queue went from 8 to 15 acceptances: budget hint, note text, note command, note buffer, sector checksum, note packing and the note app. The last two passed on their first attempt. 94 Python tests passed and one was skipped. [Rounds and events](kanit/gece-002/takilma.json) · [Decision](kararlar/0008-gece-istemi-ve-pencere.en.md)
