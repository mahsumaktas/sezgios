# 0003 · Module boundaries and working languages

[Türkçe](0003-moduller-ve-diller.md)

**Date** 5 December 2026 · **Status** Accepted

**Modules.** Each component needs one responsibility, explicit inputs and outputs, independently testable behavior and an entry in the code map. For example, the CPU policy receives the queue state and returns the selected queue and its reason. The caller takes the job from the queue and writes the log. Experiment format v1 snapshots a single experiment file. When an experiment needs multiple local files, we will first test that all required sources for that version can replay from a clean copy.

**Programming languages.** The recorder, comparative simulations and their tests run in Python today. We chose Rust with `no_std` for the kernel. We will use Assembly where hardware entry requires it. A build and boot test on the first kernel target will test this decision. The repository does not yet contain a kernel implementation.

**Bilingual notes.** Each Markdown note we author has a Turkish `name.md` and an English `name.en.md` in the same directory. Both carry the same decision, measurements and evidence. Edit them together. Raw command output, model responses, data schemas and run IDs each have one original record. Both languages link to that record.

**Reading cost.** An agent can go straight from the map in one language to the relevant symbol and test. Whoever adds a module updates the map in the same change. Documentation tests check for a counterpart and valid relative links. Reviewers check that the translations carry the same meaning.
