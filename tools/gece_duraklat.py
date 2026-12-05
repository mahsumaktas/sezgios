"""Pause the local queue holding the selected run.lock and confirm its checkpoint."""
import fcntl
import json
import os
import re
import signal
import subprocess
import time


def idle(lock):
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    fcntl.flock(lock, fcntl.LOCK_UN)
    return True


def output(*command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=8)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "Süreç denetimi başarısız.")
    return result.stdout


def runner(root, path):
    # macOS lsof lists open descriptors but does not reliably show BSD flock mode.
    pids = {s for s in output("/usr/sbin/lsof", "-nP", "-t", str(path)).splitlines()
            if s.isdecimal() and int(s) != os.getpid()}
    matches = []
    for pid in pids:
        identity = output("/bin/ps", "-ww", "-p", pid, "-o", "uid=,command=").strip().split(maxsplit=1)
        if len(identity) != 2 or identity[0] != str(os.getuid()):
            continue
        if not re.fullmatch(r".*/(?:Python|python3(?:\.\d+)?) -I -B -u tools/gece\.py(?: .*)?", identity[1]):
            continue
        cwd = output("/usr/sbin/lsof", "-a", "-p", pid, "-d", "cwd", "-Fn").splitlines()
        if "n" + str(root) in cwd:
            matches.append(int(pid))
    if len(matches) != 1:
        raise RuntimeError("Bu kuyruğun çalışan süreci doğrulanamadı.")
    return matches[0]


def checkpoint(folder):
    p = folder / "durum.json"
    return json.loads(p.read_text()) if p.is_file() else {}


def pause(root, folder, timeout=45):
    path = folder / "run.lock"
    if path.resolve() != path or root not in path.parents:
        raise ValueError("Geçersiz kuyruk yolu.")
    if not path.is_file():
        print("Kuyruk zaten kapalı.")
        return 0
    with path.open("r") as lock:
        if idle(lock):
            print("Kuyruk zaten kapalı.")
            return 0
        with (folder / "duraklat.lock").open("a") as control:
            try:
                fcntl.flock(control, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("Duraklatma isteği zaten işleniyor.")
                return 0
            # Allow initialization, Git publication and final cleanup to finish.
            # The original launcher already catches SIGTERM and saves its checkpoint.
            while not idle(lock):
                state = checkpoint(folder)
                active = [i["stage"] for i in state.get("tasks", {}).values()
                          if i["stage"] not in ("accepted", "blocked", "retry")]
                if state.get("status") == "running" and any(
                        s in ("design", "develop", "inspect", "review") for s in active):
                    try:
                        pid = runner(root, path)
                        if not idle(lock):
                            os.kill(pid, signal.SIGTERM)
                    except (RuntimeError, ProcessLookupError):
                        if not idle(lock):
                            raise
                    break
                time.sleep(0.2)
            end = time.monotonic() + timeout
            while not idle(lock) and time.monotonic() < end:
                time.sleep(0.2)
            state = checkpoint(folder)
            if idle(lock) and state.get("status") in ("paused", "complete", "limit", "blocked"):
                print(state["status"], folder / "RAPOR.md")
                return 0
            print("Duraklama henüz doğrulanamadı. Gece.command --durum ile kontrol et.")
            return 2
