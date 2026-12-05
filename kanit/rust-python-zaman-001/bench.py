"""Run from any directory with python3 bench.py > raw.json. Uses a temporary target and trace."""
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from deneyler.cpu_odunc import choose_queue

COUNT = 150_000
PAIRS = 12
SEED = 2049
MODES = ("select", "reason", "log")
NAMES = ("A", "A", "B")
STATES = tuple({"A": bool(i & 1), "B": bool(i & 2)} for i in range(4))
CODES = {None: 0, "A": 1, "B": 2}


def numeric_select(slot, bits):
    # Mirror the Rust API without formatting the Python reference's explanation.
    reserved = NAMES[slot % 3]
    a_ready, b_ready = bool(bits & 1), bool(bits & 2)
    if reserved == "A":
        ready, other, other_ready = a_ready, "B", b_ready
    else:
        ready, other, other_ready = b_ready, "A", a_ready
    if ready:
        return reserved, reserved
    return reserved, other if bits & 4 and other_ready else None


def python_sample(mode, inputs, decisions, trace):
    results = bytearray(len(inputs))
    with trace.open("wb") as output:
        start = time.perf_counter_ns()
        for slot, bits in enumerate(inputs):
            if mode == "select":
                reserved, selected = numeric_select(slot, bits)
            else:
                reserved = NAMES[slot % 3]
                policy = "odunc" if bits & 4 else "sabit"
                selected, why = choose_queue(policy, reserved, STATES[bits & 3])
                if mode == "log":
                    output.write(f"{reserved}\t{selected or '-'}\t{why}\n".encode("utf-8"))
                    output.flush()
            results[slot] = (3 if reserved == "B" else 0) + CODES[selected]
        nanos = time.perf_counter_ns() - start
    decisions.write_bytes(results)
    return nanos


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(folder):
    rng = random.Random(SEED)
    inputs = bytes(rng.choice((1, 2, 3, 5, 6, 7)) for _ in range(COUNT))
    source = folder / "input"
    decisions, trace = folder / "decisions", folder / "trace"
    source.write_bytes(inputs)
    # Full ordered oracle from the existing implementation, outside the timed loops.
    expected = bytearray()
    for slot, bits in enumerate(inputs):
        reserved = NAMES[slot % 3]
        pick, _ = choose_queue("odunc" if bits & 4 else "sabit", reserved, STATES[bits & 3])
        expected.append((3 if reserved == "B" else 0) + CODES[pick])
    target = folder / "target"
    build = ["cargo", "build", "--offline", "--locked", "--release", "-p", "sezgi-scheduler",
             "--example", "time_policy", "--target-dir", str(target)]
    subprocess.run(build, cwd=ROOT, check=True)
    binary = target / "release/examples" / ("time_policy.exe" if os.name == "nt" else "time_policy")
    details = {}
    for mode in MODES:
        samples = []
        trace_hash = None
        for pair in range(PAIRS + 1):
            order = ["rust", "python"] if pair % 2 else ["python", "rust"]
            record = {"order": order}
            for language in order:
                command = [binary] if language == "rust" else [sys.executable, __file__, "--sample"]
                nanos = int(subprocess.check_output([*command, mode, source, decisions, trace]))
                if decisions.read_bytes() != expected:
                    raise RuntimeError(f"Decision sequence mismatch: {mode}, {pair}, {language}")
                if mode == "log":
                    actual = digest(trace)
                    if trace_hash is not None and actual != trace_hash:
                        raise RuntimeError("Trace content mismatch")
                    trace_hash = actual
                record[language] = nanos
            if pair:
                samples.append(record)
        med = {lang: statistics.median(s[lang] for s in samples) for lang in ("rust", "python")}
        details[mode] = {"pairs_ns": samples, "median_ns": med, "ratio_of_medians": med["python"] / med["rust"],
                         "trace_bytes": trace.stat().st_size, "trace_sha256": trace_hash}
    return {"seed": SEED, "decisions_per_sample": COUNT, "warmup_pairs_per_mode": 1, "pairs_per_mode": PAIRS,
            "input_sha256": digest(source), "decision_sha256": hashlib.sha256(expected).hexdigest(),
            "python": sys.version, "rustc": subprocess.check_output(["rustc", "-Vv"], text=True).strip(),
            "platform": platform.platform(), "machine": platform.machine(),
            "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "cpu": subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
                   if sys.platform == "darwin" else platform.processor(), "modes": details}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--sample"]:
        mode, source, decisions, trace = sys.argv[2:]
        print(python_sample(mode, Path(source).read_bytes(), Path(decisions), Path(trace)))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(measure(Path(tmp)), ensure_ascii=False, indent=2))
