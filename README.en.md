# SezgiOS

[Türkçe](README.md) · [Code map and search](MAP.en.md)

SezgiOS is the project's working name.

The working recorder, experiments and tests in this repository use Python. We chose Rust for the kernel. The first Rust kernel module has yet to be written. [Module and language decision](kararlar/0003-moduller-ve-diller.en.md)

Our long-term question is whether a device can reduce the time its users wait by adjusting how it shares CPU and memory as its workload changes.

This first version makes each experiment inspectable. The project journal records what we did, in order, and links to the evidence. The first design decision explains why we started here. [Project journal](GUNLUK.en.md) · [First design decision](kararlar/0001-kayit-temeli.en.md)

For new development, a local model writes the first code draft. Codex sets acceptance criteria in advance, reads the draft, runs independent tests and records the accepted change. [Division of work](kararlar/0002-yerel-model.en.md)

## First example

Eight jobs occupy two queues. The first two processing slots belong to A and the third belongs to B. The cycle then repeats. At slot eight, A is empty and a job is still waiting in B. The experiment records why this slot went unused. All decisions are small enough to check by hand. Slots are simulation units. Measuring CPU time or phone performance requires a hardware run.

## Run an experiment

Use Python 3.9 or newer from the project root. The standard library is sufficient. When Git is available the recorder also captures the revision.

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
