"""Run SezgiOS acceptance probes inside a default-deny macOS sandbox."""
import json
import os
from pathlib import Path
import platform
import re
import resource
import signal
import stat
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TARGET = "aarch64-unknown-none-softfloat"
VERSION = "1.100.0"
DEVELOPER = Path("/Applications/Xcode.app/Contents/Developer")
XBIN = DEVELOPER / "Toolchains/XcodeDefault.xctoolchain/usr/bin"
SDK = DEVELOPER / "Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
SANDBOX = "/usr/bin/sandbox-exec"


def _path(path):
    path = Path(path).absolute()
    if path != path.resolve():
        raise ValueError(f"symbolic or noncanonical path: {path}")
    return path


def _source(base, name):
    if name.is_absolute() or ".." in name.parts or name.suffix != ".rs":
        raise ValueError(f"invalid Rust source: {name}")
    path = _path(base / name)
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 512 * 1024:
        raise ValueError(f"invalid source type or size: {name}")
    return path.read_bytes()


def _filters(kind, paths):
    return " ".join(f"({kind} {json.dumps(str(p))})" for p in paths)


def _profile(stage, out, toolchain, binary=None):
    system = ["/System/Library", "/usr/lib", "/System/Volumes/Preboot/Cryptexes/OS/usr/lib"]
    reads = system + ([stage, out, toolchain, DEVELOPER] if binary is None else [])
    host = toolchain.name.removeprefix(f"{VERSION}-")
    executables = ([toolchain / "bin/rustc", XBIN / "clang", XBIN / "ld",
                    toolchain / "lib/rustlib" / host / "bin/rust-lld"]
                   if binary is None else [binary])
    rules = ["(version 1)", "(deny default)", '(import "dyld-support.sb")',
             '(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name "kern.usrstack64") (sysctl-name "kern.osrelease"))',
             f"(allow file-read* {_filters('subpath', reads)} {_filters('literal', executables)})",
             f"(allow process-exec {_filters('literal', executables)})"]
    if binary is None:
        rules.extend(["(allow process-fork)", f"(allow file-write* (subpath {json.dumps(str(out))}))"])
    return "\n".join(rules)


def _limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (128 << 20, 128 << 20))


def _digest(output, limit=900):
    """Keep the first compiler errors and failed assertions. The tail alone showed only notes."""
    lines = output.splitlines()
    keep = set()
    for i, line in enumerate(lines):
        if re.match(r"error(?:\[E\d{4}\])?: ", line):
            span = 6
        elif "panicked at" in line:
            span = 4
        elif line.startswith("test ") and line.endswith(" FAILED"):
            span = 1
        else:
            continue
        keep.update(range(i, min(i + span, len(lines))))
    picked = "\n".join(lines[i] for i in sorted(keep))
    return (picked or output[-450:])[:limit]


def _run(cmd, profile, out, log, deadline):
    log.write("argv " + json.dumps(list(map(str, cmd))) + "\n")
    log.flush()
    with tempfile.TemporaryFile(dir=out) as capture:
        env = {"HOME": str(out), "TMPDIR": str(out), "PATH": str(XBIN),
               "SDKROOT": str(SDK), "LC_ALL": "C", "RUST_TEST_THREADS": "1"}
        proc = subprocess.Popen([SANDBOX, "-p", profile, *map(str, cmd)], cwd=out, env=env,
                                stdin=subprocess.DEVNULL, stdout=capture, stderr=subprocess.STDOUT,
                                start_new_session=True, preexec_fn=_limits)
        try:
            result = proc.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            capture.seek(0)
            output = capture.read(256 * 1024).decode(errors="replace")
            log.write(output + "\n")
        if result:
            raise ValueError(f"{Path(cmd[0]).name} exited {result}: {_digest(output)}")
        return output


def verify(task, work, logdir, timeout=120, reference=None):
    """Return (passed, detail). The controller owns the tasks and log destination."""
    try:
        work, logdir = _path(work), _path(logdir)
        if not work.is_relative_to(ROOT) or not logdir.is_relative_to(ROOT) or logdir.is_relative_to(work):
            raise ValueError("acceptance inputs and logs require separate project directories")
        logdir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", prefix="kabul-", suffix=".log",
                                         dir=logdir, delete=False) as log:
            try:
                trusted = ROOT if reference is None else _path(reference)
                if trusted != ROOT and not trusted.is_relative_to(logdir):
                    raise ValueError("trusted source snapshot must belong to this acceptance record")
                _verify(task, work, logdir, log, time.monotonic() + timeout, trusted)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
                log.write(f"FAIL {exc}\n")
                return False, f"{exc} ({log.name})"
            return True, log.name
    except (OSError, ValueError) as exc:
        return False, str(exc)


