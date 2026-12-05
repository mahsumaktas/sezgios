"""Loopback llama.cpp endpoints for the host-side SezgiOS coding agent."""

import fcntl
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


HOST = "127.0.0.1"
INKLING_PORT = 8088
INKLING = "inkling-unbound"
QWEN = "qwen-local"
MODEL = Path.home() / "Models/obliterated/Qwen3.8-27B-OBLITERATED-Q4_K_M.gguf"
SERVER = Path.home() / ".local/share/inkling-unbound/runtime/llama-b12921/llama-server"
TEMPLATE = Path.home() / ".local/share/ozgur/qwen-tools.jinja"
LOCK = Path.home() / ".cache/sezgios/local-backend.lock"


def read_json(port, path):
    # HTTPConnection connects directly and never follows redirects or proxy settings.
    conn = http.client.HTTPConnection(HOST, port, timeout=2)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"{path} returned HTTP {response.status}")
        return json.loads(response.read(1024 * 1024))
    finally:
        conn.close()


def has_alias(payload, expected):
    data = payload.get("data") if isinstance(payload, dict) else None
    return isinstance(data, list) and any(
        isinstance(item, dict) and item.get("id") == expected for item in data
    )


def ready(port, alias):
    try:
        health = read_json(port, "/health")
        return (isinstance(health, dict) and health.get("status") == "ok"
                and has_alias(read_json(port, "/v1/models"), alias))
    except (OSError, ValueError, http.client.HTTPException):
        return False


def qwen_files():
    model = Path(os.environ.get("SEZGI_QWEN_GGUF", MODEL)).expanduser()
    default_server = SERVER if SERVER.is_file() else shutil.which("llama-server")
    server = os.environ.get("SEZGI_LLAMA_SERVER") or default_server
    if not model.is_file() or not model.stat().st_size:
        raise RuntimeError(f"Qwen GGUF missing at {model}. Set SEZGI_QWEN_GGUF.")
    server = Path(server).expanduser() if server else None
    if not server or not server.is_file() or not os.access(server, os.X_OK):
        raise RuntimeError("Set SEZGI_LLAMA_SERVER to an executable llama-server.")
    return server.resolve(), model.resolve()


def template_args(model):
    template = os.environ.get("SEZGI_QWEN_TEMPLATE")
    if not template and model != MODEL.resolve():
        return []
    path = Path(template or TEMPLATE).expanduser()
    if not path.is_file():
        raise RuntimeError(f"Qwen tool template missing at {path}. Set SEZGI_QWEN_TEMPLATE.")
    return ["--chat-template-file", str(path.resolve())]


def doctor(profile):
    """Check local prerequisites without running inference or starting a server."""
    if profile == "inkling":
        if not ready(INKLING_PORT, INKLING):
            raise RuntimeError("Inkling unavailable or wrong alias. Run ~/.local/bin/inkling-unbound start.")
        return f"{INKLING} at http://{HOST}:{INKLING_PORT}/v1"
    if profile == "qwen":
        server, model = qwen_files()
        template_args(model)
        return f"{model} via {server}"
    raise ValueError(f"Unknown model profile: {profile}")


def wait_for_inkling():
    deadline = time.monotonic() + 150
    announced = False
    while True:
        try:
            props = read_json(INKLING_PORT, "/props")
        except ConnectionRefusedError:
            return
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise RuntimeError("Unable to check Inkling memory state. Run inkling-unbound status.") from exc
        sleeping = props.get("is_sleeping") if isinstance(props, dict) else None
        if sleeping is True:
            return
        if sleeping is not False:
            raise RuntimeError("Unknown Inkling memory state. Run inkling-unbound status.")
        if time.monotonic() >= deadline:
            raise RuntimeError("Inkling remains active. Retry Qwen after the Inkling session becomes idle.")
        if not announced:
            print("Waiting for Inkling to release model memory (up to 150 s).", file=sys.stderr, flush=True)
            announced = True
        time.sleep(2)


@contextmanager
def backend(profile):
    """Yield (OpenAI base URL, alias) while the selected local backend is available."""
    if profile not in ("inkling", "qwen"):
        raise ValueError(f"Unknown model profile: {profile}")
    LOCK.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with LOCK.open("a") as lock:
        # Concurrent Inkling clients can share its server. Qwen owns the model memory.
        mode = fcntl.LOCK_SH if profile == "inkling" else fcntl.LOCK_EX
        try:
            fcntl.flock(lock, mode | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another SezgiOS model session is using local model memory.") from exc
        if profile == "inkling":
            doctor(profile)
            yield f"http://{HOST}:{INKLING_PORT}/v1", INKLING
        else:
            with qwen_backend() as endpoint:
                yield endpoint


@contextmanager
def qwen_backend():
    server, model = qwen_files()
    template = template_args(model)
    wait_for_inkling()
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    command = [str(server), "--offline", "--model", str(model), "--alias", QWEN,
               "--host", HOST, "--port", str(port), "--ctx-size", "8192", "--parallel", "1",
               "--jinja", *template, "--chat-template-kwargs", '{"enable_thinking":false}',
               "--reasoning-budget", "0"]
    print("Loading local Qwen model…", file=sys.stderr, flush=True)
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 180
            while process.poll() is None:
                if ready(port, QWEN):
                    yield f"http://{HOST}:{port}/v1", QWEN
                    return
                if time.monotonic() >= deadline:
                    raise RuntimeError("Qwen did not become ready within 180 s.")
                time.sleep(0.5)
            log.seek(max(0, log.seek(0, os.SEEK_END) - 1500))
            raise RuntimeError(f"Qwen exited ({process.returncode}). {log.read().decode(errors='replace')}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
