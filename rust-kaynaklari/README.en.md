# Rust for SezgiOS

[Türkçe](README.md) · [Code map](../MAP.en.md)

To change a CPU scheduling decision, start with `decide` in `sezgi-scheduler` and its behavior test. The crate uses `#![no_std]` and `#![forbid(unsafe_code)]`. [Policy code](../crates/scheduler/src/lib.rs) · [Behavior test](../crates/scheduler/tests/policy.rs)

## Look up one question

Run these commands at the repository root. On a fresh checkout the first downloads the packages, verifies their SHA-256 checksums and installs the contents. Subsequent runs verify the installed files. The reader returns up to 1,600 characters from a single selected page. [Installer](hazirla.py) · [Reader](oku.py)

```sh
python3 rust-kaynaklari/hazirla.py
python3 rust-kaynaklari/oku.py --list
python3 rust-kaynaklari/oku.py arm64 --find 'linker script'
python3 rust-kaynaklari/oku.py core/ptr/fn.read_volatile.html --find atomic
```

| Question | Page for the reader or command to run |
|---|---|
| How do ownership, borrowing and lifetimes work? | `book/ch04-02-references-and-borrowing.html`, `book/ch10-03-lifetime-syntax.html` |
| Where is a precise language rule or a working example? | `reference/index.html`, `rust-by-example/index.html` |
| What can a kernel use? When does it need an allocator? | `core/index.html`, `alloc/index.html`, `embedded-book/intro/no-std.html` |
| Where are assembly, atomic ordering and undefined behavior documented? | `reference/inline-assembly.html`, `core/sync/atomic/enum.Ordering.html`, `reference/behavior-considered-undefined.html` |
| What enabled a dependency feature? What does an error code mean? | `cargo tree --offline --locked -e features`, `rustc --explain E0499` |
| How do I generate the project's own API docs? | `cargo doc --offline --locked --no-deps -p sezgi-scheduler` → `target/doc/sezgi_scheduler/index.html` |

Open `rust-kaynaklari/.cache/1.100.0/rust-docs/share/doc/rust/html/index.html` in a browser to read the complete books. The bundle also includes the Rustonomicon, Clippy, Cargo, rustc, rustdoc, Edition Guide and standard library source views.

## Details that matter to system code

- A function that only reads an existing buffer can take `&[T]`. Creating that view requires no new buffer allocation. For a growable `alloc::vec::Vec`, check how the target provides the allocator.
- `read_volatile` can read a device register. Synchronizing shared state between processors also requires choosing the appropriate atomic memory ordering.
- On the bare-metal ARM64 target the developer supplies a linker script matching the board's memory map. Host unit tests exercise the scheduling policy. A serial marker can verify that the board booted. [ARM64 target](https://doc.rust-lang.org/rustc/platform-support/aarch64-unknown-none.html)
- Measure the time spent making a decision and the time spent logging it separately. In SezgiOS, including disk writes substantially narrowed the measured gap between Rust and Python. [Local benchmark](../GUNLUK.en.md)

Local Inkling missed this API detail. The working call is `DropGuard::dismiss(guard)`. Returning an error restores the previous byte, while success keeps the new value. Both outcomes have passing tests. [Compiled Rust example](ornekler/drop_guard.rs) · [First model responses](../kanit/rust-kaynaklari-001/kod.json)

For the FLS, Async Book, 2026 goals and Clippy lint catalog, open the [5 December supplement](paket-2026-12-05.en.md). It records two corrections and where the sources came from.

## Crate sources

The published sources and licenses for these versions live in `rust-kaynaklari/.cache/crates/`. The current scheduler has zero external dependencies. To inspect what happens when a fixed-capacity vector fills up, run `rg -n 'fn push' rust-kaynaklari/.cache/crates/heapless-0.9.4/src/vec/mod.rs`.

| Crate | When to inspect it |
|---|---|
| [heapless 0.9.4](https://docs.rs/heapless/0.9.4/heapless/) | Bound a log buffer or work queue ahead of time. |
| [aarch64-cpu 11.2.0](https://docs.rs/aarch64-cpu/11.2.0/aarch64_cpu/) | Inspect ARM64 system registers and instructions. |
| [embedded-hal 1.0.0](https://docs.rs/embedded-hal/1.0.0/embedded_hal/) | Inspect GPIO, I²C and SPI interfaces shared by drivers. |

## Version record · 5 December 2026

The installed Homebrew compiler and offline manual are **1.100.0**. Relevant additions include custom allocators with `Vec` and `Box`, `!` in type positions, and `core::mem::DropGuard`. The current stable version on this date is **1.100.1**. It fixes how the compiler recognizes some valid `Iterator` implementations. [1.100.0 announcement](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) · [1.100.1 fix](https://blog.rust-lang.org/2026/11/27/Rust-1.100.1/)

When the compiler changes, record `rustc -Vv`. Verify the archive and SHA-256 against the matching official distribution manifest, and crate versions against their crates.io records. Update the version and hashes in the installer, the path in the reader test and this note together. Repeat the offline lookups, Rust tests and Python comparison and record the outcome in the journal. [Distribution manifest](https://static.rust-lang.org/dist/channel-rust-1.100.0.toml) · [Rust release notes](https://doc.rust-lang.org/releases.html)
