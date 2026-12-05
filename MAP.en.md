# SezgiOS code map

[Türkçe](MAP.md)

| Topic | Start here | Check |
|---|---|---|
| Bootable 0.1-alpha, notes, documents and monitor | [Release plan](gece/README.en.md) · [Guest commands](gece/urun/console.rs) · [Named documents](gece/urun/files.rs) | [Product acceptance](tools/gece_urun.py) · [Reboot and damage checks](tools/gece_dosya_test.py) · [Release tests](tests/test_gece_urun.py) |
| Autonomous local work | [Two-month plan](gece/README.en.md) · [Runner](tools/gece.py) · [Role handoff](tools/gece_model.py) | [Independent acceptance](tools/gece_kabul.py) · [Guest check](tools/gece_guest.py) · [Interruption and retry](tests/test_gece_runner.py) |
| Local coding agents | [Launcher and roles](tools/yerel_ajan.py) · [Model service](tools/local_backend.py) · [Pi tools](tools/pi_sezgi.ts) | [Acceptance runner](tools/agent_check.py) · [Runner tests](tests/test_agent_check.py) · [Service tests](tests/test_local_backend.py) · [Launcher and role tests](tests/test_yerel_ajan.py) |
| Local model comparison | [Mac model profiles](kararlar/0007-model-secimi.en.md) · [Three tasks and criteria](kanit/yerel-modeller-002/karsilastirma-plani.json) | [Runner](tools/agent_bench.py) · [Independent examples](tests/test_agent_bench.py) |
| Model window, queue prompt rules, stall causes | [Window measurement](deneyler/baglam_penceresi.py) · `WINDOWS` · `DRAFT_RULES` · [Decision](kararlar/0008-gece-istemi-ve-pencere.en.md) | [Measurement run](kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl) · [Prompt tests](tests/test_gece_model.py) · [Stall evidence](kanit/gece-002/takilma.json) |
| ARM64 boot, input and console | [Entry](boot/start.S) · [Rust main loop](boot/main.rs) · [Lines and commands](boot/console.rs) · [PL011](boot/uart.rs) | [Build](tools/build-boot.sh) · [VM test](tools/boot.py) · [Expectations and observations](kanit/arm64-ilk-001/seri-001/report.json) |
| On-screen counters, pointer and Mac launch | [Display](boot/display.rs) · [Bitmap type](boot/font.rs) · [Tablet input](boot/pointer.rs) · [Mac launcher](SezgiOS.command) | [Screen and click test](tools/test_screen.py) · [Mac window check](kanit/arm64-ekran-001/mac-pencere.json) |
| Virtual disk access | [Virtio block driver](boot/block.rs) · `Block::probe` | [QEMU disk test](tools/test_disk.py) |
| Persistent record format and commands | [Record selection and writes](boot/store.rs) · `load`, `save` · [Console input and responses](boot/disk_commands.rs) | [Sector fault tests](tests/storage_cases.rs) · [Design decision](kararlar/0004-kalici-deger.en.md) |
| Timer IRQ and task switching | [Rust tasks and policy](boot/timer.rs) · `timer_next` · [EL1 IRQ vector and context frames](boot/timer_vectors.S) | [Acceptance test](tools/test_tasks.py) · [Design decision](kararlar/0005-zamanlayici.en.md) |
| Rust and ARM64 hardware manuals, version differences and offline lookup | [Rust guide](rust-kaynaklari/README.en.md) | [Document reader](rust-kaynaklari/oku.py) · [Installer](rust-kaynaklari/hazirla.py) · [Hardware references](rust-kaynaklari/donanim.py) · [Reader test](tests/test_rust_lookup.py) |
| Rust system component, CPU slot selection | [Rust scheduling policy](crates/scheduler/src/lib.rs) · `decide` | [Rust tests](crates/scheduler/tests/policy.rs) · [Python parity test](tests/test_rust_policy.py) |
| Rust and Python performance, decision and logging costs | [Benchmark driver](kanit/rust-python-zaman-001/bench.py) | [Timing results](GUNLUK.en.md) |
| CPU scheduling, queues, lending idle slots | [cpu_odunc.py](deneyler/cpu_odunc.py) · `choose_queue` makes the decision and `simulate` applies it | [Scheduler tests](tests/test_cpu_odunc.py) |
| Fixed A,A,B baseline | [sabit_cpu.py](deneyler/sabit_cpu.py) | [Sample input](girdiler/ornek.json) · [Balanced input](girdiler/dengeli.json) |
| Running, logging, replaying and verifying an experiment | [kayit.py](kayit.py) · `ana` dispatches commands, `calistir` records a run and `dogrula` verifies it | [Recorder tests](tests/test_kayit.py) |
| A measurement and its raw evidence | [Project journal](GUNLUK.en.md) | Follow the run ID for that entry |
| Architecture and development decisions | [Record format](kararlar/0001-kayit-temeli.en.md) · [Local model's role](kararlar/0002-yerel-model.en.md) · [Module and language boundaries](kararlar/0003-moduller-ve-diller.en.md) | [Contributor instructions](AGENTS.en.md) |
| Language pairs and navigation | [Reading guide](README.en.md) | [Documentation tests](tests/test_docs.py) |

Use the [Rust example](crates/scheduler/examples/check_trace.rs) to inspect system policy decisions on the host. The Python experiment supplies the reference behavior on the same workload.

## Search

From the repository root, `rg` skips archived copies and raw model outputs by default. Review notes remain searchable. Find paths or symbols first, then read the relevant function.

```sh
rg --files -t py
rg -n 'pub fn decide' crates/
rg -n '^def (choose_queue|simulate)\(' deneyler/
rg -l 'idle (slot|slice)' -g '*.en.md'
rg -n --no-ignore 'B3' kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/kararlar.jsonl
```
