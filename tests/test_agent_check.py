import fcntl
import json
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


class AgentCheckTest(unittest.TestCase):
    def test_interrupted_runner_records_signal_and_stops_grandchild(self):
        for signum in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signal=signum), tempfile.TemporaryDirectory() as scratch:
                root = Path(scratch)
                (root / "tools").mkdir()
                (root / "tests").mkdir()
                script = root / "tools/agent_check.py"
                shutil.copyfile(Path(__file__).resolve().parents[1] / "tools/agent_check.py", script)
                (root / "tests/test_docs.py").write_text(
                    "import subprocess, sys\nsubprocess.run([sys.executable, 'worker.py'])\n")
                (root / "worker.py").write_text(
                    "import fcntl, signal, time\nfrom pathlib import Path\n"
                    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                    "with open('lock', 'w') as lock:\n"
                    "    fcntl.flock(lock, fcntl.LOCK_EX)\n"
                    "    Path('ready').touch()\n    time.sleep(10)\n")
                with subprocess.Popen([sys.executable, str(script), "docs"], stdout=subprocess.PIPE,
                                      text=True) as runner:
                    path = Path(runner.stdout.readline().strip())
                    initial = json.loads(path.read_text())
                    self.assertEqual(initial["status"], "running")
                    self.assertFalse(initial["passed"])
                    deadline = time.monotonic() + 5
                    while not (root / "ready").exists() and time.monotonic() < deadline:
                        time.sleep(0.02)
                    self.assertTrue((root / "ready").exists())
                    runner.send_signal(signum)
                    self.assertEqual(runner.wait(timeout=4), 128 + signum)
                report = json.loads(path.read_text())
                self.assertFalse(report["passed"])
                self.assertEqual(report["status"], "interrupted")
                self.assertEqual(report["signal"], signum.name)
                self.assertEqual(report["commands"][0]["returncode"], -signal.SIGTERM)
                with (root / "lock").open() as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_failed_build_stops_before_guest_and_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            for directory in ("tools", "boot", "crates", ".sezgios"):
                (root / directory).mkdir()
            script = root / "tools/agent_check.py"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "tools/agent_check.py", script)
            (root / "tools/boot.py").touch()
            (root / "tools/test_tasks.py").write_text("raise AssertionError('guest started')\n")
            (root / "tools/build-boot.sh").write_text("echo started\necho broken >&2\nexit 23\n")
            disk = root / ".sezgios/disk.raw"
            disk.write_bytes(b"existing disk")
            result = subprocess.run([sys.executable, str(script), "timer"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 23, result.stderr)
            report_path = Path(result.stdout.strip())
            report = json.loads(report_path.read_text())
            self.assertFalse(report["passed"])
            step, = report["commands"]
            self.assertEqual(step["argv"], ["sh", "tools/build-boot.sh", "serial"])
            self.assertEqual(step["returncode"], 23)
            self.assertEqual((report_path.parent / step["stdout"]).read_text(), "started\n")
            self.assertEqual((report_path.parent / step["stderr"]).read_text(), "broken\n")
            self.assertEqual(disk.read_bytes(), b"existing disk")
