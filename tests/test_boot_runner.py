import os
import pty
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path

from tools import boot


ROOT = Path(__file__).resolve().parents[1]


class SerialRunnerTest(unittest.TestCase):
    def test_guest_record_format_and_failure_cases(self):
        with tempfile.TemporaryDirectory() as parent:
            suite = Path(parent) / "storage-cases"
            subprocess.run(["rustc", "--edition", "2021", "--test", "tests/storage_cases.rs",
                            "-o", str(suite)], cwd=ROOT, check=True)
            subprocess.run([str(suite)], check=True, capture_output=True)

    def test_existing_disk_is_preserved(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "state, copy.raw"
            self.assertEqual(boot.open_store(path), path)
            self.assertEqual(path.read_bytes(), b"SEZGI-DISK-1".ljust(65536, b"\0"))
            with path.open("r+b") as output:
                output.seek(512)
                output.write(b"existing user record")
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                boot.create_store(path)
            self.assertEqual(boot.open_store(path).read_bytes(), before)

    def test_foreign_size_and_symlink_are_preserved(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "wrong-size.raw"
            path.write_bytes(b"existing bytes")
            with self.assertRaises(ValueError):
                boot.open_store(path)
            self.assertEqual(path.read_bytes(), b"existing bytes")
            path = Path(parent) / "sezgi.raw"
            boot.create_store(path)
            alias = Path(parent) / "alias.raw"
            alias.symlink_to(path)
            with self.assertRaises(ValueError):
                boot.open_store(alias)

    def test_display_normalizes_only_crlf(self):
        self.assertEqual(boot.readable(b""), "")
        self.assertEqual(boot.readable(b"one\r\ntwo\r\x08\x00"), "one\ntwo\r\x08\x00")

    @unittest.skipUnless(boot.KERNEL.is_file() and shutil.which("qemu-system-aarch64"),
                         "build the bare-metal kernel and install QEMU to test the interactive TTY")
    def test_interactive_keyboard_output_exit_and_restore(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        original = termios.tcgetattr(slave)

        def through_prompt():
            data = b""
            deadline = time.monotonic() + 8
            while boot.PROMPT not in data:
                left = deadline - time.monotonic()
                self.assertGreater(left, 0, repr(data))
                self.assertTrue(select.select([master], [], [], left)[0], repr(data))
                chunk = os.read(master, 4096)
                self.assertTrue(chunk, repr(data))
                data += chunk
            return data

        process = subprocess.Popen([sys.executable, str(ROOT / "tools/boot.py"), "run", "--volatile"],
                                   stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
        try:
            self.assertIn(boot.BOOT, through_prompt())
            os.write(master, b"ping\r")
            self.assertEqual(through_prompt(), b"ping\r\npong\r\n" + boot.PROMPT)
            os.write(master, b"\x01x")
            self.assertEqual(process.wait(timeout=5), 0)
            restored = termios.tcgetattr(slave)
            # Darwin marks pending input for reprocessing when canonical mode resumes.
            pending = getattr(termios, "PENDIN", 0)
            restored[3] &= ~pending
            original[3] &= ~pending
            self.assertEqual(restored, original)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
