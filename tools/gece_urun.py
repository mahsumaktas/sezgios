"""Link accepted feature modules into the ARM64 kernel and verify its console, disk and display."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import tempfile
import time

if __package__:
    from . import boot, gece_kabul as gate, test_screen as screen, gece_dosya_test
else:
    import boot
    import gece_kabul as gate
    import test_screen as screen
    import gece_dosya_test

ROOT = gate.ROOT
MODULES = ("note_text note_command note_buffer note_app note_checksum note_pack note_unpack note_record "
           "monitor_input monitor_filter monitor_mode monitor_budget monitor_metrics monitor_app "
           "doc_name doc_pack doc_unpack doc_slot").split()
FEATURE_FILES = tuple(f"boot/{name}.rs" for name in MODULES)
TRUSTED_FILES = tuple(f"boot/{name}" for name in (
    "main.rs", "store.rs", "block.rs", "console.rs", "disk_commands.rs", "start.S",
    "link.ld", "uart.rs", "timer.rs", "timer_vectors.S", "display.rs", "font.rs", "pointer.rs"
)) + ("crates/scheduler/src/lib.rs", "gece/urun/console.rs", "gece/urun/display.rs", "gece/urun/files.rs")
ELF = "product.elf"
DISK = ROOT / ".sezgios/urun-disk.raw"


def _build(work, trusted, temp, log):
    src, out = temp / "src", temp / "out"
    src.mkdir()
    out.mkdir()
    for name in FEATURE_FILES:
        (src / Path(name).name).write_bytes(gate._source(work, Path(name)))
    (src / "features.rs").write_text("#![no_std]\n" + "".join(f"pub mod {n};\n" for n in MODULES))
    arch = platform.machine().replace("arm64", "aarch64")
    tc = gate._path(Path.home() / ".cache/sezgios/rustup/toolchains" / f"{gate.VERSION}-{arch}-apple-darwin")
    rustc = tc / "bin/rustc"
    profile = gate._profile(src, out, tc)
    until = time.monotonic() + 100
    if not gate._run([rustc, "-V"], profile, out, log, until).startswith(f"rustc {gate.VERSION} "):
        raise ValueError("pinned Rust compiler mismatch")
    flags = [rustc, "--edition=2021", "--target", gate.TARGET, "-Cpanic=abort", "-Copt-level=s",
             "-Crelocation-model=static", "--remap-path-prefix", f"{temp}=."]
    features = out / "libproduct_features.rlib"
    gate._run([*flags, "-Funsafe-code", "--crate-name=product_features", "--crate-type=rlib",
               src / "features.rs", "-o", features], profile, out, log, until)
    # Trust only fixed controller paths. The worker tree supplies pure feature modules alone.
    for name in TRUSTED_FILES:
        path = gate._path(trusted / name)
        target = src / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(path.read_bytes())
    scheduler = out / "libsezgi_scheduler.rlib"
    gate._run([*flags, "--crate-name=sezgi_scheduler", "--crate-type=rlib", src / "crates/scheduler/src/lib.rs",
               "-o", scheduler], profile, out, log, until)
    image = out / ELF
    gate._run([*flags, "--cfg=sezgi_screen", "--cfg=sezgi_product", src / "boot/main.rs", "--extern", f"product_features={features}",
               "--extern", f"sezgi_scheduler={scheduler}", f"-Clink-arg=-T{src / 'boot/link.ld'}",
               "-o", image], profile, out, log, until)
    return image


def _scenarios(image, temp, folder, report):
    binary = shutil.which("qemu-system-aarch64")
    if not binary:
        raise ValueError("missing qemu-system-aarch64")
    disk = temp / "scratch.raw"
    boot.create_store(disk)
    frame = temp / "frame.ppm"
    frame.touch()
    ramfb = temp / "ramfb"
    ramfb.mkdir()
    profile = ('(version 1)(allow default)(deny network*)(deny file-write*)'
               '(deny file-read-data (subpath "/Users") (subpath "/Volumes"))'
               '(allow file-read-data (literal ' + json.dumps(str(image)) + '))'
               '(allow file-read-data file-write-data (literal ' + json.dumps(str(disk)) + '))'
               '(allow file-write-data (literal ' + json.dumps(str(frame)) + ') (literal "/dev/null"))'
               '(allow file-read* file-write* (subpath ' + json.dumps(str(ramfb)) + '))')
    cmd = [gate.SANDBOX, "-p", profile, *boot.qemu_command(binary, image, disk=disk, graphical=True)]
    env = {"HOME": str(temp), "TMPDIR": str(ramfb), "PATH": os.defpath, "LC_ALL": "C"}
    report["qemu_version"] = subprocess.check_output([binary, "--version"], text=True, timeout=5,
                                                      env=env).splitlines()[0]
    def session(name):
        return boot.guest(cmd, folder, name, report["scenarios"], env=env)
    with session("edit") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("ping", "pong")
        vm.line("read", "EMPTY")
        vm.line("save 123", "SAVED 123")
        vm.line("set alpha", "NOTE alpha")
        vm.line("write", "WRITTEN")
        vm.line("add  beta", "NOTE alpha beta")
        vm.line("write", "WRITTEN")
        vm.line("clear", "NOTE ")
        vm.line("show", "NOTE ")
        for p, filt, mode, count, hint, total in (
                (100, 50, 0, 1, 6, 6), (100, 75, 1, 2, 2, 8),
                (0, 37, 1, 3, 2, 10), (0, 18, 0, 4, 6, 16)):
            status = f"pressure={filt} constrained={mode} samples={count} budget={hint} total={total}"
            vm.line(f"sample {p} 8", status)
        vm.line("monitor", status)
        vm.line("sample 7 x", "ERR sample")
        vm.line("a", "A=1 B=0")
        vm.line("set " + "z" * 64, "NOTE " + "z" * 64)
        vm.line("add Z", "ERR note")
        vm.line("observe", "pressure=59 constrained=0 samples=5 budget=1 total=17")
        vm.line("a", "A=2 B=0")
        vm.line("a", "A=3 B=0")
        vm.line("step", "pressure=79 constrained=1 samples=6 budget=2 total=19\r\n"
                "reserved=A selected=A\r\nreserved=A selected=A\r\nA=1 B=0")
    with session("reopen") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("show", "NOTE ")
        vm.line("read", "NOTE alpha beta")
        vm.line("load", "VALUE 123")
    with disk.open("r+b") as raw:
        raw.seek(3 * 512)
        raw.write(b"BAD!")
    with session("damaged") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("set draft", "NOTE draft")
        vm.line("read", "ERR corrupt")
        vm.line("show", "NOTE draft")
        vm.line("recover", "NOTE alpha")
        vm.line("write", "WRITTEN")
        vm.line("read", "NOTE alpha")
    gece_dosya_test.run(session, disk)
    with disk.open("r+b") as raw:
        raw.seek(127)
        raw.write(b"X")
    original = disk.read_bytes()
    with session("foreign") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("write", "ERR format")
    if disk.read_bytes() != original:
        raise ValueError("foreign disk changed")
    _screen_check(cmd, env, folder, temp, report)


def _screen_check(cmd, env, folder, temp, report):
    report["frames"] = []
    report["pointer"] = []
    controller, emulator = socket.socketpair()
    with controller, emulator:
        fd = emulator.fileno()
        args = [*cmd, "-chardev", f"socket,id=productqmp,fd={fd}", "-mon", "chardev=productqmp,mode=control"]
        with boot.guest(args, folder, "screen", report["scenarios"], pass_fds=(fd,), env=env) as vm:
            emulator.close()
            with screen.monitor_socket(controller) as qmp:
                vm.check("boot", boot.BOOT)
                screen.capture(qmp, temp, folder / "screen-empty.png", 0, 0, report["frames"])
                vm.line("set Alpha", "NOTE Alpha")
                vm.line("sample 100 8", "pressure=50 constrained=0 samples=1 budget=6 total=6")
                screen.pointer(qmp, report["pointer"], 463, 348, True)
                screen.capture(qmp, temp, folder / "screen-note.png", 0, 1, report["frames"])
                vm.line("status", "A=0 B=1")
                # Read the pixel glyphs, independently of the kernel's renderer.
                rgb = screen.read_frame(temp / "frame.ppm")
                def rows(x, y):
                    return [sum(16 >> col for col in range(5)
                                if screen.pixel(rgb, x + 2 * col + 1, y + 2 * row + 1) == "152838")
                            for row in range(7)]
                observed = [rows(48, 430), rows(92, 402), rows(290, 402), rows(488, 402)]
                five = [31, 16, 16, 30, 1, 1, 30]
                expected = [[14, 17, 17, 31, 17, 17, 17], five, five, [14, 16, 16, 30, 17, 17, 14]]
                report["panel_glyphs"] = {"expected": expected, "observed": observed}
                if observed != expected:
                    raise ValueError("note, length, pressure or budget glyph mismatch")


def product_check(task, work, logdir, reference=None):
    """Return (passed, detail), publishing launchable bytes only after every QEMU check."""
    try:
        work, logdir = gate._path(work), gate._path(logdir)
        if not work.is_relative_to(ROOT) or not logdir.is_relative_to(ROOT) or logdir.is_relative_to(work):
            raise ValueError("work and evidence require separate project directories")
        trusted = ROOT if reference is None else gate._path(reference)
        if trusted != ROOT and not trusted.is_relative_to(logdir):
            raise ValueError("trusted snapshot must be inside acceptance record")
        logdir.mkdir(parents=True, exist_ok=True)
        if (logdir / ELF).exists() or (logdir / "product.json").exists():
            raise ValueError("existing product evidence; use a fresh release directory")
        base = ROOT / ".sezgios"
        base.mkdir(exist_ok=True)
        report = {"passed": False, "scenarios": []}
        with tempfile.TemporaryDirectory(dir=base, prefix="product-") as temp, \
                (logdir / "product.log").open("x") as log:
            try:
                first, replay = Path(temp) / "first", Path(temp) / "replay"
                first.mkdir()
                replay.mkdir()
                image = _build(work, trusted, first, log)
                _scenarios(image, Path(temp), logdir, report)
                data = image.read_bytes()
                report["sha256"] = hashlib.sha256(data).hexdigest()
                duplicate = _build(work, trusted, replay, log)
                report["rebuild_sha256"] = hashlib.sha256(duplicate.read_bytes()).hexdigest()
                if report["sha256"] != report["rebuild_sha256"]:
                    raise ValueError("release builds differ for identical sources")
                with (logdir / ELF).open("xb") as output:
                    output.write(data)
                report["passed"] = True
            except (OSError, ValueError, EOFError, subprocess.SubprocessError) as exc:
                report["error"] = str(exc)
                raise
            finally:
                (logdir / "product.json").write_text(json.dumps(report, indent=2) + "\n")
        return True, str(logdir / ELF)
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as error:
        return False, str(error)


def launch(image: Path, disk: Path):
    image = gate._path(image)
    disk = gate._path(disk)
    if not image.is_relative_to(ROOT) or not disk.is_relative_to(ROOT):
        raise ValueError("product image and disk must be inside the project")
    if disk.exists() and disk.stat().st_nlink != 1:
        raise ValueError("product disk must have a single project-local name")
    report = json.loads((image.parent / "product.json").read_text())
    if not report.get("passed") or hashlib.sha256(image.read_bytes()).hexdigest() != report.get("sha256"):
        raise ValueError("product image does not match the accepted report")
    binary = shutil.which("qemu-system-aarch64")
    if not binary:
        raise ValueError("missing qemu-system-aarch64")
    return boot.run_interactive(binary, graphical=True, disk=boot.open_store(disk), image=image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    run.add_argument("image", type=Path)
    run.add_argument("--disk", type=Path, default=DISK)
    args = parser.parse_args()
    try:
        return launch(args.image, args.disk)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
