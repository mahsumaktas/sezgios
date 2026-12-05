import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest import mock

from tools import gece_urun as product


class ProductAcceptance(unittest.TestCase):
    def setUp(self):
        base = product.ROOT / ".sezgios"
        base.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix="urun-test-", dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root / "work"
        (self.work / "boot").mkdir(parents=True)
        self.logs = self.root / "evidence"

    def test_reject_overlap_and_outside_disk(self):
        ok, _ = product.product_check({}, self.work, self.work / "logs")
        self.assertFalse(ok)
        with self.assertRaisesRegex(ValueError, "inside the project"):
            product.launch(self.root / product.ELF, Path("/disk.raw"))

    def test_launch_checks_image_before_creating_disk(self):
        image = self.root / product.ELF
        image.write_bytes(b"changed")
        checksum = hashlib.sha256(b"accepted").hexdigest()
        image.with_name("product.json").write_text(json.dumps({"passed": True, "sha256": checksum}))
        disk = self.root / "user.raw"
        with self.assertRaisesRegex(ValueError, "accepted report"):
            product.launch(image, disk)
        self.assertFalse(disk.exists())
        image.write_bytes(b"accepted")
        with mock.patch.object(product.shutil, "which", return_value="/qemu"), \
                mock.patch.object(product.boot, "run_interactive", return_value=0) as launch:
            self.assertEqual(product.launch(image, disk), 0)
            launch.assert_called_once_with("/qemu", graphical=True, image=image, disk=disk)
        self.assertEqual(disk.stat().st_size, product.boot.DISK_SIZE)

    @unittest.skipUnless(platform.system() == "Darwin", "macOS compiler sandbox")
    def test_forbidden_unsafe_module_cannot_publish_elf(self):
        for name in product.FEATURE_FILES:
            (self.work / name).touch()
        (self.work / product.FEATURE_FILES[0]).write_text("pub unsafe fn invalid() {}")
        ok, detail = product.product_check({}, self.work, self.logs)
        self.assertFalse(ok, detail)
        self.assertIn("unsafe", (self.logs / "product.log").read_text())
        self.assertFalse((self.logs / product.ELF).exists())
        self.assertFalse(json.loads((self.logs / "product.json").read_text())["passed"])

    @unittest.skipUnless(platform.system() == "Darwin" and shutil.which("qemu-system-aarch64"),
                         "macOS QEMU runtime")
    def test_silent_arm_image_fails_real_boot(self):
        def build_stub(work, trusted, temp, log):
            image = temp / product.ELF
            image.write_bytes(bytes.fromhex("00000014"))  # An AArch64 branch to itself.
            return image
        with mock.patch.object(product, "_build", side_effect=build_stub):
            ok, detail = product.product_check({}, self.work, self.logs)
        self.assertFalse(ok, detail)
        self.assertIn("timed out", detail)
        self.assertFalse((self.logs / product.ELF).exists())
        self.assertEqual((self.logs / "edit.serial").read_bytes(), b"")

    @unittest.skipUnless(os.environ.get("SEZGI_PRODUCT_WORK"), "provide a tree containing all feature modules")
    def test_complete_product_and_reject_broken_monitor(self):
        source = Path(os.environ["SEZGI_PRODUCT_WORK"])
        for name in product.FEATURE_FILES:
            shutil.copyfile(source / name, self.work / name)
        ok, detail = product.product_check({}, self.work, self.logs)
        self.assertTrue(ok, detail)
        report = json.loads((self.logs / "product.json").read_text())
        self.assertTrue(report["passed"])
        self.assertEqual(report["sha256"], report["rebuild_sha256"])
        self.assertEqual(len(report["frames"]), 2)
        self.assertTrue((self.logs / "screen-note.png").is_file())
        (self.work / "boot/monitor_app.rs").write_text(
            "pub fn update(_: &mut [u16; 4], _: u8, _: u8) -> u8 { 0 }")
        negative = self.root / "broken"
        ok, detail = product.product_check({}, self.work, negative)
        self.assertFalse(ok, detail)
        self.assertIn("sample 100 8", detail)
        self.assertFalse((negative / product.ELF).exists())

    def test_different_second_build_is_not_published(self):
        def unstable(work, trusted, temp, log):
            image = temp / product.ELF
            image.write_bytes(temp.name.encode())
            return image
        with mock.patch.object(product, "_build", side_effect=unstable), mock.patch.object(product, "_scenarios"):
            ok, detail = product.product_check({}, self.work, self.logs)
        self.assertFalse(ok, detail)
        self.assertIn("builds differ", detail)
        self.assertFalse((self.logs / product.ELF).exists())
