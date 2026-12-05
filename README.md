# SezgiOS

[Türkçe](README.tr.md) · [Code map and search](MAP.en.md) · [Rust guide](rust-kaynaklari/README.en.md)

SezgiOS is a small ARM64 operating system written in Rust. It is also an experiment in building system software with small local AI models: they draft each module, a frozen acceptance probe that the model cannot edit decides whether the draft is accepted, and every request, answer and failure is recorded.

**Status, December 2026.** SezgiOS boots on QEMU's `virt` board with the MMU off. Two EL1 tasks share one address space and alternate on timer interrupts. It has a serial console, a framebuffer and a virtio disk. Process isolation is not done: the first two-address-space experiment printed `SEZGI EL0 MMU FAIL`. It has not run on real hardware. The 0.1-alpha queue keeps the modules it accepts in a local Git store until the release passes its own acceptance. [Project journal](GUNLUK.en.md) · [Alpha plan](gece/README.en.md)

SezgiOS boots its own Rust image on a virtual ARM64 board. Commands use the guest serial driver. The work queues are counters that exercise the scheduling policy. [Step-by-step roadmap](YOL.en.md)

Our long-term question is whether a device can reduce the time its users wait by adjusting how it shares CPU and memory as its workload changes.

This first version makes each experiment inspectable. The project journal records what we did, in order, and links to the evidence. The first design decision explains why we started here. [Project journal](GUNLUK.en.md) · [First design decision](kararlar/0001-kayit-temeli.en.md)

A local model writes the first draft against agreed acceptance criteria. An independent reviewer reads the changes, derives an expected result and checks it. Codex performed this review in the first experiments. [Original division of work](kararlar/0002-yerel-model.en.md)

## Start the two-month local development queue

On the Mac, double-click [Gece.command](Gece.command) or run `./Gece.command` from the checkout. Ctrl+C pauses it. The same command resumes its checkpoint. Use `--onizleme` for the verified reference preview, `--plan` to list 35 tasks, `--durum` for progress and `--ac` to open the accepted release. [5 December–4 February plan](gece/README.en.md)

## Run a local coding agent

From the repository root, install Pi Coding Agent 1.8.0 with npm (Node ≥22.19.0). The launcher requires Python ≥3.9. There are four local profiles on this Mac. `qwen4` runs Qwen4-35B-A3B, `qwen` runs Qwen3.8-27B, `bonsai` runs Ternary-Bonsai-2.5-27B and `inkling` runs Inkling-2-Mini. The commands below check the installation and start an architect session.

```sh
npm ci --prefix ajanlar/runtime --ignore-scripts
~/.local/bin/inkling-unbound start
python3 tools/yerel_ajan.py --doctor
python3 tools/yerel_ajan.py inkling --rol mimar --lang en
```

Resume the latest session for the same model and role with `--devam`. Use `-p` for one request. The role names are Turkish in both languages. `mimar` designs, `gelistirici` edits and `inceleyen` reviews. With no explicit model, `mimar` opens Inkling and `gelistirici` and `inceleyen` open Qwen4. With no arguments, the launcher opens a Turkish architect session. To resume an earlier session, specify its original model and role. For an implementation task, give the file, Rust symbol and an independent acceptance example. Each new module has notes and code map entries in both languages. A reviewer in a separate session can open the same file and test report.

```sh
python3 tools/yerel_ajan.py qwen4 --rol gelistirici --lang en
python3 tools/yerel_ajan.py inkling --rol mimar --lang en --devam
python3 tools/yerel_ajan.py --rol inceleyen --lang en -p "Read boot/timer.rs, run the timer check and cite its report."
```

Close the active agent session before switching models. The launcher waits for Inkling to release memory when necessary.

To repeat the check independently, run `python3 tools/agent_check.py timer` and open the report path it prints. The comparison records all four profiles and which tasks each one is suited to. [Models and selection](kararlar/0007-model-secimi.en.md) · [Agent decision](kararlar/0006-yerel-ajan.en.md) · [Journal](GUNLUK.en.md)

## Open SezgiOS on the MacBook

