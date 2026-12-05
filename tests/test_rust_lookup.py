import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[1] / "rust-kaynaklari"
HTML = Path(".cache/1.100.0/rust-docs/share/doc/rust/html")


def run_cli(tools, *args):
    return subprocess.run([sys.executable, str(tools / "oku.py"), *args],
                          capture_output=True, text=True)


class OfflineLookupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tools = Path(temp.name)
        for name in ("oku.py", "hazirla.py", "donanim.py"):
            shutil.copyfile(TOOLS / name, self.tools / name)

    def test_clean_clone(self):
        topics = run_cli(self.tools, "--list")
        self.assertEqual(topics.returncode, 0)
        self.assertIn("allocator\tcore/alloc/trait.GlobalAlloc.html", topics.stdout)
        missing = run_cli(self.tools, "allocator")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("python3 rust-kaynaklari/hazirla.py", missing.stderr)
        self.assertFalse((self.tools / ".cache").exists())

    def test_read_and_find_in_article(self):
        page = self.tools / HTML / "core/index.html"
        page.parent.mkdir(parents=True)
        page.write_text("<nav>sidebar</nav><main><section id='main-content'>"
                        "<h1>Crate <span>core</span></h1><rustdoc-toolbar>menu</rustdoc-toolbar>"
                        "<div class='docblock'><p>" + "alpha " * 500 +
                        "</p><p>Heap <em>allocation</em> &amp; memory</p>"
                        "</div></section></main><footer>credits</footer>", encoding="utf-8")
        first = run_cli(self.tools, "core")
        self.assertEqual(first.returncode, 0)
        self.assertTrue(first.stdout.startswith("Crate core\nalpha"))
        self.assertLessEqual(len(first.stdout), 1600)
        match = run_cli(self.tools, "core/index.html", "--find", "HEAP allocation")
        self.assertEqual(match.returncode, 0)
        self.assertIn("Heap allocation & memory", match.stdout)
        self.assertNotIn("credits", match.stdout)
        self.assertNotEqual(run_cli(self.tools, "core", "--find", "sidebar").returncode, 0)

    def test_paths_stay_inside_docs(self):
        root = self.tools / HTML
        root.mkdir(parents=True)
        outside = self.tools / "outside.html"
        outside.write_text("<main>private</main>", encoding="utf-8")
        (root / "link.html").symlink_to(outside)
        for path in (str(outside), "../outside.html", "link.html", "version"):
            with self.subTest(path=path):
                self.assertIn("relative HTML path", run_cli(self.tools, path).stderr)

    def hardware_text(self, name, text):
        folder = self.tools / ".cache/donanim"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.txt").write_text(text, encoding="utf-8")
        return folder

    def test_hardware_topic_read_and_find(self):
        self.assertIn("donanim/gicv2\t", run_cli(self.tools, "--list").stdout)
        self.assertIn("donanim/qemu-virt-dts\t", run_cli(self.tools, "--list").stdout)
        self.hardware_text("virtio", "Contents\n5.1 Virtqueue Flow Control . . . . . . . . 160\n" +
                           "filler  words\n" * 400 + "A  virtqueue holds\nbuffer \ufb01elds.\n")
        first = run_cli(self.tools, "donanim/virtio")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertTrue(first.stdout.startswith("Contents\n5.1 Virtqueue"))
        self.assertLessEqual(len(first.stdout), 1600)
        match = run_cli(self.tools, "donanim/virtio", "--find", "a VIRTQUEUE holds")
        self.assertEqual(match.returncode, 0, match.stderr)
        self.assertIn("A virtqueue holds\nbuffer fields.", match.stdout)
        self.assertNotIn(". . . .", match.stdout.splitlines()[0])
        self.assertLessEqual(len(match.stdout), 1600)
        self.assertNotEqual(run_cli(self.tools, "donanim/virtio", "--find", "absent").returncode, 0)

    def test_hardware_edge_cases(self):
        self.assertIn("unknown hardware topic", run_cli(self.tools, "donanim/nope").stderr)
        for path in ("donanim/../oku", "donanim//etc/passwd", "donanim/"):
            with self.subTest(path=path):
                self.assertIn("unknown hardware topic", run_cli(self.tools, path).stderr)
        missing = run_cli(self.tools, "donanim/gicv2")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("rust-kaynaklari/donanim.py", missing.stderr)
        folder = self.hardware_text("pl011", "x")
        outside = self.tools / "outside.txt"
        outside.write_text("private", encoding="utf-8")
        (folder / "pl011.txt").unlink()
        (folder / "pl011.txt").symlink_to(outside)
        self.assertIn("regular hardware text", run_cli(self.tools, "donanim/pl011").stderr)

    def test_last_line_without_newline_is_not_a_truncated_toc_hit(self):
        # The contents line matches first. The body line has no trailing newline, and its
        # final '!' is what stops it looking like a dotted page number.
        self.hardware_text("timer", "Timer control . . . . . 8\nUse Timer control . . 3!")
        match = run_cli(self.tools, "donanim/timer", "--find", "Timer control")
        self.assertEqual(match.returncode, 0, match.stderr)
        self.assertIn("3!", match.stdout)

    def test_dts_options_match_boot_script(self):
        boot = (TOOLS.parent / "tools/boot.py").read_text(encoding="utf-8")
        sys.path.insert(0, str(TOOLS))
        try:
            import donanim
        finally:
            sys.path.remove(str(TOOLS))
        options = donanim.QEMU_OPTIONS
        for value in (options[options.index(flag) + 1] for flag in ("-machine", "-cpu", "-m", "-smp")):
            self.assertIn(f'"{value}"', boot)

    def test_missing_qemu_reports_the_device_tree_instead_of_crashing(self):
        import contextlib, io
        from unittest import mock
        sys.path.insert(0, str(TOOLS))
        try:
            import donanim
        finally:
            sys.path.remove(str(TOOLS))
        folder = self.tools / "donanim"
        folder.mkdir()
        output = io.StringIO()
        with mock.patch.object(donanim, "DOCUMENTS", ()), mock.patch.object(donanim, "DIRECTORY", folder), \
             mock.patch.object(donanim, "STATUS", folder / "durum.json"), \
             mock.patch.object(donanim.shutil, "which", return_value=None), contextlib.redirect_stdout(output):
            donanim.main()
        self.assertIn("qemu-virt-dts: not generated (qemu-system-aarch64 or dtc is not installed)", output.getvalue())
        self.assertIn("Missing: qemu-virt-dts", output.getvalue())

    @unittest.skipUnless((TOOLS / ".cache/donanim/durum.json").is_file(), "hardware set not prepared")
    def test_real_hardware_documents(self):
        for topic, term in (("gicv2", "GICD_CTLR"), ("pl011", "UARTFR"), ("qemu-virt-dts", "pl011"),
                            ("mmu", "access flag"), ("virtio", "virtqueue")):
            with self.subTest(topic=topic):
                result = run_cli(TOOLS, f"donanim/{topic}", "--find", term)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(term.casefold(), " ".join(result.stdout.casefold().split()))
                self.assertLessEqual(len(result.stdout), 1600)

    @unittest.skipUnless((TOOLS / HTML).is_dir(), "offline library not prepared")
    def test_real_rustdoc_and_mdbook(self):
        for topic, term in (("core", "dependency-free"), ("allocator", "GlobalAlloc"),
                            ("cargo-features", "default features"), ("arm64", "aarch64"),
                            ("unsafe", "unsafe"), ("asm", "assembly")):
            with self.subTest(topic=topic):
                result = run_cli(TOOLS, topic, "--find", term)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(term.casefold(), " ".join(result.stdout.casefold().split()))
                self.assertLessEqual(len(result.stdout), 1600)
