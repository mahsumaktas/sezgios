"""Run or resume the bounded SezgiOS development queue, entirely inside the project."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))
from tools.gece_guest import guest_check
from tools.gece_kabul import verify, guest_sources
from tools.gece_model import ask
from tools.gece_plan import load_plan
from tools import gece_urun
from tools.local_backend import check_private_lock

MAX_ATTEMPTS = 3
# An unattended run gives every stalled task this many rounds of MAX_ATTEMPTS before it stops.
# On 5 Dec 2026 the queue stopped after one round and waited for a manual restart.
ROUNDS = 3
STATE = "durum.json"


def git(folder, *args, raw=False):
    env = {"PATH": os.defpath, "HOME": str(folder), "LC_ALL": "C",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0",
           "GIT_AUTHOR_NAME": "SezgiOS", "GIT_AUTHOR_EMAIL": "gece@localhost",
           "GIT_COMMITTER_NAME": "SezgiOS", "GIT_COMMITTER_EMAIL": "gece@localhost"}
    cmd = ["/usr/bin/git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
           "-c", "core.fsmonitor=false", "-c", "gc.auto=0", *map(str, args)]
    run = subprocess.run(cmd, cwd=folder, env=env, capture_output=True, timeout=120)
    if run.returncode:
        raise RuntimeError(run.stderr.decode(errors="replace").strip() or "Git command failed")
    return run.stdout if raw else run.stdout.decode().rstrip("\n")


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def atomic(path, data):
    payload = data.encode("utf-8") if isinstance(data, str) else data
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
        temporary = handle.name
    os.replace(temporary, path)


def save(folder, state):
    state["updated"] = stamp()
    atomic(folder / STATE, json.dumps(state, indent=2, ensure_ascii=False) + "\n")


def emit(folder, task, event, detail=""):
    entry = {"utc": stamp(), "task": task, "event": event, "detail": detail}
    with (folder / "olaylar.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"{task} · {event} {detail[:180]}", flush=True)


def new_state(root, folder, fingerprint):
    base = git(root, "rev-parse", "HEAD")
    repo = folder / "depo.git"
    git(folder, "init", "--bare", repo)
    # Fetch a single local commit. Worktrees and Git refs belong to this private repo.
    git(repo, "fetch", "--no-tags", root, base)
    git(repo, "update-ref", "refs/heads/kaynak", base)
    state = {"version": 1, "base": base, "plan": fingerprint, "tip": base,
             "tasks": {}, "last_work": None, "status": "ready"}
    save(folder, state)
    return state


def current_work(folder, item):
    path = folder / item["attempt"] / "calisma"
    if path.resolve() != path or folder not in path.parents:
        raise ValueError("Invalid candidate worktree path")
    return path


def begin(folder, state, task, item):
    prior = item.get("attempt")
    parent = folder / "denemeler" / task["id"]
    parent.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="tur-", dir=parent))
    work = attempt / "calisma"
    git(folder / "depo.git", "worktree", "add", "--detach", work, state["tip"])
    # Carry only the previous draft, including a rejected one. Other accepted work
    # is inherited from the tip. No commands or file paths come from a model.
    if prior:
        previous = current_work(folder, item)
        for name in task["files"]:
            source = previous / name
            if source.is_file() and source == source.resolve() and source.stat().st_size <= 48000:
                destination = work / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                # read_text() would turn CRLF into LF and reject bytes that are not UTF-8.
                atomic(destination, source.read_bytes())
    item.update(attempt=attempt.relative_to(folder).as_posix(), stage="design" if not item.get("design") else "develop")
    save(folder, state)
    emit(folder, task["id"], "deneme", item["attempt"])


def hashes(work, paths):
    result = {}
    for name in paths:
        p = work / name
        if not p.is_file() or p.resolve() != p or p.stat().st_nlink != 1 or p.stat().st_size > 48000:
            raise ValueError(f"Invalid module {name}")
        result[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def snapshot(work, head, sources, destination):
    for name in sources:
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git(work, "cat-file", "blob", head + ":" + name, raw=True))


def frozen_check(task, work, log):
    trusted = log / "girdiler"
    sources = [task["probe"], *guest_sources(task)]
    snapshot(work, git(work, "rev-parse", "HEAD"), sources, trusted)
    return verify(task, work, log, reference=trusted)


def notes(work, task):
    note_dir = work / "gece/notlar"
    note_dir.mkdir(exist_ok=True)
    paths = []
    for language, suffix, other, label in (("tr", "", ".en", "English"), ("en", ".en", "", "Türkçe")):
        title = task["title_" + language]
        file = f"{task['id']}{suffix}.md"
        sibling = f"{task['id']}{other}.md"
        sources = " · ".join(f"[{p}](../../{p})" for p in task["files"])
        probe = task["probe"]
        content = f"# {title}\n\n[{label}]({sibling})\n\n{task['accept_'+language]}\n\n{sources} · [{probe}](../../{probe})\n"
        atomic(note_dir / file, content)
        name = "MAP" + suffix + ".md"
        m = work / name
        old = m.read_text()
        row = f"| {title} | [{task['files'][0]}]({task['files'][0]}) | [{title}](gece/notlar/{file}) · [{probe}]({probe}) |\n"
        if row not in old:
            first = re.search(r"(?m)^\|[-| :]+\|\n", old)
            if not first:
                raise ValueError(f"Missing code map table in {name}")
            atomic(m, old[:first.end()] + row + old[first.end():])
        paths.extend([name, "gece/notlar/" + file])
    return paths


def publish(folder, state, task, item, work):
    if hashes(work, task["files"]) != item["hashes"]:
        raise ValueError("Draft changed after independent verification")
    subject = f"SezgiOS {task['id']} · {task['title_en']}"
    head = git(work, "rev-parse", "HEAD")
    if head == state["tip"]:
        for name in task["context"]:
            if (work / name).read_bytes() != git(work, "cat-file", "blob", head + ":" + name, raw=True):
                raise ValueError("Accepted dependency changed: " + name)
        paths = task["files"] + notes(work, task)
        git(work, "add", "--", *paths)
        staged = set(git(work, "diff", "--cached", "--name-only").splitlines())
        if staged != set(paths) or git(work, "diff", "--name-only") or git(work, "ls-files", "--others", "--exclude-standard"):
            raise ValueError("Candidate differs from the accepted file scope")
        git(work, "diff", "--cached", "--check")
        git(work, "commit", "-m", subject)
        head = git(work, "rev-parse", "HEAD")
    elif (git(work, "show", "-s", "--format=%P%n%s", head) != state["tip"] + "\n" + subject
          or git(work, "status", "--porcelain")):
        raise ValueError("Unexpected commit while resuming publication")
    item.update(stage="accepted", commit=head)
    state.update(tip=head, last_work=str(work.relative_to(folder)))
    save(folder, state)
    git(folder / "depo.git", "update-ref", "refs/heads/kabul", head)
    emit(folder, task["id"], "kabul", head)


def evaluate(folder, state, task, item, model, check, guest):
    name = task["id"]
    if item["stage"] in ("new", "retry", "blocked"):
        begin(folder, state, task, item)
    work = current_work(folder, item)
    evidence = work.parent
    handoff = {"feedback": item.get("feedback", "")}
    if item["stage"] == "design":
        emit(folder, name, "mimar")
        try:
            item["design"] = model("mimar", task, work, handoff, evidence / "mimar")
        except ValueError as error:
            # On 5 Dec 2026 Inkling returned the same 11 kB loop of template tokens in three
            # attempts for alpha-note-app. A low-temperature retry repeats it; Qwen4 designs instead.
            emit(folder, name, "mimar-yedek", str(error)[:300])
            item["design"] = model("mimar", task, work, handoff, evidence / "mimar-yedek", profile="qwen4")
        item["stage"] = "develop"
        save(folder, state)
    handoff["design"] = item["design"]
    if item["stage"] == "develop":
        emit(folder, name, "gelistirici")
        model("gelistirici", task, work, handoff, evidence / "gelistirici")
        item.update(stage="inspect", hashes=hashes(work, task["files"]))
        save(folder, state)
    if item["stage"] in ("inspect", "test", "review"):
        if hashes(work, task["files"]) != item["hashes"]:
            raise ValueError("Candidate changed between phases")
    if item["stage"] == "inspect":
        emit(folder, name, "kaynak-incelemesi")
        review = model("inceleyen", task, work, dict(handoff, stage="source_review"), evidence / "okuma")
        if not review.startswith("ACCEPT\n"):
            raise ValueError(review)
        item["stage"] = "test"
        save(folder, state)
    if item["stage"] == "test":
        emit(folder, name, "bagimsiz-test")
        log = Path(tempfile.mkdtemp(prefix="kabul-", dir=evidence))
        passed, report = check(task, work, log)
        if passed and Path(report).is_absolute() and Path(report).parent == log:
            lines = Path(report).read_text().splitlines()
            summary = [s for s in lines if s.startswith(("rustc ", "target ", "host acceptance",
                                                         "candidate and contract", "test result:"))]
            cases = [s for s in lines if s.startswith("test ") and not s.startswith("test result:")]
            report = "\n".join(summary + cases)[:1600]
        if passed and task.get("guest"):
            if task.get("guest_variant") == "svc":
                passed, serial = guest(log, expected=b"SEZGI EL0 SVC PASS\r\n")
            else:
                passed, serial = guest(log)
            report += "\n" + serial
        atomic(log / "sonuc.json", json.dumps({"passed": passed, "result": report}, ensure_ascii=False) + "\n")
        if not passed:
            raise ValueError("Independent acceptance: " + report)
        item.update(stage="review", gate=report, gate_folder=log.relative_to(folder).as_posix())
        save(folder, state)
    if item["stage"] == "review":
        emit(folder, name, "son-inceleme")
        review = model("inceleyen", task, work, dict(handoff, stage="verified", gate=item["gate"]), evidence / "inceleyen")
        if not review.startswith("ACCEPT\n"):
            raise ValueError(review)
        item.update(stage="publish", verdict=review)
        save(folder, state)
    # A pause is delivered after the commit, checkpoint and ref agree.
    masked = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGALRM})
    try:
        publish(folder, state, task, item, work)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, masked)


def report(folder, state, tasks):
    rows = []
    for task in tasks:
        item = state["tasks"].get(task["id"], {})
        rows.append(f"| {task['id']} | {task['title_tr']} / {task['title_en']} | {item.get('stage','pending')} "
                    f"| {item.get('commit','')[:10]} |")
    body = "# SezgiOS · Durum / Status\n\n" + state["status"] + "\n\n"
    if state.get("last_work"):
        body += f"[Son kabul edilen çalışma / Latest accepted tree]({state['last_work']}/)\n\n"
    release = state.get("release")
    if release:
        body += f"[ARM64 sürüm deneyi / Release test]({release['folder']}/product.json)\n\n"
        if release.get("error"):
            body += release["error"][:1500] + "\n\n"
    body += "| ID | Görev / Task | Aşama / Stage | Git |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"
    for name, item in state["tasks"].items():
        if item.get("feedback") and item["stage"] != "accepted":
            body += f"\n{name}\n\n{item['feedback'][:1500]}\n"
    atomic(folder / "RAPOR.md", body)


def release_image(folder, state):
    record = state.get("release", {})
    if record.get("tip") != state["tip"] or not record.get("sha256"):
        return None
    image = folder / record["folder"] / gece_urun.ELF
    if (image.resolve() != image or folder not in image.parents or not image.is_file()
            or hashlib.sha256(image.read_bytes()).hexdigest() != record["sha256"]):
        return None
    report_path = image.parent / "product.json"
    if report_path.resolve() != report_path:
        return None
    try:
        proof = json.loads(report_path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(proof, dict) or proof.get("passed") is not True or proof.get("sha256") != record["sha256"]:
        return None
    return image


def build_release(folder, state):
    if release_image(folder, state):
        return True
    log = Path(tempfile.mkdtemp(prefix="surum-", dir=folder))
    repo = folder / "depo.git"
    state["status"] = "release-testing"
    save(folder, state)
    emit(folder, "0.1-alpha", "surum-testi", log.name)
    # Accepted modules come from the final commit; the board and verifier glue
    # are frozen at queue creation. No mutable attempt workspace participates.
    snapshot(repo, state["tip"], gece_urun.FEATURE_FILES, log / "kabul")
    snapshot(repo, state["base"], gece_urun.TRUSTED_FILES, log / "girdiler")
    ok, detail = gece_urun.product_check({}, log / "kabul", log, reference=log / "girdiler")
    record = {"tip": state["tip"], "folder": log.name}
    image = log / gece_urun.ELF
    if ok:
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        evidence = json.loads((log / "product.json").read_text())
        ok = evidence.get("passed") is True and evidence.get("sha256") == digest
        if ok:
            record["sha256"] = digest
        else:
            detail = "Image and release report differ"
    if not ok:
        record["error"] = detail
    state["release"] = record
    emit(folder, "0.1-alpha", "surum-kabul" if ok else "surum-engeli", str(record.get("sha256", detail)))
    return ok


def drive(root, folder, limit=None, pilot=False, model=ask, check=frozen_check, guest=guest_check, alpha=False,
          rounds=1):
    plan, fingerprint, owners, inputs = load_plan(root, alpha)
    tasks = plan["tasks"][:2] if pilot else plan["tasks"]
    if (folder / STATE).is_file():
        state = json.loads((folder / STATE).read_text())
        if state["version"] != 1 or state["plan"] != fingerprint:
            raise ValueError("Saved run and installed plan/fixtures differ. Original evidence preserved.")
    else:
        state = new_state(root, folder, fingerprint)
    git(folder / "depo.git", "update-ref", "refs/heads/kabul", state["tip"])
    for key in (*inputs, *(t["probe"] for t in tasks)):
        if git(folder / "depo.git", "show", state["base"] + ":" + key) != (root / key).read_text().rstrip("\n"):
            raise ValueError("Queue inputs must match the committed baseline: " + key)
    failures = {}
    count = 0
    round_no = 1
    state["status"] = "running"
    save(folder, state)
    report(folder, state, tasks)
    try:
        while limit is None or count < limit:
            done = {name for name, v in state["tasks"].items() if v["stage"] == "accepted"}
            ready = [t for t in tasks if t["id"] not in done and failures.get(t["id"], 0) < MAX_ATTEMPTS
                     and all(owners[p] in done for p in t["context"])]
            if not ready:
                stalled = sorted(name for name, n in failures.items() if n >= MAX_ATTEMPTS)
                if stalled and round_no < rounds:
                    # Each new attempt carries the latest gate feedback, so a later round can differ.
                    round_no += 1
                    failures.clear()
                    emit(folder, "-", "yeni-tur", f"{round_no}/{rounds} " + ", ".join(stalled))
                    continue
                state["status"] = "complete" if len(done) == len(tasks) else "blocked"
                break
            # Resume the unfinished worktree before retrying older blocked tasks.
            # Publishing another task first would move its expected parent commit.
            task = next((t for t in ready if state["tasks"].get(t["id"], {}).get("stage")
                         in ("design", "develop", "inspect", "test", "review", "publish")), ready[0])
            name = task["id"]
            item = state["tasks"].setdefault(name, {"stage": "new"})
            try:
                evaluate(folder, state, task, item, model, check, guest)
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
                if item["stage"] in ("accepted", "publish"):
                    # An interrupted Git operation must be reconciled against its
                    # existing commit before another task changes the parent tip.
                    raise
                failures[name] = failures.get(name, 0) + 1
                item.update(stage="blocked" if failures[name] == MAX_ATTEMPTS else "retry",
                            feedback=str(error)[-2200:])
                emit(folder, name, item["stage"], item["feedback"])
                save(folder, state)
            else:
                count += 1
            report(folder, state, tasks)
        else:
            state["status"] = "complete" if all(state["tasks"].get(t["id"], {}).get("stage") == "accepted" for t in tasks) else "limit"
        if alpha and state["status"] == "complete":
            state["status"] = "complete" if build_release(folder, state) else "blocked"
    except KeyboardInterrupt:
        state["status"] = "paused"
        emit(folder, "-", "duraklatildi")
    except Exception:
        state["status"] = "interrupted"
        raise
    finally:
        save(folder, state)
        report(folder, state, tasks)
    print(state["status"], folder / "RAPOR.md", flush=True)
    return 2 if state["status"] == "blocked" else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--durum", action="store_true", help="show progress without starting the queue")
    parser.add_argument("--duraklat", action="store_true", help="pause the running queue and confirm its checkpoint")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prova", action="store_true", help="first two dependent tasks in the original persistent pilot")
    mode.add_argument("--onceki", action="store_true", help="resume the original memory-only queue")
    mode.add_argument("--ac", action="store_true", help="open the verified alpha from the main queue")
    mode.add_argument("--onizleme", action="store_true", help="open the verified reference demo on its own disk")
    mode.add_argument("--plan", action="store_true", help="list the alpha tasks, dates and release check without starting")
    parser.add_argument("--adet", type=int, help="stop after this many further accepted tasks")
    parser.add_argument("--dakika", type=int, help="pause after this many minutes")
    args = parser.parse_args()
    if args.duraklat and (args.durum or args.ac or args.onizleme or args.plan or
                          args.adet is not None or args.dakika is not None):
        parser.error("--duraklat accepts only an optional --prova or --onceki")
    if args.plan:
        plan, _, _, _ = load_plan(ROOT, alpha=True)
        print(f"SezgiOS 0.1-alpha | {len(plan['tasks'])} görev / tasks")
        for week, window in enumerate(plan["weeks"], 1):
            print(f"\n{window['start']} – {window['end']}")
            for task in plan["tasks"]:
                if task["week"] == week:
                    print(f"  {task['id']}  {task['title_tr']} / {task['title_en']}")
        print("\nQEMU ürün kabulü ve açılabilir imaj / Integrated QEMU release and bootable image")
        return 0
    if args.adet is not None and args.adet < 1:
        parser.error("--adet must be positive")
    if args.dakika is not None and not 1 <= args.dakika <= 44640:
        parser.error("--dakika must be between 1 and 44640")
    folder = ROOT / ".sezgios/gece" / ("prova" if args.prova else "ana" if args.onceki else "alfa")
    if folder.resolve() != folder:
        raise ValueError("Run directory must be inside the project")
    if args.duraklat:
        from tools.gece_duraklat import pause
        return pause(ROOT, folder)
    if args.ac or args.onizleme:
        if args.durum or args.adet is not None or args.dakika is not None:
            parser.error("Choose launch or queue options")
        if args.onizleme:
            image = ROOT / ".sezgios/alfa-onizleme" / gece_urun.ELF
            disk = ROOT / ".sezgios/alfa-onizleme/kullanici.raw"
        else:
            record = folder / STATE
            state = json.loads(record.read_text()) if record.is_file() else {}
            image = release_image(folder, state) if state.get("status") == "complete" else None
            disk = gece_urun.DISK
        if not image or not image.is_file():
            print("İmaj henüz hazır değil / Image not ready.", file=sys.stderr)
            return 2
        return gece_urun.launch(image, disk)
    if args.durum:
        record = folder / STATE
        if record.is_file():
            state = json.loads(record.read_text())
            print(state["status"], state["updated"])
            for name, item in state["tasks"].items():
                print(name, item["stage"], item.get("commit", "")[:12])
            if state["last_work"]:
                print(folder / state["last_work"])
            if state.get("release"):
                print(folder / state["release"]["folder"] / "product.json")
            print(folder / "RAPOR.md")
        else:
            print("Henüz koşu yok / No run yet")
        return 0
    os.umask(0o077)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Çalıştırıcı zaten etkin / Already running", file=sys.stderr)
            return 2
        check_private_lock()
        if args.dakika is not None:
            signal.signal(signal.SIGALRM, signal.default_int_handler)
            signal.setitimer(signal.ITIMER_REAL, args.dakika * 60)
        try:
            return drive(ROOT, folder, args.adet, args.prova, alpha=not (args.prova or args.onceki),
                         rounds=ROUNDS)
        finally:
            if args.dakika is not None:
                signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
