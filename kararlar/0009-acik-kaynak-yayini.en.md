# 0009 · Open-source release, license and the Grok review

[Türkçe](0009-acik-kaynak-yayini.md)

**Date** 5 December 2026 · **Status** Accepted · Adds the root README exception to [rule 9](../AGENTS.en.md).

## Problem

The repository existed only on this Mac and in a private backup. It had no license, the GitHub landing page was Turkish, and a newcomer could work out the setup only from the project journal.

## Decision

- By the owner's choice the code is licensed under MIT or Apache-2.0, at the user's option. This is the common dual license of the Rust ecosystem. The copyright line reads "The SezgiOS authors". [MIT](../LICENSE-MIT) · [Apache-2.0](../LICENSE-APACHE)
- The GitHub landing page is English: `README.md` is English and `README.tr.md` is Turkish. Every other note keeps the `name.md` and `name.en.md` rule. [Documentation test](../tests/test_docs.py)
- The first paragraph of the landing page states the limits: MMU off, one address space, no process isolation yet, not run on real hardware.
- On every change GitHub Actions runs, on Ubuntu 26.04 with QEMU 10.2, the Rust tests on the pinned Rust 1.100.0, the kernel build, the QEMU serial boot and the Python tests on Linux. The queue's `sandbox-exec` gate stays a local Mac check; those tests skip themselves on Linux. [Workflow](../.github/workflows/ci.yml)
- Before publication, private infrastructure details were removed from the physical device cells of the roadmap. As a result the last five commits have different ids from the private archive. Older commits and the queue's recorded base are unchanged.

## Grok review

Grok 4.7 read the whole repository with Grok Build 1.0.104 in a separate copy inside a sandbox. It had no access to other projects, credentials or user settings. It did not touch the evidence files or the queue's frozen plan. It reported 16 findings and fixed four. Its commits carry the line `Assisted-by: Grok 4.7 via Grok Build 1.0.104`. This session read the fixes and reran the tests outside the sandbox.

| Id | Severity | Finding | Status |
|---|---|---|---|
| F1 | medium | The hardware manual lookup dropped one byte from the last line, which could make it look like a table-of-contents entry. | Fixed in `e132639`, test added |
| F2 | medium | Footer counters printed a non-digit once a value passed 999. | Fixed in `eb48acd`, test added. The graphical QEMU frame was not captured again |
| F3 | medium | The queue copied a rejected draft as text, which changed its line endings. | Fixed in `83156a6`, test added |
| F4 | medium | There were no build steps for a fresh machine. | Fixed in `c7ee6d3` |
| F5 | high | There was no license. | Resolved by this decision |
| F6 | medium | `kanit/` records keep the producing machine's absolute paths. | Kept on purpose: recorded evidence is not rewritten. The README says so |
| F7 | medium | The acceptance compiler expects Xcode at a fixed path; Linux cannot run this gate. | Open. The profile changes only after a test on a Mac where `sandbox-exec` runs |
| F8 | medium | The product link always selects an `apple-darwin` toolchain. | Open, same condition as F7 |
| F9 | medium | The `localhost` exception of the private model profile could not be retested in that sandbox. | Open. It passes in the tests outside the sandbox |
| F10 | medium | The diskless guest check cannot see a QEMU installed under the home directory. | Open, same condition as F7 |
| F11 | low | The offline Rust manual package is the Apple Silicon package on every host. | Deferred: it needs a new digest and a download |
| F12 | low | The event log and some file replacements are written without `fsync`. | Deferred: it matters only on power loss, and the running queue's disk format should not change |
| F13 | low | A failed disk probe cannot be retried. | Open. Boot calls it once |
| F14 | low | The 512-byte DMA field is copied with one `read_volatile`. | Open. A change needs a guest run |
| F15 | low | Pause recognizes only a queue started by the documented launcher. | Intentional: the strict match is deliberate |
| F16 | low | The roadmap describes a single lab and can read like a portable product plan. | The landing page's status paragraph states the limits |

## Acceptance

Before publication the Python tests, `cargo test --offline --locked`, the kernel build and `python3 tools/boot.py test` passed outside the sandbox. The whole published history was scanned with gitleaks and searched for private infrastructure and personal contact details. The first GitHub Actions run is watched after publication.

## How to change it

The license files are at the root and the package field is in `crates/scheduler/Cargo.toml`. The root README exception lives in `es_belge` in `tests/test_docs.py` and in rule 9. The CI steps are in `.github/workflows/ci.yml`.
