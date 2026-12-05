"""Run or test the SezgiOS ARM64 serial console with local QEMU."""
import argparse
import hashlib
import json
import os
import select
import shutil
import stat
import subprocess
import sys
import tempfile
import termios
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "target/sezgi-boot/kernel.elf"
SCREEN = ROOT / "target/sezgi-boot/screen.elf"
USER_DISK = ROOT / ".sezgios" / "disk.raw"
DISK_SIZE = 64 * 1024
PROMPT = b"sezgi> "
BOOT = b"SEZGI BOOT 1\r\n" + PROMPT
DEADLINE = 8


def create_store(path):
    """Publish a fully initialized raw image without replacing an existing file."""
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent) as staged:
        staged.write(b"SEZGI-DISK-1")
        staged.truncate(DISK_SIZE)
        staged.flush()
        os.fsync(staged.fileno())
        os.link(staged.name, path)


def open_store(path):
    path = Path(path).absolute()
    if not path.exists():
        try:
            create_store(path)
        except FileExistsError:
            pass  # Another launcher published its completed image first.
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != DISK_SIZE:
        raise ValueError(f"Expected a regular {DISK_SIZE}-byte SezgiOS image: {path}")
    return path


def qemu_command(binary, image, interactive=False, graphical=False, window=False,
                 disk=None, readonly=False):
    command = [binary, "-no-user-config", "-nodefaults", "-machine", "virt-10.0,gic-version=2",
               "-cpu", "cortex-a53", "-accel", "tcg", "-m", "128M", "-smp", "1",
               "-nic", "none", "-monitor", "none",
               "-serial", "mon:stdio" if interactive else "stdio", "-kernel", str(image)]
    if graphical or disk is not None:
        command.extend(["-global", "virtio-mmio.force-legacy=false"])
    if graphical:
        command.extend(["-name", "SezgiOS", "-device", "ramfb", "-device", "virtio-tablet-device"])
    if disk is not None:
        node = {"driver": "raw", "node-name": "sezgi-store", "read-only": readonly,
                "file": {"driver": "file", "filename": str(Path(disk).absolute())}}
        command.extend(["-blockdev", json.dumps(node),
                        "-device", "virtio-blk-device,drive=sezgi-store,write-cache=on"])
    if not window:
        command.extend(["-display", "none"])
    elif sys.platform == "darwin":
        command.extend(["-display", "cocoa,show-cursor=on"])
    return command


def readable(raw):
    """The .serial and .input files retain every byte."""
    return raw.replace(b"\r\n", b"\n").decode("ascii", "backslashreplace")


class Console:
    def __init__(self, process, sent, received, checks):
        self.process = process
        self.sent = sent
        self.received = received
        self.checks = checks
        self.pending = b""

    def read_prompt(self, timeout=DEADLINE):
        end = time.monotonic() + timeout
        while PROMPT not in self.pending:
            remaining = end - time.monotonic()
            if remaining <= 0 or not select.select([self.process.stdout], [], [], remaining)[0]:
                raise TimeoutError("serial prompt timed out")
            chunk = os.read(self.process.stdout.fileno(), 4096)
            if not chunk:
                raise EOFError("QEMU exited before the serial prompt")
            self.received.write(chunk)
            self.pending += chunk
            if len(self.pending) > 65536:
                raise ValueError("serial output exceeded 64 KiB without a complete frame")
        frame, prompt, self.pending = self.pending.partition(PROMPT)
        return frame + prompt

    def check(self, name, expected, wire=b""):
        step = {"name": name, "input_hex": wire.hex(), "expected": readable(expected), "passed": False}
        self.checks.append(step)
        if wire:
            self.sent.write(wire)
            self.process.stdin.write(wire)
            self.process.stdin.flush()
        actual = self.read_prompt()
        step["observed"] = readable(actual)
        if actual != expected:
            raise ValueError(f"{name}: expected {expected!r}, got {actual!r}")
        step["passed"] = True

    def line(self, command, reply):
        wire = command.encode("ascii")
        self.check(command, wire + b"\r\n" + reply.encode("ascii") + b"\r\n" + PROMPT, wire + b"\n")


@contextmanager
def guest(command, folder, name, scenarios, *, pass_fds=(), env=None):
    checks = []
    record = {"name": name, "qemu": command, "checks": checks}
    scenarios.append(record)
    with (folder / (name + ".input")).open("xb") as sent, \
         (folder / (name + ".serial")).open("xb") as received, \
         (folder / (name + ".stderr")).open("xb") as errors:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=errors, bufsize=0, pass_fds=pass_fds, env=env)
        try:
            yield Console(process, sent, received, checks)
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
            # A broken guest must not produce an unbounded in-memory transcript on exit.
            with process.stdout, process.stdin:
                received.write(process.stdout.read(65536))
            record["qemu_exit_after_cleanup"] = process.returncode