def guest_sources(task):
    if not task.get("guest"):
        return []
    variant = task.get("guest_variant")
    if variant == "svc":
        wrapper = ["gece/svc/main.rs", "gece/svc/entry.S"]
    elif variant is None:
        wrapper = ["gece/guest/main.rs"]
    else:
        raise ValueError("Unknown guest fixture")
    return wrapper + ["boot/start.S", "boot/link.ld", "boot/uart.rs"]


def _verify(task, work, logdir, log, deadline, trusted):
    if platform.system() != "Darwin" or not Path(SANDBOX).is_file():
        raise ValueError("macOS sandbox-exec is required")
    probe = Path(task["probe"])
    modules = [Path(n) for n in [*task["files"], *task.get("context", [])]]
    if probe.parent != Path("gece/kabul") or any(n.parts[:1] not in (("boot",), ("crates",)) for n in modules):
        raise ValueError("candidate and trusted probe must have separate source paths")
    if task.get("checks"):
        raise ValueError("unsupported additional acceptance check")
    toolchain = _path(Path.home() / ".cache/sezgios/rustup/toolchains" /
                      f"{VERSION}-{platform.machine().replace('arm64', 'aarch64')}-apple-darwin")
    compiler = toolchain / "bin/rustc"
    base = _path(ROOT / ".sezgios")
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="accept-", dir=base) as d:
        stage, out = Path(d) / "src", Path(d) / "out"
        stage.mkdir()
        out.mkdir()
        for name in [probe, *modules]:
            source = _source(trusted if name == probe else work, name)
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source)
        profile = _profile(stage, out, toolchain)
        version = _run([compiler, "-V"], profile, out, log, deadline)
        if not version.startswith(f"rustc {VERSION} "):
            raise ValueError("pinned rustc version mismatch")
        binary = out / "probe"
        flags = [compiler, "--edition=2021", "--crate-name=gece_probe", "-Funsafe-code", stage / probe]
        archive = out / "libgece_probe.rlib"
        log.write(f"target {TARGET}\n")
        _run([*flags, "--crate-type=rlib", "--target", TARGET, "-Cpanic=abort", "-o", archive],
             profile, out, log, deadline)
        log.write("host acceptance\n")
        _run([*flags, "--test", "-C", f"linker={XBIN / 'clang'}", "-o", binary],
             profile, out, log, deadline)
        result = _run([binary, "--exact", "tests::acceptance", "--test-threads=1"],
                      _profile(stage, out, toolchain, binary), out, log, deadline)
        if "test tests::acceptance ... ok" not in result or "test result: ok. 1 passed;" not in result:
            raise ValueError("independent acceptance test did not finish")
        log.write("candidate and contract unit tests\n")
        try:
            _run([binary, "--test-threads=1"], _profile(stage, out, toolchain, binary), out, log, deadline)
        except ValueError as exc:
            # The note-text drafts of 5 Dec 2026 passed the probe and failed their own length tests.
            raise ValueError("The frozen probe passed. The candidate's own unit tests failed; fix or "
                             f"remove the failing test: {exc}") from exc
        if task.get("guest"):
            guest = stage / "guest"
            guest.mkdir()
            for source in guest_sources(task):
                path = _path(trusted / source)
                (guest / path.name).write_bytes(path.read_bytes())
            elf = out / "guest.elf"
            _run([compiler, "--edition=2021", "--target", TARGET, guest / "main.rs", "-Cpanic=abort",
                  "-Crelocation-model=static", "-Copt-level=s", "--extern", f"gece_probe={archive}",
                  f"-Clink-arg=-T{guest / 'link.ld'}", "-o", elf], profile, out, log, deadline)
            for artifact in (archive, elf):
                with (logdir / artifact.name).open("xb") as dest:
                    dest.write(_path(artifact).read_bytes())