Double-click [SezgiOS.command](SezgiOS.command) in Finder on this Mac. Terminal and the 640×480 SezgiOS display open. Click **B EKLE** once to enqueue a job in B. Its count becomes 1. In Terminal, enter `next`. The fixed policy reserves the first slot for empty A, so B waits. Enter `lend`, then `next`. B is selected and the display drops its count to zero. Enter `help` for the commands. To exit, press Ctrl+A in Terminal, release, then press lowercase `x`. Queues live in RAM in this version.

In the same Terminal, enter `save 42`. After `SAVED 42`, exit and reopen the same launcher. Enter `load` to get `VALUE 42`. Before the first save, `load` returns `EMPTY`. The disk holds one decimal integer (0–4294967295). The launcher creates it at `.sezgios/disk.raw` inside this project checkout. [Mac launcher](kanit/arm64-disk-001/mac-baslatici.json)

On a new Mac install QEMU (`brew install qemu`) and the cross-compiler (`sh tools/boot-env.sh`). Use `sh tools/build-boot.sh screen` to build the graphical image and `python3 tools/boot.py run --screen` to open it. For the serial console alone, omit `screen` and `--screen` respectively.

Run `python3 tools/boot.py test` for serial acceptance and `python3 tools/test_screen.py --output target/ekran-001` for graphics and clicks. Choose a new output directory for each graphics run. [Guest screenshot](kanit/arm64-ekran-001/gorsel-002/03-pointer-b.png) · [Graphics run](kanit/arm64-ekran-001/gorsel-002/report.json) · [Serial run](kanit/arm64-ilk-001/seri-001/report.json)

After building the serial and graphical images, run disk acceptance with a fresh output directory. The test creates temporary disks. [Disk acceptance record](kanit/arm64-disk-001/vm-01/report.json)

```sh
python3 tools/test_disk.py --screen --output target/disk-001
```

Enter `tasks` to run two Rust tasks. After six timer interrupts the console prints `ticks=6` and each task’s iteration count. Both counts are positive and vary with timing. To repeat the acceptance test, build the serial image with `sh tools/build-boot.sh` and run `python3 tools/test_tasks.py --output target/tasks-001` with a fresh output directory. [QEMU acceptance](kanit/arm64-gorev-001/vm-02/report.json)

## Build on a fresh machine

Host checks need Python 3.9 or newer, with only the standard library. Git is optional. When `git` is on `PATH`, the recorder stores the revision. Rust tests need Cargo. The kernel needs Rust 1.100.0 and the target `aarch64-unknown-none-softfloat`.

`sh tools/boot-env.sh` installs that compiler under `$XDG_CACHE_HOME/sezgios` (otherwise `~/.cache/sezgios`). It does not change the default `rustc` on `PATH`. The installer supports macOS on Apple Silicon and Intel, and Linux on aarch64 and x86_64. On another host, set `SEZGI_RUSTC` to a Rust 1.100.0 that already has this target.

Install QEMU 10.0 or newer so that `qemu-system-aarch64` is on `PATH`; the boot runner asks for the `virt-10.0` machine. On macOS, `brew install qemu`. On Ubuntu 26.04 or newer, `sudo apt install qemu-system-arm` (that package provides the ARM64 emulator). Older Debian and Ubuntu releases ship an older QEMU. From the repository root:

```sh
sh tools/boot-env.sh
sh tools/build-boot.sh
python3 tools/boot.py test
cargo test --offline --locked
python3 -m unittest discover -s tests
```

`SezgiOS.command` is the Mac window launcher. It uses QEMU’s Cocoa display. On Linux, `python3 tools/boot.py run --screen` uses QEMU’s default display, so that QEMU build needs a GUI.

The two-month queue, `./Gece.command`, runs only on macOS. Its acceptance compiler is wrapped in `sandbox-exec` and links with the Xcode toolchain at `/Applications/Xcode.app`. Linux can build and boot the kernel. It cannot run that gate.

Local model profiles are optional. Host tests and QEMU do not start them. The defaults are the weights under `~/Models` on the machine where the agents were measured. Override a profile with `SEZGI_QWEN4_GGUF`, `SEZGI_BONSAI_GGUF`, `SEZGI_QWEN_GGUF`, `SEZGI_QWEN4_LLAMA_SERVER`, `SEZGI_BONSAI_LLAMA_SERVER`, `SEZGI_LLAMA_SERVER` or `SEZGI_QWEN_TEMPLATE`. The `inkling` profile expects a server that is already running. `SEZGI_PI` selects the Pi Coding Agent 1.8.0 executable. The offline Rust manual and the hardware references are also optional: `python3 rust-kaynaklari/hazirla.py` and `python3 rust-kaynaklari/donanim.py`. The second command needs `pdftotext` and `dtc`.

