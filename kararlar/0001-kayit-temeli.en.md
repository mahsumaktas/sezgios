# 0001 · Start with one experiment anyone can inspect from beginning to end

[Türkçe](0001-kayit-temeli.md)

**Date** 5 December 2026 · **Status** Accepted

**Question.** How can another developer or agent check a claim later without needing us to explain it?

**Decision.** Each run gets its own ID. Before the process starts, the recorder saves the reason for the experiment, its version and copies of the source and input. Standard output and standard error go to separate files. The experiment records the reason for each decision as it makes it. At the end, the recorder lists the SHA-256 hashes of the files. Repeating a run creates a new ID that links back to the original.

**Rationale.** A results table alone gives us too little evidence to distinguish a mistaken expectation from an implementation error. A Git revision alone may leave us unable to reproduce an experiment that used uncommitted code. In the first example, one person can check the raw input and all nine decisions by hand.

**Cost.** Copies of the source and input take up disk space. Detailed logging can also affect how long an experiment takes. When we start measuring hardware performance, we will measure this cost separately by running the same workload with logging on and off.

**Acceptance test.** The records for both a successful run and a deliberately failing run must pass verification. Repeating the same input must reproduce the decision log and the results file byte for byte. Verification must detect added, modified or deleted files. A run counts as complete only when its final summary exists.

**Future changes.** The record format is at version 1. If the meaning of a field changes, we will add a new numbered decision and a new schema version. We will keep the existing sample records to test whether the old format can still be read.
