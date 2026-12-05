"""Check the guest framebuffer and absolute pointer using QEMU's monitor protocol."""
import argparse
import hashlib
import json
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .boot import BOOT, ROOT, guest, qemu_command
else:
    from boot import BOOT, ROOT, guest, qemu_command


IMAGE = ROOT / "target/sezgi-boot/screen.elf"
WIDTH, HEIGHT = 640, 480
DIGITS = {0: [14, 17, 19, 21, 25, 17, 14],
          1: [4, 12, 4, 4, 4, 4, 14],
          2: [14, 17, 1, 2, 4, 8, 31]}
COLORS = {(20, 20): "152838", (20, 440): "f2f3ed",
          (60, 320): "126d63", (346, 320): "334f78"}
DEADLINE = 5


def pixel_to_abs(pixel, extent):
    if extent < 2 or not 0 <= pixel < extent:
        raise ValueError("pixel outside display")
    return (pixel * 32767 + (extent - 1) // 2) // (extent - 1)


@contextmanager
def monitor(path):
    end = time.monotonic() + DEADLINE
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        while True:
            try:
                sock.connect(str(path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if time.monotonic() >= end:
                    raise TimeoutError("QMP socket unavailable")
                time.sleep(0.02)
        with monitor_socket(sock) as execute:
            yield execute


@contextmanager
def monitor_socket(sock):
    sock.settimeout(DEADLINE)
    with sock.makefile("rwb", buffering=0) as wire:
        if "QMP" not in json.loads(wire.readline(65536)):
            raise ValueError("missing QMP greeting")

        def execute(name, **arguments):
            message = json.dumps({"execute": name, "arguments": arguments}).encode()
            sock.sendall(message + b"\n")
            end = time.monotonic() + DEADLINE
            while time.monotonic() < end:
                sock.settimeout(max(0.001, end - time.monotonic()))
                result = json.loads(wire.readline(65536))
                if "return" in result:
                    return result["return"]
                if "error" in result:
                    raise ValueError(f"QMP {name}: {result['error']}")
            raise TimeoutError(f"QMP {name} timed out")

        execute("qmp_capabilities")
        yield execute


def read_frame(path):
    data = path.read_bytes()
    header = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\r?\n", data)
    if not header or tuple(map(int, header.groups())) != (WIDTH, HEIGHT):
        raise ValueError(f"unexpected QEMU PPM header: {data[:30]!r}")
    rgb = data[header.end():]
    if len(rgb) != WIDTH * HEIGHT * 3:
        raise ValueError("invalid QEMU pixel buffer length")
    return rgb


def save_png(path, rgb):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload)))

    stride = 3 * WIDTH
    lines = b"".join(b"\0" + rgb[i:i + stride] for i in range(0, len(rgb), stride))
    info = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", info)
                     + chunk(b"IDAT", zlib.compress(lines)) + chunk(b"IEND", b""))


def pixel(rgb, x, y):
    start = (y * WIDTH + x) * 3
    return rgb[start:start + 3].hex()


def read_digit(rgb, origin_x):
    # Sample the centre of each scaled 5x7 cell independently of guest code.
    rows = []
    for y in range(7):
        cells = [pixel(rgb, origin_x + x * 6 + 3, 199 + y * 6 + 3) for x in range(5)]
        if any(color not in ("152838", "ffffff") for color in cells):
            rows.append(-1)
        else:
            rows.append(sum(1 << (4 - x) for x, color in enumerate(cells) if color == "152838"))
    return rows


def capture(qmp, path, output, a, b, frames):
    ppm = path / "frame.ppm"
    deadline = time.monotonic() + DEADLINE
    while True:
        qmp("screendump", filename=str(ppm), format="ppm")
        rgb = read_frame(ppm)
        palette = {(x, y): pixel(rgb, x, y) for x, y in COLORS}
        rows = [read_digit(rgb, x) for x in (72, 358)]
        ok = palette == COLORS and rows == [DIGITS[a], DIGITS[b]]
        if ok or time.monotonic() >= deadline:
            save_png(output, rgb)
            frames.append({"file": output.name, "width": WIDTH, "height": HEIGHT,
                           "rgb_sha256": hashlib.sha256(rgb).hexdigest(),
                           "sample_rgb": {f"{x},{y}": color for (x, y), color in palette.items()},
                           "expected_counts": [a, b], "sampled_glyph_rows": rows, "passed": ok})
            if not ok:
                raise ValueError(f"unexpected framebuffer at {output.name}")
            return
        time.sleep(0.04)


def pointer(qmp, log, x, y, pressed):
    events = [{"type": "abs", "data": {"axis": "x", "value": pixel_to_abs(x, WIDTH)}},
              {"type": "abs", "data": {"axis": "y", "value": pixel_to_abs(y, HEIGHT)}},
              {"type": "btn", "data": {"button": "left", "down": pressed}}]
    log.append({"x": x, "y": y, "pressed": pressed, "qmp_events": events})
    qmp("input-send-event", events=events)


def verify(binary, out, report):
    # Keep the Unix socket below sockaddr_un's path limit even for long checkout paths.
    with tempfile.TemporaryDirectory(prefix="sezgi-qmp-", dir="/tmp") as temp:
        work = Path(temp)
        sock = work / "monitor"
        args = qemu_command(binary, IMAGE, graphical=True)
        args += ["-qmp", f"unix:{sock},server=on,wait=off"]
        frames = report["frames"]
        inputs = report["pointer"]
        with guest(args, out, "screen", report["scenarios"]) as vm, monitor(sock) as qmp:
            vm.check("screen boot", BOOT)
            vm.line("status", "A=0 B=0")
            capture(qmp, work, out / "01-boot.png", 0, 0, frames)
            vm.line("a", "A=1 B=0")
            capture(qmp, work, out / "02-serial-a.png", 1, 0, frames)
            # No serial 'b' is ever sent. A real tablet press must reach the guest.
            pointer(qmp, inputs, 463, 348, True)
            capture(qmp, work, out / "03-pointer-b.png", 1, 1, frames)
            vm.line("status", "A=1 B=1")
            pointer(qmp, inputs, 463, 348, False)
            pointer(qmp, inputs, 320, 410, True)
            pointer(qmp, inputs, 320, 410, False)
            # A second valid press proves the guest drained all intervening reports.
            pointer(qmp, inputs, 177, 348, True)
            capture(qmp, work, out / "04-pointer-a.png", 2, 1, frames)
            pointer(qmp, inputs, 177, 348, False)
            vm.line("status", "A=2 B=1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new evidence directory")
    out = parser.parse_args().output.resolve()
    try:
        out.mkdir(exist_ok=False, parents=True)
    except OSError as error:
        parser.exit(1, f"Cannot create evidence directory: {error}\n")
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "passed": False,
              "frames": [], "pointer": [], "scenarios": []}
    try:
        binary = shutil.which("qemu-system-aarch64")
        if not binary or not IMAGE.is_file():
            raise FileNotFoundError("need qemu-system-aarch64 and target/sezgi-boot/screen.elf")
        report["qemu_version"] = subprocess.check_output([binary, "--version"], text=True,
                                                         timeout=5).splitlines()[0]
        report["kernel_sha256"] = hashlib.sha256(IMAGE.read_bytes()).hexdigest()
        verify(binary, out, report)
        report["passed"] = True
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        print(f"Screen test failed: {error}", file=sys.stderr)
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
