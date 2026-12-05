# 0002 · The local model writes the first draft

[Türkçe](0002-yerel-model.md)

**Date** 5 December 2026 · **Status** Under trial

We break each new development task into small pieces. The local model receives the relevant input, the output format and the scope of the task. Codex sets the criteria for correctness, reviews the generated code line by line and tests it with independently prepared examples. We keep the model name, request, generated text and review findings in the repository.

This division of work lets someone else try a small model too. A tool that accepts its own answer as correct can miss an error. For example, a candidate implementation might finish every job while running the jobs in queue B out of order. Before accepting it, we trace each job and check the share each queue receives while both have work.

We run the model during development. The scheduler in this experiment uses a simple rule on the device. We will revisit this decision after a series of tasks, taking into account the accuracy of the first drafts, the corrections they need and the work involved in reviewing them.
