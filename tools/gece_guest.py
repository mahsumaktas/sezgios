"""Boot the checked ARM64 memory experiment on a diskless, headless QEMU board."""
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import time

if __package__:
    from .boot import qemu_command
else:
    from boot import qemu_command


def guest_check(folder, timeout=20, expected=b"SEZGI GUEST PASS\r\n"):
    folder = Path(folder).resolve(strict=True)
    image = folder / "guest.elf"
    binary = shutil.which("qemu-system-aarch64")
    if not binary or not image.is_file() or image.is_symlink():
        return False, "Missing QEMU or verified guest ELF."
    # QEMU and its system libraries may read their installations. No disk, network,
    # shared folder or host device is attached to this guest.
    profile = ('(version 1)(allow default)(deny network*)(deny file-write*)'
               '(deny file-read-data (subpath ' + json.dumps(str(Path.home())) + '))'
               '(allow file-read-data (literal ' + json.dumps(str(image)) + '))')
    cmd = ["/usr/bin/sandbox-exec", "-p", profile, *qemu_command(binary, image)]
    env = {"HOME": str(folder), "TMPDIR": str(folder), "PATH": os.defpath, "LC_ALL": "C"}
    output = bytearray()
    with (folder / "qemu.stderr").open("wb") as err:
        proc = subprocess.Popen(cmd, cwd=folder, env=env, stdout=subprocess.PIPE,
                                stderr=err, stdin=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + timeout
            while b"\n" not in output and len(output) < 4096:
                delay = deadline - time.monotonic()
                if delay <= 0 or not select.select([proc.stdout], [], [], delay)[0]:
                    break
                chunk = os.read(proc.stdout.fileno(), 4096)
                if not chunk:
                    break
                output.extend(chunk)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            proc.stdout.close()
    (folder / "guest.serial").write_bytes(output)
    ok = bytes(output) == expected
    record = {"board": "virt-10.0", "engine": "tcg", "qemu": cmd[3:],
              "elf_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
              "expected": expected.decode("ascii"), "observed": output.decode("ascii", errors="replace"),
              "passed": ok}
    (folder / "vm.json").write_text(json.dumps(record, indent=2) + "\n")
    return ok, f"QEMU ARM64 serial: {bytes(output)!r}"
