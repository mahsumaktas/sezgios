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