Records under `kosular/` and `kanit/` keep the absolute paths of the machine that produced them. They are evidence, not a template for your own paths.

## First example

Eight jobs occupy two queues. The first two processing slots belong to A and the third belongs to B. The cycle then repeats. At slot eight, A is empty and a job is still waiting in B. The experiment records why this slot went unused. All decisions are small enough to check by hand. Slots are simulation units. Measuring CPU time or phone performance requires a hardware run.

## Run an experiment

Run the module tests with Rust and Cargo from the repository root. The second command shows which queue gets each slot with five jobs in A and three in B.

```sh
cargo test --offline --locked
cargo run --offline --locked -p sezgi-scheduler --example check_trace -- odunc 5 3
```

The reference experiment and recorder require Python 3.9 or newer and its standard library. When Git is available the recorder also captures the revision. The full test suite uses Rust and Cargo to build the comparison.

```sh
python3 kayit.py listele
python3 kayit.py calistir deneyler/sabit_cpu.py girdiler/ornek.json --neden "Which slot goes unused under the fixed schedule?"
```

The first line of output is the run ID. Replace KIMLIK in the following commands with that value.

```sh
python3 kayit.py goster KIMLIK
python3 kayit.py dogrula KIMLIK
python3 kayit.py tekrarla KIMLIK --neden "Do the same code and input produce the same decisions?"
python3 -m unittest discover -s tests -v
```

## Read a run

Each run creates a new `kosular/KIMLIK/` directory. The ID appears at startup so you can follow its files as they are written.

| Question | File |
|---|---|
| Why did it run? Which command, OS, Python and Git revision were used? Which run is it replaying? | `baslangic.json` |
| When did each step happen? What was the last step written? | `olaylar.jsonl` |
| Which code and input were provided? | `deney.py`, `girdi.json`, `kayit.py` |
| Which copies did the experiment operate on? | `calisma/` |
| What did the experiment print? What error did it report? | `stdout.log`, `stderr.log` |
| Which job ran in each slot and why? What was the result? | `ciktilar/kararlar.jsonl`, `ciktilar/sonuc.json` |
| What were the exit code, elapsed time and file hashes? | `ozet.json` |

Timestamps use UTC. The host measures elapsed time with a monotonic clock. Simulated slots are recorded separately. Until the summary is written the run appears as **açık veya yarım** (open or incomplete). A failed experiment can have a complete record. `dogrula` verifies that record. After verification, `tekrarla` runs the archived experiment and input with the current recorder and Python interpreter.

## Scope of a record

The recorder captures single-file Python experiments launched through it, their explicitly supplied JSON input and the files they produce. We will define the events to observe as each component is added. Shell history, machine-wide traffic and device telemetry sit outside the current recorder. Experiments run with the invoking user's file permissions. Use reviewed experiments and inputs suitable for sharing.

Raw records are kept in this local Git repository. For an interrupted process, you can inspect events up to the last one written. A power failure can lose data that has yet to reach disk. Off-machine backups and signed archives are separate work.

## Contributing

Issues and pull requests are welcome. Each Markdown note has a Turkish `name.md` and an English `name.en.md` in the same folder. The root README is the one exception: `README.md` is English and `README.tr.md` is Turkish. `tests/test_docs.py` checks the pairs and their links. Do not edit the recorded evidence under `kosular/` and `kanit/`, or the frozen queue files under `gece/kabul/`, `gece/plan.json` and `gece/tracks/`. Never weaken a test to make a change pass. Run `cargo test --offline --locked` and `python3 -m unittest discover -s tests` before opening a pull request. The queue's macOS sandbox tests run only on a Mac. [Project rules](AGENTS.en.md) · [Publication decision](kararlar/0009-acik-kaynak-yayini.en.md)

## License

Licensed under either of the [Apache License, Version 2.0](LICENSE-APACHE) or the [MIT license](LICENSE-MIT), at your option. Unless you explicitly state otherwise, any contribution intentionally submitted for inclusion in this project, as defined in the Apache-2.0 license, shall be dual licensed as above, without any additional terms or conditions.
