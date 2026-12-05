"""Run a local Pi coding agent in this SezgiOS checkout (Python 3.9+)."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

if __package__:
    from . import local_backend
    from .local_backend import PROFILES, backend, doctor
else:
    import local_backend
    from local_backend import PROFILES, backend, doctor


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "ajanlar/sezgios-rust"
PI_VERSION = "1.8.0"
DEFAULT_MODELS = {"mimar": "inkling", "gelistirici": "qwen4", "inceleyen": "qwen4"}
ROLES = {
    "mimar": ("Architect: design the smallest change and its acceptance test.", "read,grep,find,ls,rust_doc"),
    "gelistirici": ("Implementer: for a named Rust file, call read, then edit the smallest matching text block. End with the changed symbol and the test the reviewer should run.", "read,grep,find,ls,edit,write,rust_doc"),
    "inceleyen": ("Reviewer: inspect the diff and the draft, then run the relevant sezgi_check and cite its result.", "read,grep,find,ls,rust_doc,sezgi_changes,sezgi_check"),
}


def pi_binary():
    installed = ROOT / "ajanlar/runtime/node_modules/.bin/pi"
    name = os.environ.get("SEZGI_PI") or (installed if installed.is_file() else shutil.which("pi"))
    if not name or not os.access(name, os.X_OK):
        raise RuntimeError("Run npm ci --prefix ajanlar/runtime --ignore-scripts or set SEZGI_PI to the tested executable.")
    result = subprocess.run([str(name), "--version"], capture_output=True, text=True, timeout=8)
    if result.returncode or result.stdout.strip() != PI_VERSION:
        raise RuntimeError(f"Expected Pi Coding Agent {PI_VERSION} at {name}. Set SEZGI_PI to the tested executable.")
    return str(Path(name).absolute())


def instructions(role, language):
    suffix = ".en.md" if language == "en" else ".md"
    packet = (SKILL / ("SKILL" + suffix)).read_text(encoding="utf-8")
    # Markdown links are relative to the skill on disk. Pi tools start at the repository root.
    packet = packet.split("---", 2)[-1].replace("](../../", "](").replace("](SKILL", "](ajanlar/sezgios-rust/SKILL")
    return "\n\n".join((
        "You are a local SezgiOS Rust OS agent. Work in this checkout. "
        "Use the named tools directly. Read short excerpts, using offset and limit for long files. "
        "For a named source file start there. Cite paths and observed results. "
        "Answer in the user's language. " + ROLES[role][0] + "\nTools for this role: " + ROLES[role][1],
        (ROOT / ("AGENTS" + suffix)).read_text(encoding="utf-8"), packet,
    ))


def configure(directory, url, alias):
    profile = next((name for name, value in local_backend.LOCAL_ALIASES.items() if value == alias), "inkling")
    model = {"id": alias, "input": ["text"], "reasoning": False, "contextWindow": local_backend.window(profile),
             "maxTokens": 1800, "compat": {"supportsStore": False, "supportsDeveloperRole": False,
                                           "supportsReasoningEffort": False, "maxTokensField": "max_tokens"},
             "samplingParams": {"temperature": 0.1, "chat_template_kwargs":
                                ({"reasoning_effort": "none"} if alias == "inkling-unbound" else {"enable_thinking": False})}}
    provider = {"baseUrl": url, "api": "openai-completions", "apiKey": "local-only", "models": [model]}
    settings = {"defaultProvider": "sezgios", "defaultModel": alias, "enabledModels": ["sezgios/" + alias],
                "enableInstallTelemetry": False, "enableAnalytics": False, "lastChangelogVersion": PI_VERSION,
                "retry": {"enabled": False}, "compaction": {"enabled": True, "reserveTokens": 1800, "keepRecentTokens": 1600}}
    for name, data in (("models.json", {"providers": {"sezgios": provider}}), ("settings.json", settings)):
        (directory / name).write_text(json.dumps(data), encoding="utf-8")


def one_shot(child):
    final = None
    for line in child.stdout:
        event = json.loads(line)
        message = event.get("message", {})
        if event.get("type") == "message_end" and message.get("role") == "assistant":
            final = message
    code = child.wait()
    if code:
        return code
    if not final or final.get("stopReason") != "stop":
        reason = (final or {}).get("stopReason", "missing response")
        print(f"Incomplete local model turn ({reason}). See the role's session log.", file=sys.stderr)
        return 1
    answer = "\n".join(part["text"] for part in final["content"] if part.get("type") == "text").strip()
    if not answer:
        print("Local model returned no final text. See the role's session log.", file=sys.stderr)
        return 1
    print(answer)
    return 0


def run(args):
    pi = pi_binary()
    if args.doctor:
        print("Pi", PI_VERSION, pi)
        failed = False
        for name in ([args.model] if args.model else PROFILES):
            try:
                print(name, doctor(name))
            except (RuntimeError, OSError) as error:
                print(name, error, file=sys.stderr)
                failed = True
        return int(failed)
    profile = args.model or DEFAULT_MODELS[args.rol]
    with backend(profile) as (url, alias), tempfile.TemporaryDirectory(prefix="sezgios-pi-") as temp:
        directory = Path(temp)
        configure(directory, url, alias)
        sessions = ROOT / ".sezgios" / "sessions" / profile / args.rol
        sessions.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Pi selects a single loopback provider. Keep host credentials and global Pi profiles out of this session.
        env = {k: v for k, v in os.environ.items() if k in {
            "HOME", "PATH", "TERM", "COLORTERM", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR",
            "XDG_CACHE_HOME", "CARGO_HOME", "RUSTUP_HOME", "SEZGI_RUSTC", "NO_COLOR"}}
        env.update(PI_CODING_AGENT_DIR=temp, PI_OFFLINE="1", PI_TELEMETRY="0", NO_PROXY="127.0.0.1,localhost",
                   SEZGI_AGENT_PYTHON=sys.executable)
        command = [pi, "--offline", "--no-approve", "--no-context-files", "--no-mcp", "--no-skills",
                   "--no-extensions", "--extension", str(ROOT / "tools/pi_sezgi.ts"),
                   "--no-prompt-templates", "--no-themes", "--provider", "sezgios",
                   "--model", alias, "--models", "sezgios/" + alias, "--thinking", "off",
                   "--session-dir", str(sessions), "--system-prompt", instructions(args.rol, args.lang),
                   "--tools", ROLES[args.rol][1]]
        if args.devam:
            command.append("--continue")
        scripted = args.prompt is not None
        if scripted:
            command.extend(["--mode", "json", "--", "Task:\n" + args.prompt])
        with subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL if scripted else None,
                              stdout=subprocess.PIPE if scripted else None, text=True) as child:
            try:
                return one_shot(child) if scripted else child.wait()
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", choices=PROFILES, help="override the role's local model")
    parser.add_argument("--rol", choices=ROLES, default="mimar")
    parser.add_argument("--lang", choices=["tr", "en"], default="tr", help="language of the specialist packet")
    parser.add_argument("-p", "--prompt", help="one request and exit; omit for the interactive agent")
    parser.add_argument("--devam", action="store_true", help="continue the latest session for this model and role")
    parser.add_argument("--doctor", action="store_true", help="check local prerequisites without loading weights")
    args = parser.parse_args()
    def terminate(signum, _frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, terminate)
    try:
        return run(args)
    except KeyboardInterrupt:
        return 130
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
