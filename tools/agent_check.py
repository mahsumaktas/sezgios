#!/usr/bin/env python3
"""Run one local SezgiOS acceptance check and retain its command output."""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUEST_TESTS = {
    "console": ("boot.py", "test"),
    "screen": ("test_screen.py",),
    "storage": ("test_disk.py", "--screen"),
    "timer": ("test_tasks.py",),
}


def unit_test(filename):
    if not (ROOT / "tests" / filename).is_file():
        raise FileNotFoundError(ROOT / "tests" / filename)
    return [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", filename, "-v"]


def commands(area, out):
    if area == "docs":
        yield ROOT, unit_test("test_docs.py")
        return
    if area == "policy":
        yield ROOT, ["cargo", "test", "--offline", "--locked", "-p", "sezgi-scheduler",
                     "--target-dir", str(out / "cargo")]
        yield ROOT, unit_test("test_rust_policy.py")
        return
    if area == "storage":
        binary = str(out / "storage-cases")
        yield ROOT, ["rustc", "--edition", "2021", "--test", "tests/storage_cases.rs", "-o", binary]
        yield ROOT, [binary]

    # The builders and runners locate the ELF relative to their own file.
    # A private root prevents simultaneous builds from replacing the image.
    guest = out / "guest"
    for directory in ("boot", "crates"):
        shutil.copytree(ROOT / directory, guest / directory)
    (guest / "tools").mkdir()
    script, *args = GUEST_TESTS[area]
    for filename in {"build-boot.sh", "boot.py", script}:
        shutil.copyfile(ROOT / "tools" / filename, guest / "tools" / filename)
    if area != "screen":
        yield guest, ["sh", "tools/build-boot.sh", "serial"]
    if area in ("screen", "storage"):
        yield guest, ["sh", "tools/build-boot.sh", "screen"]
    yield guest, [sys.executable, f"tools/{script}", *args, "--output", str(out / "vm")]


def save_report(path, report):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def stop_group(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
        deadline = time.monotonic() + 0.5
        while time.monotonic() < deadline:
            process.poll()
            os.killpg(process.pid, 0)
            time.sleep(0.02)
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    return process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area", choices=sorted({"docs", "policy", *GUEST_TESTS}))
    area = parser.parse_args().area
    base = ROOT / ".sezgios/checks"
    base.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f"{area}-", dir=base))
    path = out / "report.json"
    report = {"area": area, "passed": False, "status": "running", "commands": []}
    interrupted = None

    def interrupt(signum, frame):
        # Only set a flag. Raising here can orphan a process during Popen.
        nonlocal interrupted
        interrupted = signum

    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, interrupt)
    save_report(path, report)
    print(path, flush=True)
    try:
        for index, (cwd, argv) in enumerate(commands(area, out), start=1):
            if interrupted:
                break
            step = {"argv": argv, "cwd": str(cwd), "returncode": None,
                    "stdout": f"{index}.stdout.log", "stderr": f"{index}.stderr.log"}
            report["commands"].append(step)
            save_report(path, report)
            with (out / step["stdout"]).open("xb") as stdout, (out / step["stderr"]).open("xb") as stderr:
                process = subprocess.Popen(argv, cwd=cwd, stdout=stdout, stderr=stderr,
                                           start_new_session=True)
                while not interrupted:
                    try:
                        status = process.wait(timeout=0.1)
                        break
                    except subprocess.TimeoutExpired:
                        continue
                if interrupted:
                    step["returncode"] = stop_group(process)
                    break
            step["returncode"] = status
            if status:
                report["status"] = "failed"
                print(f"Failed command {index}. See {out / step['stderr']}", file=sys.stderr)
                return status if status > 0 else 128 - status
        if interrupted:
            report["status"] = "interrupted"
            report["signal"] = signal.Signals(interrupted).name
            return 128 + interrupted
        report["status"] = "passed"
        report["passed"] = True
        return 0
    except OSError as error:
        report["status"] = "failed"
        report["error"] = str(error)
        print(error, file=sys.stderr)
        return 1
    finally:
        save_report(path, report)


if __name__ == "__main__":
    sys.exit(main())
