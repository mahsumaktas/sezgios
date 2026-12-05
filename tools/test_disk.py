"""Accept one persisted u32 across independent QEMU processes on a temporary raw disk."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import zlib

from boot import BOOT, KERNEL, SCREEN, create_store, guest, qemu_command


SECTOR = 512
SIZE = 64 * 1024
MAX_VALUE = 2**32 - 1


def expected_record(generation, value):
    header = b"SZVALUE1" + struct.pack("<QI", generation, value)
    body = header.ljust(508, b"\0")
    return body + struct.pack("<I", zlib.crc32(body))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_disk(path, expected, phase, report):
    observed = path.read_bytes()
    check = {"after": phase, "expected_sha256": digest(expected),
             "observed_sha256": digest(observed), "passed": expected == observed}
    report["disk_checks"].append(check)
    if not check["passed"]:
        raise ValueError(f"{phase}: disk differs from independent expected image")


def set_sector(expected, sector, contents):
    if len(contents) != SECTOR:
        raise ValueError("invalid test sector")
    expected[sector * SECTOR:(sector + 1) * SECTOR] = contents


def verify(binary, out, report, directory, with_screen):
    disk = directory / "private.raw"
    create_store(disk)
    expected = bytearray(SIZE)
    expected[:12] = b"SEZGI-DISK-1"
    check_disk(disk, expected, "fresh disk format", report)

    # Make an accidental erase/write outside the two records observable.
    expected[3 * SECTOR:] = bytes(range(256)) * ((SIZE - 3 * SECTOR) // 256)
    disk.write_bytes(expected)

    @contextmanager
    def boot(name, attached=True, readonly=False, screen=False):
        args = qemu_command(binary, SCREEN if screen else KERNEL, graphical=screen,
                            disk=disk if attached else None, readonly=readonly)
        with guest(args, out, name, report["scenarios"]) as vm:
            vm.check("boot", BOOT)
            yield vm

    with boot("empty") as vm:
        vm.line("load", "EMPTY")
        vm.line("save 0", "SAVED 0")
        vm.line("load", "VALUE 0")
    set_sector(expected, 1, expected_record(1, 0))
    check_disk(disk, expected, "first save changes only slot 1", report)

    with boot("acknowledged-kill") as vm:
        vm.line("load", "VALUE 0")
        vm.line("save 42", "SAVED 42")
        vm.process.kill()
        code = vm.process.wait(timeout=5)
        if code != -signal.SIGKILL:
            raise ValueError(f"expected SIGKILL, got {code}")
    set_sector(expected, 2, expected_record(2, 42))
    check_disk(disk, expected, "acknowledged save then host QEMU SIGKILL", report)

    with boot("cold-after-kill") as vm:
        vm.line("load", "VALUE 42")
        for invalid in ("save -1", "save 4294967296", "save xyz", "save"):
            vm.line(invalid, "ERR value")
        vm.line("load", "VALUE 42")
    check_disk(disk, expected, "invalid values leave every byte unchanged", report)

    if with_screen:
        with boot("screen-and-tablet", screen=True) as vm:
            vm.line("load", "VALUE 42")
            vm.line("status", "A=0 B=0")
        check_disk(disk, expected, "graphical guest reads the same image", report)

    with boot("replace-older") as vm:
        vm.line(f"save {MAX_VALUE}", f"SAVED {MAX_VALUE}")
        vm.line("load", f"VALUE {MAX_VALUE}")
    set_sector(expected, 1, expected_record(3, MAX_VALUE))
    check_disk(disk, expected, "third generation replaces older slot only", report)

    with boot("read-only", readonly=True) as vm:
        vm.line("load", f"VALUE {MAX_VALUE}")
        vm.line("save 9", "ERR disk")
    check_disk(disk, expected, "read-only media unchanged", report)

    # Inject faults into this private image with the VM stopped.
    expected[SECTOR + 16] ^= 1
    disk.write_bytes(expected)
    with boot("one-corrupt") as vm:
        vm.line("load", "VALUE 42")
    check_disk(disk, expected, "loading the older valid copy does not modify media", report)

    with boot("repair") as vm:
        vm.line("save 9", "SAVED 9")
    set_sector(expected, 1, expected_record(3, 9))
    check_disk(disk, expected, "explicit save repairs the damaged slot only", report)

    expected[SECTOR + 16] ^= 1
    expected[2 * SECTOR + 20] ^= 1
    disk.write_bytes(expected)
    with boot("both-corrupt") as vm:
        vm.line("load", "ERR corrupt")
        vm.line("save 7", "ERR corrupt")
        vm.line("ping", "pong")
    check_disk(disk, expected, "unrecoverable data is preserved", report)

    future = bytearray(expected_record(3, 9))
    future[:8] = b"SZVALUE2"
    future[508:] = struct.pack("<I", zlib.crc32(future[:508]))
    set_sector(expected, 1, future)
    set_sector(expected, 2, expected_record(2, 42))
    disk.write_bytes(expected)
    with boot("future-record") as vm:
        vm.line("load", "ERR format")
        vm.line("save 7", "ERR format")
    check_disk(disk, expected, "checksummed future version survives alongside a valid slot", report)

    set_sector(expected, 1, expected_record(3, 9))
    expected[0] ^= 1
    disk.write_bytes(expected)
    with boot("unknown-header") as vm:
        vm.line("load", "ERR format")
        vm.line("save 7", "ERR format")
    check_disk(disk, expected, "foreign header and body are preserved", report)

    with boot("absent", attached=False) as vm:
        vm.line("load", "ERR disk")
        vm.line("save 7", "ERR disk")
        vm.line("ping", "pong")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new directory for evidence")
    parser.add_argument("--screen", action="store_true", help="also read the disk in the graphical guest")
    args = parser.parse_args()
    out = args.output.resolve()
    try:
        out.mkdir(exist_ok=False, parents=True)
    except OSError as error:
        parser.exit(1, f"Cannot create evidence directory: {error}\n")
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "passed": False,
              "disk_size": SIZE, "disk_checks": [], "scenarios": []}
    try:
        binary = shutil.which("qemu-system-aarch64")
        if not binary or not KERNEL.is_file() or (args.screen and not SCREEN.is_file()):
            raise FileNotFoundError("install QEMU and build the requested serial/graphical images")
        report["qemu_version"] = subprocess.check_output(
            [binary, "--version"], text=True, timeout=5).splitlines()[0]
        report["kernel_sha256"] = digest(KERNEL.read_bytes())
        if args.screen:
            report["screen_sha256"] = digest(SCREEN.read_bytes())
        with tempfile.TemporaryDirectory(prefix="sezgios-disk-test-") as scratch:
            verify(binary, out, report, Path(scratch), args.screen)
        report["passed"] = True
    except (OSError, EOFError, ValueError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        print(f"Disk checks failed: {error}", file=sys.stderr)
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        with (out / "report.json").open("x") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
    print(out)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
