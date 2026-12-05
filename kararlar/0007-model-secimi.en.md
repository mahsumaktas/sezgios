# 0007 · Choosing a local Rust agent on the Mac

[Türkçe](0007-model-secimi.md)

## Selection for this Mac

With no model named, Inkling opens for architecture and Qwen4 opens for development and review. Use a separate session for review. Select `bonsai` for a smaller on-disk model or a second test author. Each profile ran each of the three tasks once. Source and prompt digests matched across models within each task. [Results, timings and input digests](../kanit/yerel-modeller-002/sonuc.json)

| Local profile | First attempts passing automated criteria | Findings from the outputs |
|---|---|---|
| Qwen4 UD-IQ3_S | 2/3 | Correct Rust function, bilingual notes and both map rows. Found the first faulty scheduler slot in 37 seconds. Two self-authored tests expected the wrong results. |
| Inkling Q4_K_M | 1/3 | Traced the disk generation gap and explained both error responses and zero writes in both languages. Diagnosed the review correctly but missed the requested output format. |
| Bonsai Q2_0 | 1/3 | Its implementation passed 246 ARM64 inputs and all five of its unit tests passed the project check. The Turkish note remained in English, and the implementation run timed out after seven minutes. Its review was correct in 89 seconds. |
| Qwen3.8 Q4_K_M | 0/3 | Rejected the faulty patch but placed the first incorrect slot at index 0 instead of 1. Implementation and architecture timed out. |

Every first implementation attempt had an outstanding issue. Passing the external cases masked two incorrect expectations in Qwen4’s own tests. Bonsai’s reciprocal language links passed the structural checks with an English sentence in the Turkish file. [Qwen4 test result](../kanit/yerel-modeller-002/qwen4-self-tests.json) · [Bonsai test result](../kanit/yerel-modeller-002/bonsai-self-tests.json)

## Hardware and model files

This comparison targets an Apple M5 with 32 GiB of unified memory. The `qwen4` profile uses Unsloth's UD-IQ3_S conversion of Qwen/Qwen4-35B-A3B. One shard contains the main network weights and the other contains the per-layer n-gram table. Together they occupy 29,809,193,248 bytes. The launcher maps the table to CPU memory. File size alone cannot predict its resident working set. The `bonsai` profile uses the 7,673,194,848-byte Prism ML Q2_0 file. Both profiles process text in this evaluation. [Qwen4 files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c/UD-IQ3_S) · [Bonsai files](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) · [Revisions and SHA-256 digests](../kanit/yerel-modeller-002/dosyalar.json)

The new profiles run with `~/.local/share/sezgios/runtime/llama-b13002/llama-server`. To reproduce the setup on another Mac, verify the macOS ARM64 archive against the manifest and extract the executables and libraries into the same directory. Place both Qwen4 shards under `~/Models/sezgios/Qwen4-35B-A3B-GGUF/UD-IQ3_S/` and the Bonsai file under `~/Models/sezgios/Ternary-Bonsai-2.5-27B-GGUF/`. From the checkout, run `python3 tools/yerel_ajan.py --doctor` to check the installation paths and local service. [Runtime release](https://github.com/ggml-org/llama.cpp/releases/tag/b13002) · [Launcher](../tools/yerel_ajan.py)

## Repeating the comparison

All candidates receive the same checkout, tools and requests. A timeout counts as an unsuccessful attempt. The implementer adds a Rust module for a wrapping timer, bilingual notes and rows in both code maps. The reviewer runs a real test against an intentionally broken scheduler. The architect traces how two valid records with nonconsecutive generations affect disk commands. Each session's source copy, tool calls, visible answer and test output remain under `.sezgios/bench/`. [Exact tasks and acceptance criteria](../kanit/yerel-modeller-002/karsilastirma-plani.json) · [Comparison runner](../tools/agent_bench.py)

```sh
python3 tools/agent_bench.py --model qwen4 --task implement --suite my-comparison --timeout 420
```

The other tasks are `review` and `architect`. Use the same suite name across models in one comparison. Use a fresh name after changing the sources. Review the proposed diff and independent test result before applying a candidate change to the project.

The fixture manifest contains all 76 input digests, the base commit and the patch used at the time. Applying the patch to that commit and adding the two files from the installed Rust documentation reproduced all 76 digests. [Frozen source inputs](../kanit/yerel-modeller-002/fixture.json)

After an implementation run, the independent reviewer reads the draft and runs `python3 tools/agent_check.py policy` in the same trial checkout. This also runs unit tests added by the candidate. An external ARM64 probe compares the timer result with independent 64-bit arithmetic for 54 boundary cases and 192 seeded inputs. Accept a change when both the module behavior and the project tests pass. [ARM64 probe](../kanit/yerel-modeller-002/sayac_kabul.rs) · [Positive and negative controls](../kanit/yerel-modeller-002/probe-kontrol.json)

The first Qwen4 architect session read both source files and then opened its own Pi session log. The server received 11,981 tokens in an 8,192-token context and returned an error before a final answer. The launcher's file tools now decline direct access to the private session directory. Use `--devam` to resume work from a previous session. [Server error](../kanit/yerel-modeller-002/qwen4-context.json) · [Pi tools](../tools/pi_sezgi.ts) · [Session test across four profiles](../tests/test_yerel_ajan.py)

For a separate repair, Qwen4 received the two failed test names and the timer contract. In 30 seconds it corrected both expectations, preserving the function and input cases. Its reply suggested the wrong Cargo package name. The project’s `policy` check passed both tests, the existing Rust tests and the Rust/Python comparison. All 246 external ARM64 cases passed again. [Repair request, response and verification](../kanit/yerel-modeller-002/qwen4-duzeltme.json)

We repeated the same architecture question with Qwen4 after changing file access. The Pi extension was the only source changed from the first run. The model read both Rust files but produced no final answer within 420 seconds. Inkling remains the choice for architecture. [Unscored repeat](../kanit/yerel-modeller-002/qwen4-mimar-tekrar.json)
