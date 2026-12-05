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
        for name in ("oku.py", "hazirla.py"):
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
