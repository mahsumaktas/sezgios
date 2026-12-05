# 0008 · Queue prompt, failure digest and the Qwen4 window

[Türkçe](0008-gece-istemi-ve-pencere.md)

**Date** 5 December 2026 · **Status** Accepted · Replaces the 8,192-token Qwen4 window in [0006](0006-yerel-ajan.en.md) and [0007](0007-model-secimi.en.md).

## Problem

The main queue accepted 8 of 35 tasks. The note text and sector checksum tasks stalled after three attempts. The budget task lost one round for the same reason. The records show four separate causes. [Evidence summary](../kanit/gece-002/takilma.json)

1. A draft added `#[no_mangle]` to a module that the acceptance probe compiles with `-F unsafe-code`. The queue received the last 450 characters of output, which held only the note and not the error line.
2. The verifier rejected the correct second draft by blaming the acceptance probe for the earlier error. The next draft also returned the frozen `gece/kabul/` file. The error message did not name the path.
3. The developer derived FNV-1a test constants by hand and got them wrong. In the last round the verifier ran into its 750-token answer limit repeating the same arithmetic.
4. The project rules in both languages took 5.1 of the 5.4 kB system text.

## Decision

- The developer prompt lists the authorized paths. Crate-level attributes, `#[no_mangle]`, `#[export_name]`, `#[link_section]`, `extern` and `unsafe` are forbidden. Unit tests check only values stated in the task or design, or properties such as bounds, determinism and round trips. Hash and checksum values are never derived by hand.
- The verifier and the architect are told that the acceptance probe is frozen and trusted, and that feedback may describe an earlier draft. The verifier does not recompute hash or checksum values by hand and keeps its rationale under 120 words.
- On a compile or test failure the queue receives the first `error` lines, the failed test name and the `left`/`right` values. Without such lines it receives the last 450 characters.
- An unauthorized path error names the returned path and the authorized paths.
- In the first retry under these rules the note-text drafts passed the independent probe and failed their own tests: one named a test with a leading digit, another miscounted the length of a typed string. The checksum draft again asserted a hand-derived FNV-1a value. Two more rules followed: a draft whose own test fails is told that the frozen probe passed and which test failed with which values, long inputs are generated with expressions such as `[b' '; 64]`, and hash tasks assert only the initial value and properties. In that round note text was accepted, but the checksum draft again wrote a hand-computed vector. All three note-command attempts failed in the draft's test code: two `&[u8; N]` type mismatches and one miscounted space. The functions passed the independent probe. Instead of a third rule for the same symptom the approach changed: **drafts write no tests; the frozen independent probe tests the module.** Tests in previously accepted modules stay. The verifier does not reject for missing tests.
- As the architect for the note-app and note-pack tasks, which depend on three and two accepted modules, Inkling produced the same 11,269-byte loop of template tokens on every attempt. A low-temperature retry repeats it. If the architect answer is unusable, Qwen4 writes the design and the event is recorded as `mimar-yedek`.
- When every remaining task stalled, the queue stopped and waited for a manual restart. A run now opens up to three rounds for stalled tasks. Each round carries three attempts and the latest feedback.
- The queue prompt carries the project rules in English only. Code produces the notes in both languages.
- Qwen4 uses a 32,768-token window with a q8_0 KV cache. Inkling, Bonsai and Qwen3.8 stay at 8,192 tokens because they were not measured.

## Measurement

On a 32 GiB Apple M5 the same llama.cpp b13002 server started in four configurations. A check number was placed at the start of the prompt, record lines filled the window and the number was requested. The first run did not trim the prompt, exceeded every window and received HTTP 400. It remains archived. [First run](../kosular/20261205T174728Z-e94f7ccc81ba/ozet.json) · [Corrected run](../kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl)

| Window | KV | Prompt tokens | Correct number | Prompt tokens/s | Generated tokens/s | Request time |
|---|---|---|---|---|---|---|
| 8,192 | f16 | 7,972 | yes | 442 | 28.3 | 18 s |
| 16,384 | f16 | 16,182 | yes | 386 | 22.7 | 42 s |
| 32,768 | f16 | 32,571 | yes | 373 | 27.6 | 88 s |
| 32,768 | q8_0 | 32,571 | yes | 404 | 29.5 | 81 s |

Other applications were running on the Mac and system swap stayed between 18 and 19 GB. The swap counters increased at every step. The differences were not regular enough to separate the configurations. The check number tests recall of distant information, not code quality.

## Acceptance

Unit tests cover the new behavior: paths and rules in the developer prompt, the frozen-probe rule for the verifier, the unauthorized path message, the first `#[no_mangle]` error line under the real Seatbelt sandbox, preserved `left`/`right` values, and per-profile windows and server options. The retry of the stalled tasks in the same queue is recorded in the log. [Log](../GUNLUK.en.md)

## How to change it

The window and cache live in the `WINDOWS` and `KV_CACHE` dictionaries in `tools/local_backend.py`. After measuring another model, run `deneyler/baglam_penceresi.py` with a new input through `kayit.py calistir`. The prompt rules are the `DRAFT_RULES` and `FROZEN` constants in `tools/gece_model.py`. This decision changes none of the queue's plan or acceptance files. The saved run resumes where it stopped.
