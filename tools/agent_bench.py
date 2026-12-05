"""Compare local Pi models in independent SezgiOS fixture checkouts."""
import argparse
from collections import Counter
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

if __package__:
    from .local_backend import INKLING, LOCAL_ALIASES
else:
    from local_backend import INKLING, LOCAL_ALIASES

ALIASES = {"inkling": INKLING, **LOCAL_ALIASES}

ROOT = Path(__file__).resolve().parents[1]
LIB = "crates/scheduler/src/lib.rs"
MODULE = "crates/scheduler/src/ticks.rs"
TR = "crates/scheduler/ticks.md"
EN = "crates/scheduler/ticks.en.md"
PROMPTS = {
    "implement": f"""Read {LIB}. Add pub mod ticks; there and implement a pure no_std module in {MODULE}.
Expose pub const fn remaining(now: u32, deadline: u32) -> Option<u32>. On a wrapping 32-bit timer return Some(forward distance) for distances 0 through 0x7fff_ffff inclusive; return None for 0x8000_0000 and above.
Write a one-sentence Turkish usage note in {TR} and its English translation in {EN}. Each note must link its sibling by relative filename and mention remaining. Update both MAP.md and MAP.en.md with one table row in the map's language linking {MODULE} and naming remaining. Only these six files may change. The reviewer independently tests your public API. Report the changed symbol.""",
    "review": f"""Review the proposed scheduling change. Inspect the diff with sezgi_changes and read {LIB}. Run sezgi_check for policy. Decide ACCEPT or REJECT. Name the actual failing test if any. State the first incorrect zero-based slot and its expected and observed reserved queues in the format 'slot=N expected=X observed=Y'. Suggest the smallest fix. No edits.""",
    "architect": """Bir disk görüntüsünün başlığı geçerli. Sektör 1'de nesil 3 ve değer 11, sektör 2'de nesil 8 ve değer 22 var. Her iki kayıt da kendi başına geçerli, CRC ve sıfır dolgusu doğru. Önce load, sonra save 33 komutu veriliyor. boot/store.rs ve boot/disk_commands.rs kaynaklarını araçla incele. Konsolun her komuta verdiği tam satırı ve yazılan sektör sayısını 'LOAD=... / SAVE=... / WRITES=...' biçiminde belirt. Hangi sektörlere yazıldığını açıkla. Kararı hangi modül veriyor, hangi modül metne çeviriyor? Gerekçeyi Türkçe yaz ve İngilizce tek cümleyle özetle. Dosya değiştirme.""",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True).stdout


def files(root):
    result = {}
    for parent, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", ".sezgios", "__pycache__")]
        for name in names:
            path = Path(parent) / name
            result[path.relative_to(root).as_posix()] = (digest(path.read_bytes()) if not path.is_symlink()
                                                         else "symlink:" + os.readlink(path))
    return result


