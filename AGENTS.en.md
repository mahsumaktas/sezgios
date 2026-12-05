# Working in this project

[Türkçe](AGENTS.md) · [Code map](MAP.en.md) · [Rust guide](rust-kaynaklari/README.en.md) · [Local agent roles](ajanlar/sezgios-rust/SKILL.en.md)

1. Start with the code map in your language. Open the relevant symbol and its test. Use the README for setup, the journal for past measurements and the specific raw file when you need evidence.
2. Write down the question and expected outcome before an experiment. Run it with `python3 kayit.py calistir` and record the reason using `--neden`.
3. A single-file experiment uses the standard library and takes a JSON file path as its first argument. Write outputs to `ciktilar/` in the working directory. Record the order, reason and result of each decision. Keep credentials, personal content and environment dumps out of records.
4. Preserve archived runs. After a fix, create a new run and reference the old one. Record failures in the project journal as well.
5. Write design decisions under `kararlar/` with their date, rationale, acceptance check and revision path. Keep the journal entry short and link its evidence.
6. When changing the recorder, run the tests and verify the archived examples. Label simulations and physical device measurements explicitly.
7. Give the local model a small task with explicit inputs and acceptance criteria for each new module. Keep the raw request, model identity and visible response. Read the draft before running it. The reviewer chooses an independent acceptance example, records corrections and credits contributions from other authors.
8. When adding a module, put its responsibility, entry point and test in both code maps. Separate policy from file and device access. Experiments must replay from their archived sources.
9. Update each authored Markdown note as a Turkish `name.md` and English `name.en.md` pair in the same directory. The one exception is the root README: as the GitHub landing page, its English text is `README.md` and its Turkish text is `README.tr.md`. Put the language link near the top. Both versions link to the same raw evidence. Tests check file pairs and local links. The reviewer checks the meaning in both languages.
10. Write target-side system code in Rust. Use `no_std` for Rust kernel components. The existing Python experiment and recorder provide reference behavior and evidence on the host. Run the Rust tests and the parity test when changing behavior.
11. For version-sensitive Rust APIs or target behavior, select the relevant page from the guide, read the excerpt you need and check the API with the installed compiler.
