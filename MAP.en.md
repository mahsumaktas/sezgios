# SezgiOS code map

[Türkçe](MAP.md)

| Topic | Start here | Check |
|---|---|---|
| CPU scheduling, queues, lending idle slots | [cpu_odunc.py](deneyler/cpu_odunc.py) · `choose_queue` makes the decision and `simulate` applies it | [Scheduler tests](tests/test_cpu_odunc.py) |
| Fixed A,A,B baseline | [sabit_cpu.py](deneyler/sabit_cpu.py) | [Sample input](girdiler/ornek.json) · [Balanced input](girdiler/dengeli.json) |
| Running, logging, replaying and verifying an experiment | [kayit.py](kayit.py) · `ana` dispatches commands, `calistir` records a run and `dogrula` verifies it | [Recorder tests](tests/test_kayit.py) |
| A measurement and its raw evidence | [Project journal](GUNLUK.en.md) | Follow the run ID for that entry |
| Architecture and development decisions | [Record format](kararlar/0001-kayit-temeli.en.md) · [Local model's role](kararlar/0002-yerel-model.en.md) · [Module and language boundaries](kararlar/0003-moduller-ve-diller.en.md) | [Contributor instructions](AGENTS.en.md) |
| Language pairs and navigation | [Reading guide](README.en.md) | [Documentation tests](tests/test_docs.py) |

Today's executable modules use Python. Rust is the chosen kernel language. The first kernel module will get an entry point and test in this table when it lands.

## Search

From the repository root, `rg` skips archived copies and raw model outputs by default. Review notes remain searchable. Find paths or symbols first, then read the relevant function.

```sh
rg --files -t py
rg -n '^def (choose_queue|simulate)\(' deneyler/
rg -l 'idle (slot|slice)' -g '*.en.md'
rg -n --no-ignore 'B3' kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/kararlar.jsonl
```