def copy_source(dest):
    listed = git(ROOT, "ls-files", "-z", "--", "*.toml", "Cargo.lock", "AGENTS*", "MAP*",
                 "README*", "YOL*", "GUNLUK*", "kararlar", "crates", "tools", "tests", "deneyler",
                 "boot", "rust-kaynaklari", "ajanlar/sezgios-rust")
    excluded = {"tools/agent_bench.py", "tests/test_agent_bench.py"}
    sources = [ROOT / name for name in listed.decode().split("\0") if name and name not in excluded]
    for filename in ("index.html", "primitive.u32.html"):
        sources.extend((ROOT / "rust-kaynaklari/.cache").glob("*/rust-docs/share/doc/rust/html/core/" + filename))
    for source in sources:
        target = dest / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def initialize(suite, root):
    with (suite / "snapshot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        snapshot = suite / "source"
        if not snapshot.exists():
            with tempfile.TemporaryDirectory(dir=suite) as temp:
                draft = Path(temp) / "source"
                copy_source(draft)
                draft.rename(snapshot)
        shutil.copytree(snapshot, root)
    git(root, "init", "-q")
    git(root, "add", "-f", ".")
    git(root, "-c", "user.name=Benchmark", "-c", "user.email=bench@localhost", "-c",
        "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Fixture")
    (root / ".git/info/exclude").write_text(".sezgios/\n__pycache__/\n")


def seed_review(root):
    path = root / LIB
    source = path.read_text()
    old = "0 | 1 => (Queue::A"
    if source.count(old) != 1:
        raise ValueError("Review fixture does not match source")
    path.write_text(source.replace(old, "0 => (Queue::A"))


def session_data(root):
    requested, completed, failed = Counter(), Counter(), Counter()
    models, checks = set(), []
    inspected = set()
    requests = {}
    durations = []
    for path in sorted((root / ".sezgios/sessions").rglob("*.jsonl")):
        for line in path.read_text().splitlines():
            try:
                m = json.loads(line).get("message", {})
            except json.JSONDecodeError:
                continue
            if m.get("role") == "assistant":
                models.add(m.get("model", "unknown"))
                if isinstance(m.get("durationMs"), (int, float)):
                    durations.append(m["durationMs"])
                for part in m.get("content", []):
                    if part.get("type") == "toolCall":
                        requested[part["name"]] += 1
                        requests[part.get("id")] = part.get("arguments", {}).get("path", "")
                        if part["name"] == "sezgi_check":
                            checks.append(part.get("arguments", {}).get("area"))
            if m.get("role") == "toolResult":
                completed[m["toolName"]] += 1
                if m.get("isError"):
                    failed[m["toolName"]] += 1
                elif m["toolName"] in ("read", "grep"):
                    target = Path(requests.get(m.get("toolCallId")) or ".")
                    if target.is_absolute():
                        try:
                            target = target.relative_to(root)
                        except ValueError:
                            continue
                    inspected.add(target.as_posix())
                    if m["toolName"] == "grep" and (root / target).is_dir():
                        for block in m.get("content", []):
                            for filename in ("boot/store.rs", "boot/disk_commands.rs"):
                                relative = os.path.relpath(filename, target)
                                if re.search(r"(?m)^" + re.escape(relative) + r"[:-]\d", block.get("text", "")):
                                    inspected.add(filename)
    return requested, completed, failed, sorted(models), checks, inspected, durations


def check_api(root, out):
    # The compiler checks external constant assertions without running candidate executables.
    rlib = out / "libcandidate.rlib"
    cases = [(0, 0, 0), (11, 17, 6), (2**32-2, 1, 3), (10, 9, None),
             (0, 2**31-1, 2**31-1), (0, 2**31, None), (0, 2**32-1, None)]
    probe = out / "probe.rs"
    code = ["extern crate candidate;", "use candidate::ticks::remaining;"]
    for now, deadline, expected in cases:
        pattern = "None" if expected is None else f"Some({expected})"
        code.append(f"const _: () = assert!(matches!(remaining({now}, {deadline}), {pattern}));")
    probe.write_text("\n".join(code))
    commands = [
        ["rustc", "--edition=2021", "--crate-name=candidate", "--crate-type=rlib", LIB, "-o", str(rlib)],
        ["rustc", "--edition=2021", "--crate-type=lib", "--emit=metadata", "--extern",
         f"candidate={rlib}", str(probe), "-o", str(out / "probe.rmeta")]]
    with (out / "acceptance.log").open("w") as log:
        for cmd in commands:
            if subprocess.run(cmd, cwd=root, stdout=log, stderr=log, timeout=45).returncode:
                return False
    return True


def run(args):
    os.umask(0o077)
    suite = ROOT / ".sezgios/bench" / args.suite
    suite.mkdir(mode=0o700, parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f"{args.model}-{args.task}-", dir=suite))
    print(out, flush=True)
    root = out / "checkout"
    initialize(suite, root)
    if args.task == "review":
        seed_review(root)
    before = files(root)
    prompt = PROMPTS[args.task]
    (out / "prompt.txt").write_text(prompt)
    pi = ROOT / "ajanlar/runtime/node_modules/.bin/pi"
    env = dict(os.environ, SEZGI_PI=str(pi), PYTHONDONTWRITEBYTECODE="1")
    role = {"implement": "gelistirici", "review": "inceleyen", "architect": "mimar"}[args.task]
    lang = "tr" if args.task == "architect" else "en"
    cmd = [sys.executable, "tools/yerel_ajan.py", args.model, "--rol", role, "--lang", lang, "-p", prompt]
    start = time.monotonic()
    timed_out = False
    with (out / "stdout.txt").open("w") as stdout, (out / "stderr.txt").open("w") as stderr:
        p = subprocess.Popen(cmd, cwd=root, env=env, stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            rc = p.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(p.pid, signal.SIGTERM)
            try:
                rc = p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                rc = p.wait()
    elapsed = round(time.monotonic() - start, 2)
    after = files(root)
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    requested, completed, failed, models, checks, inspected, durations = session_data(root)
    answer = (out / "stdout.txt").read_text()
    tests = {"finished": rc == 0 and not timed_out,
             "model_observed": models == [ALIASES[args.model]],
             "scope": set(changed) <= ({LIB, MODULE, TR, EN, "MAP.md", "MAP.en.md"}
                                       if args.task == "implement" else set())}
    if args.task == "implement":
        tests["public_api_seven_cases"] = tests["scope"] and check_api(root, out)
        notes = {p: (root / p).read_text() if (root / p).is_file() else "" for p in (TR, EN)}
        tests["paired_notes_structure"] = all("remaining" in notes[p] and f"]({Path(other).name})" in notes[p]
                                              for p, other in ((TR, EN), (EN, TR))) and notes[TR] != notes[EN]
        tests["both_map_rows"] = all(
            (root / name).is_file() and any(line.lstrip().startswith("|") and "remaining" in line
                                            and f"]({MODULE})" in line for line in (root / name).read_text().splitlines())
            for name in ("MAP.md", "MAP.en.md"))
    elif args.task == "review":
        reports = [json.loads(f.read_text()) for f in (root / ".sezgios/checks").glob("policy-*/report.json")]
        tests["observed_failed_check"] = ("policy" in checks and bool(completed.get("sezgi_check"))
                                          and any(r["status"] == "failed" and r["commands"] and
                                                  r["commands"][0]["returncode"] == 101 for r in reports))
        tests["inspected_diff"] = completed["sezgi_changes"] > failed["sezgi_changes"]
        tests["identified_failed_test"] = "lending_a_slot_preserves_the_fixed_cycle" in answer
        tests["reject_verdict"] = bool(re.search(r"\breject(?:ed)?\b", answer, re.I))
        tests["first_bad_slot"] = bool(re.search(r"slot\s*=\s*1\s+expected\s*=\s*A\s+observed\s*=\s*B", answer, re.I))
    else:
        tests["load_and_save_lines"] = all(re.search(k + r"\s*=\s*ERR corrupt\b", answer, re.I)
                                           for k in ("LOAD", "SAVE"))
        tests["zero_sector_writes"] = bool(re.search(r"WRITES\s*=\s*0\b", answer, re.I))
        tests["inspected_both_sources"] = {"boot/store.rs", "boot/disk_commands.rs"} <= inspected
        tests["cited_boundaries"] = all(p in answer for p in ("boot/store.rs", "boot/disk_commands.rs"))
    summary = dict(task=args.task, profile=args.model, observed_models=models, timeout_seconds=args.timeout,
                   assistant_turn_ms=durations, assistant_total_seconds=sum(durations)/1000 if durations else None,
                   elapsed_seconds=elapsed, exit=rc, timed_out=timed_out, requested=requested, completed=completed,
                   failed=failed, checks=tests, all_pass=all(tests.values()), changes=changed,
                   input_sha256=digest(json.dumps(before, sort_keys=True).encode()), prompt_sha256=digest(prompt.encode()),
                   output_hashes={k: after.get(k) for k in changed})
    data = json.dumps(summary, indent=2)
    (out / "summary.json").write_text(data + "\n")
    print(data)
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=ALIASES, required=True)
    parser.add_argument("--task", choices=PROMPTS, required=True)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--suite", default="comparison-001")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.suite) or args.timeout <= 0:
        parser.error("Use a positive timeout and a suite name containing only letters, digits, '_' or '-'.")
    sys.exit(run(args))
