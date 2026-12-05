import errno
import os
from pathlib import Path
import shutil
import socket
import tempfile
import unittest
from unittest import mock

from tools import gece_kabul as gate
from tools.gece_guest import guest_check


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.project = gate.ROOT
        scratch = self.project / ".sezgios"
        scratch.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.work = self.root / "work"
        self.logs = self.root / "logs"
        (self.root / "gece/kabul").mkdir(parents=True)
        (self.work / "boot").mkdir(parents=True)
        self.source = self.work / "boot/sample.rs"
        self.source.write_text("pub fn value() -> u8 { 4 }")
        self.probe = self.root / "gece/kabul/check.rs"
        self.probe.write_text('#![cfg_attr(not(test), no_std)]\n#[path="../../boot/sample.rs"] mod sample;\n'
                              '#[cfg(test)] mod tests { #[test] fn acceptance() { '
                              'assert_eq!(super::sample::value(), 4); super::confinement(); } }\n')
        self.task = {"probe": "gece/kabul/check.rs", "files": ["boot/sample.rs"]}
        patch = mock.patch.object(gate, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def verify(self):
        return gate.verify(self.task, self.work, self.logs, 30)

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_positive_and_confinement(self):
        marker = self.root / "private"
        marker.write_text("test sentinel")
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            self.probe.write_text(self.probe.read_text() + f"""
#[cfg(test)] fn confinement() {{
    use std::fs;
    let p = "{marker}";
    assert_eq!(fs::read(p).unwrap_err().raw_os_error(), Some({errno.EPERM}));
    assert_eq!(fs::write(p, "changed").unwrap_err().raw_os_error(), Some({errno.EPERM}));
    assert_eq!(std::net::TcpStream::connect("127.0.0.1:{listener.getsockname()[1]}").unwrap_err().raw_os_error(), Some({errno.EPERM}));
    assert!(std::process::Command::new("/usr/bin/true").status().is_err());
}}
""")
            ok, detail = self.verify()
            self.assertTrue(ok, detail)
        self.assertEqual(marker.read_text(), "test sentinel")
        self.source.write_text(f'pub fn value() -> u8 {{ include_bytes!("{marker}")[0] }}')
        ok, detail = self.verify()
        self.assertFalse(ok)
        self.assertIn("Operation not permitted", next(p.read_text() for p in
                      sorted(self.logs.glob("*.log"), key=lambda p: -p.stat().st_mtime_ns)))

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_guest_link(self):
        for source in ["gece/guest/main.rs", "boot/start.S", "boot/link.ld", "boot/uart.rs"]:
            dest = self.root / source
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((self.project / source).read_bytes())
        self.probe.write_text(self.probe.read_text() + "\n#[cfg(test)] fn confinement() {}\n"
                              "pub fn guest_ok() -> bool { sample::value() == 4 }\n")
        self.task["guest"] = True
        ok, detail = self.verify()
        self.assertTrue(ok, detail)
        elf = (self.logs / "guest.elf").read_bytes()
        self.assertEqual(elf[:4], b"\x7fELF")
        self.assertEqual(int.from_bytes(elf[18:20], "little"), 183)
        self.assertEqual((self.logs / "libgece_probe.rlib").read_bytes()[:8], b"!<arch>\n")
        if shutil.which("qemu-system-aarch64"):
            self.assertTrue(guest_check(self.logs)[0])
            self.probe.write_text(self.probe.read_text().replace("sample::value() == 4", "false"))
            self.logs = self.root / "negative-guest"
            ok, detail = self.verify()
            self.assertTrue(ok, detail)
            ok, detail = guest_check(self.logs)
            self.assertFalse(ok, detail)
            self.assertEqual((self.logs / "guest.serial").read_bytes(), b"SEZGI GUEST FAIL\r\n")

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_candidate_unit_failure_blocks_independently_correct_output(self):
        self.probe.write_text(self.probe.read_text() + "\n#[cfg(test)] fn confinement() {}\n")
        self.source.write_text("pub fn value() -> u8 { 4 }\n#[test] fn unit() { assert_eq!(value(), 3) }")
        ok, detail = self.verify()
        self.assertFalse(ok, detail)
        log = next(self.logs.glob("*.log")).read_text()
        self.assertIn("test tests::acceptance ... ok", log)
        self.assertIn("test sample::unit ... FAILED", log)
        self.assertIn("The frozen probe passed. The candidate's own unit tests failed", detail)
        self.assertIn("left: 4", detail)

    def test_missing_sandbox(self):
        with mock.patch.object(gate, "SANDBOX", str(self.root / "missing")):
            ok, detail = self.verify()
        self.assertFalse(ok)
        self.assertIn("sandbox-exec is required", detail)

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_candidate_cannot_replace_probe(self):
        override = self.work / self.task["probe"]
        override.parent.mkdir(parents=True)
        override.write_text("compile_error!(\"candidate controlled probe\");")
        self.source.write_text("pub fn value() -> u8 { 3 }")
        self.probe.write_text(self.probe.read_text() + "\n#[cfg(test)] fn confinement() {}\n")
        ok, detail = self.verify()
        self.assertFalse(ok)
        log = next(self.logs.glob("*.log")).read_text()
        self.assertIn("test tests::acceptance ... FAILED", log)
        self.assertNotIn("candidate controlled probe", log)

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_deadline(self):
        self.source.write_text("pub fn value() -> u8 { loop { core::hint::spin_loop(); } }")
        self.probe.write_text(self.probe.read_text() + "\n#[cfg(test)] fn confinement() {}\n")
        ok, detail = gate.verify(self.task, self.work, self.logs, 2)
        self.assertFalse(ok)
        self.assertIn("timed out", detail)
        self.assertFalse(list((self.root / ".sezgios").glob("accept-*")))

    @unittest.skipUnless(os.uname().sysname == "Darwin", "the gate refuses every source without macOS sandbox-exec")
    def test_link_rejected(self):
        self.source.unlink()
        self.source.symlink_to(self.probe)
        ok, detail = self.verify()
        self.assertFalse(ok)
        self.assertIn("noncanonical path", detail)

    @unittest.skipUnless(os.uname().sysname == "Darwin", "requires real macOS Seatbelt")
    def test_rejected_unsafe_attribute_reports_the_first_compiler_error(self):
        self.source.write_text("#[no_mangle]\npub fn value() -> u8 { 4 }\n")
        self.probe.write_text(self.probe.read_text() + "\n#[cfg(test)] fn confinement() {}\n")
        ok, detail = self.verify()
        self.assertFalse(ok)
        self.assertIn("error", detail)
        self.assertIn("#[no_mangle]", detail)

    def test_digest_keeps_failed_assertion_values_and_falls_back_to_tail(self):
        output = ("running 2 tests\ntest sample::unit ... FAILED\n" + "noise\n" * 200 +
                  "thread 'sample::unit' panicked at boot/sample.rs:3:20:\n"
                  "assertion `left == right` failed\n  left: 4\n right: 3\n" + "trailer\n" * 200)
        digest = gate._digest(output)
        self.assertIn("test sample::unit ... FAILED", digest)
        self.assertIn("left: 4", digest)
        self.assertIn("right: 3", digest)
        self.assertNotIn("noise", digest)
        self.assertEqual(gate._digest("x" * 1000), "x" * 450)
