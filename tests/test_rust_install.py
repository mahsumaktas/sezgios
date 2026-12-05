import hashlib
import importlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


installer = importlib.import_module("rust-kaynaklari.hazirla")


class OfflineInstallTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.cache = root / "cache"
        self.archive = root / "sample-1.0.crate"
        self.payload = b"#![no_std]\n"
        with tarfile.open(self.archive, "w:gz") as tar:
            member = tarfile.TarInfo("sample-1.0/src/lib.rs")
            member.size = len(self.payload)
            tar.addfile(member, io.BytesIO(self.payload))
        tree_record = b"src/lib.rs\0" + hashlib.sha256(self.payload).digest()
        self.package = installer.Package(
            "sample-1.0", self.archive.as_uri(),
            hashlib.sha256(self.archive.read_bytes()).hexdigest(),
            hashlib.sha256(tree_record).hexdigest(), self.cache / "sample-1.0",
        )
        cache_patch = patch.object(installer, "CACHE", self.cache)
        cache_patch.start()
        self.addCleanup(cache_patch.stop)

    def test_cold_install_and_offline_verification(self):
        counts = (1, len(self.payload))
        self.assertEqual(installer.prepare(self.package), counts)
        installed = self.package.destination / "src/lib.rs"
        self.assertEqual(installed.read_bytes(), self.payload)
        self.archive.unlink()
        (self.cache / self.archive.name).unlink()
        self.assertEqual(installer.prepare(self.package), counts)
        installed.write_bytes(b"x" * len(self.payload))
        with self.assertRaisesRegex(ValueError, "differs from official files"):
            installer.prepare(self.package)
        installed.unlink()
        with self.assertRaisesRegex(ValueError, "differs from official files"):
            installer.prepare(self.package)

    def test_corrupt_cached_archive_is_replaced(self):
        self.cache.mkdir()
        cached = self.cache / self.archive.name
        cached.write_bytes(b"broken archive")
        installer.prepare(self.package)
        self.assertEqual(cached.read_bytes(), self.archive.read_bytes())

    def test_download_checksum_failure_leaves_cache_empty(self):
        self.archive.write_bytes(b"damaged download")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            installer.prepare(self.package)
        self.assertEqual(list(self.cache.iterdir()), [])