def smoke(binary, folder, scenarios):
    command = qemu_command(binary, KERNEL)
    with guest(command, folder, "console", scenarios) as vm:
        vm.check("boot", BOOT)
        vm.check("help CRLF", b"help\r\nhelp ping a b next fixed lend status save N load tasks\r\n" + PROMPT, b"help\r\n")
        vm.line("ping", "pong")
        for erase in (b"\x08", b"\x7f"):
            vm.check("edit " + erase.hex(), b"pinq\x08 \x08g\r\npong\r\n" + PROMPT, b"pinq" + erase + b"g\r")
        vm.line("unknown", "ERR command")
        vm.line("x" * 32, "ERR command")
        vm.check("oversized line discards tail", b"x" * 32 + b"\r\nERR line\r\n" + PROMPT,
                 b"x" * 33 + b"\x08" * 34 + b"a\n")
        vm.line("status", "A=0 B=0")
        vm.line("fixed", "policy=fixed")
        vm.line("b", "A=0 B=1")
        vm.line("next", "reserved=A selected=-")
        vm.line("status", "A=0 B=1")
        vm.line("lend", "policy=lend")
        vm.line("next", "reserved=A selected=B")
        vm.line("next", "reserved=B selected=-")
        vm.line("a", "A=1 B=0")
        vm.line("b", "A=1 B=1")
        vm.line("next", "reserved=A selected=A")
        vm.line("next", "reserved=A selected=B")
        vm.line("a", "A=1 B=0")
        vm.line("status", "A=1 B=0")
    # The previous VM ended with a pending job, lending enabled and slot B due.
    with guest(command, folder, "cold-reboot", scenarios) as vm:
        vm.check("boot", BOOT)
        vm.line("status", "A=0 B=0")
        vm.line("b", "A=0 B=1")
        vm.line("next", "reserved=A selected=-")
    # AArch64 'b .' branches to itself. This image cannot emit a boot marker.
    silent = folder / "silent.img"
    silent.write_bytes(bytes.fromhex("00 00 00 14"))
    with guest(qemu_command(binary, silent), folder, "silent-control", scenarios) as vm:
        step = {"name": "silent image must time out while QEMU remains alive", "passed": False}
        vm.checks.append(step)
        try:
            vm.read_prompt(timeout=1.0)
        except TimeoutError:
            if vm.pending or vm.process.poll() is not None:
                raise ValueError("silent control produced output or QEMU exited")
        else:
            raise ValueError("silent image unexpectedly produced a prompt")
        step["passed"] = True


def run_tests(binary, folder):
    if folder:
        folder = folder.resolve()
        folder.mkdir(parents=True, exist_ok=False)
    else:
        base = KERNEL.parent / "runs"
        base.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(dir=base, prefix="serial-"))
    print(folder, flush=True)
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "scenarios": [],
              "kernel_sha256": hashlib.sha256(KERNEL.read_bytes()).hexdigest(), "passed": False}
    try:
        version = subprocess.run([binary, "--version"], check=True, capture_output=True,
                                 text=True, timeout=5)
        report["qemu_version"] = version.stdout.splitlines()[0]
        smoke(binary, folder, report["scenarios"])
        report["passed"] = True
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        raise
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        with (folder / "report.json").open("x") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
    print("All serial checks passed.")


def run_interactive(binary, graphical=False, disk=None, image=None):
    print("SezgiOS: Ctrl+A, then x to quit QEMU.", file=sys.stderr, flush=True)
    command = qemu_command(binary, image or (SCREEN if graphical else KERNEL), interactive=True,
                           graphical=graphical, window=graphical, disk=disk)
    if not sys.stdout.isatty():
        os.execv(binary, command)
    fd = sys.stdout.fileno()
    original = termios.tcgetattr(fd)
    serial = original.copy()
    # The UART already sends CRLF. A terminal with ONLCR would add a second CR.
    serial[1] &= ~termios.ONLCR
    try:
        termios.tcsetattr(fd, termios.TCSANOW, serial)
        return subprocess.call(command)
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, original)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run", help="open console; quit with Ctrl+A then x")
    run.add_argument("--screen", action="store_true", help="also open the guest display window")
    storage = run.add_mutually_exclusive_group()
    storage.add_argument("--disk", type=Path, default=USER_DISK,
                         help="persistent SezgiOS image (default: .sezgios/disk.raw)")
    storage.add_argument("--volatile", action="store_true", help="run without a disk")
    test = sub.add_parser("test", help="run bounded serial checks on fresh QEMU guests")
    test.add_argument("--output", type=Path, help="new directory for raw logs and report.json")
    args = parser.parse_args()
    binary = shutil.which("qemu-system-aarch64")
    graphical = args.action == "run" and args.screen
    if not (SCREEN if graphical else KERNEL).is_file():
        variant = " screen" if graphical else ""
        parser.exit(1, f"Missing kernel. Run: sh tools/build-boot.sh{variant}\n")
    if not binary:
        parser.exit(1, "Missing qemu-system-aarch64. Install QEMU (macOS: brew install qemu).\n")
    try:
        if args.action == "run":
            disk = None if args.volatile else open_store(args.disk)
            parser.exit(run_interactive(binary, graphical, disk))
        run_tests(binary, args.output)
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as error:
        parser.exit(1, f"SezgiOS {args.action} failed: {error}\n")


if __name__ == "__main__":
    main()
