"""Check timer-driven task progress and console recovery on a single-core QEMU guest."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from boot import BOOT, KERNEL, PROMPT, create_store, guest, qemu_command, readable


def run_tasks(vm):
    step = {"name": "tasks", "input_hex": b"tasks\n".hex(), "passed": False,
            "expected": "tasks echo, ticks=6, positive A and B, prompt"}
    vm.checks.append(step)
    vm.sent.write(b"tasks\n")
    vm.process.stdin.write(b"tasks\n")
    vm.process.stdin.flush()
    frame = vm.read_prompt()
    step["observed"] = readable(frame)
    match = re.fullmatch(rb"tasks\r\nticks=([0-9]{1,10}) A=([0-9]{1,20}) B=([0-9]{1,20})\r\n"
                         + re.escape(PROMPT), frame)
    if not match:
        raise ValueError(f"unexpected tasks response: {frame!r}")
    ticks, a, b = map(int, match.groups())
    step["counts"] = {"ticks": ticks, "A": a, "B": b}
    if ticks != 6 or a == 0 or b == 0:
        raise ValueError(f"expected six ticks and progress by both tasks: {frame!r}")
    step["passed"] = True
    return ticks


def check_workers(image, trace, ticks, checks):
    symbols = subprocess.check_output(["nm", "-S", str(image)], text=True, timeout=10)
    ranges = {}
    for address, size, name in re.findall(
            r"(?m)^([0-9a-fA-F]+) ([0-9a-fA-F]+) [Tt] timer_task_([ab])$", symbols):
        start = int(address, 16)
        ranges[name] = range(start, start + int(size, 16))
    pcs = [int(value, 16) for value in re.findall(rb"\.\.\.with ELR 0x([0-9a-fA-F]+)", trace)]
    workers = [next((name for name, addresses in ranges.items() if pc in addresses), "?")
               for pc in pcs]
    expected = ["a", "b"] * (ticks // 2)
    checks.append({"name": "interrupted instruction alternates between ELF worker functions",
                   "expected": expected, "observed": workers, "interrupted_pc": list(map(hex, pcs)),
                   "symbol_ranges": {k: [hex(v.start), hex(v.stop)] for k, v in ranges.items()},
                   "passed": workers == expected})
    if workers != expected:
        raise ValueError(f"expected alternating interrupted workers; observed {workers}")


def verify(binary, image, out, report, disk):
    create_store(disk)
    for name in ("repeat", "cold"):
        trace = out / (name + ".irq")
        args = qemu_command(binary, image, disk=disk) + [
            "-d", "int", "-D", str(trace), "-trace", "gic_acknowledge_irq"]
        with guest(args, out, name, report["scenarios"]) as vm:
            vm.check("boot", BOOT)
            vm.line("status", "A=0 B=0")
            if name == "repeat":
                vm.line("b", "A=0 B=1")
                vm.line("next", "reserved=A selected=-")
                vm.line("next", "reserved=A selected=-")
                vm.line("lend", "policy=lend")
                vm.line("save 73", "SAVED 73")
            ticks = run_tasks(vm)
            vm.line("ping", "pong")
            if name == "repeat":
                vm.line("status", "A=0 B=1")
                vm.line("next", "reserved=B selected=B")
                vm.line("b", "A=0 B=1")
                ticks += run_tasks(vm)
                vm.line("next", "reserved=A selected=B")
            vm.line("load", "VALUE 73")
            vm.line("status", "A=0 B=0")

        raw = trace.read_bytes()
        actual = len(re.findall(rb"(?m)^Taking exception [0-9]+ \[IRQ\]", raw))
        check = {"name": "QEMU IRQ entries match reported timer ticks", "expected": ticks,
                 "observed": actual, "passed": actual == ticks}
        vm.checks.append(check)
        if actual != ticks:
            raise ValueError(f"{name}: QEMU observed {actual} IRQs, guest reported {ticks}")
        sources = [int(source) for source in re.findall(rb"acknowledged irq ([0-9]+)", raw)]
        vm.checks.append({"name": "GIC acknowledges only physical timer PPI 30",
                          "expected": [30] * ticks, "observed": sources,
                          "passed": sources == [30] * ticks})
        if sources != [30] * ticks:
            raise ValueError(f"{name}: unexpected GIC interrupt sources: {sources}")
        check_workers(image, raw, ticks, vm.checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=KERNEL)
    parser.add_argument("--output", type=Path, required=True, help="new directory for evidence")
    args = parser.parse_args()
    out = args.output.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        parser.exit(1, f"Cannot create evidence directory: {error}\n")
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "passed": False,
              "scenarios": []}
    try:
        binary = shutil.which("qemu-system-aarch64")
        if not binary:
            raise FileNotFoundError("install qemu-system-aarch64")
        report["qemu_version"] = subprocess.check_output(
            [binary, "--version"], text=True, timeout=5).splitlines()[0]
        image = args.image.resolve()
        report["kernel_sha256"] = hashlib.sha256(image.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory(prefix="sezgios-tasks-") as scratch:
            verify(binary, image, out, report, Path(scratch) / "private.raw")
        report["passed"] = True
    except (OSError, EOFError, ValueError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        print(f"Task checks failed: {error}", file=sys.stderr)
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        with (out / "report.json").open("x") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
    print(out)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
