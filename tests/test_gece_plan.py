import datetime as dt
import json
import re
import unittest
from pathlib import Path
from tools.gece_plan import load_plan
from tools.gece_urun import FEATURE_FILES


ROOT = Path(__file__).resolve().parents[1]
PLAN, _, OWNERS, _ = load_plan(ROOT, alpha=True)


class PlanTests(unittest.TestCase):
    def test_release_links_to_queue_modules_and_protects_historical_pilot(self):
        self.assertTrue(set(FEATURE_FILES) <= set(OWNERS))
        self.assertTrue(any(t.get("guest_variant") == "svc" for t in PLAN["tasks"]))
        old, digest, _, _ = load_plan(ROOT)
        pilot = json.loads((ROOT / "kanit/gece-001/sonuc.json").read_text())
        self.assertEqual(digest, pilot["plan_sha256_with_probes"])
        self.assertEqual([t["id"] for t in old["tasks"][:2]], [t["task"] for t in pilot["accepted"]])

    def test_windows_are_contiguous_and_all_have_work(self):
        day = dt.date(2026, 12, 5)
        self.assertEqual(PLAN["start"], day.isoformat())
        for week in PLAN["weeks"]:
            self.assertEqual(week["start"], day.isoformat())
            last = dt.date.fromisoformat(week["end"])
            self.assertIn((last - day).days, range(7))
            day = last + dt.timedelta(days=1)
        self.assertEqual(day, dt.date(2027, 2, 5))
        self.assertEqual(PLAN["end"], PLAN["weeks"][-1]["end"])
        weeks = [t["week"] for t in PLAN["tasks"]]
        self.assertEqual(weeks, sorted(weeks))
        self.assertEqual(set(weeks), set(range(1, len(PLAN["weeks"]) + 1)))

    def test_probes_compile_only_declared_modules_from_earlier_stages(self):
        sources = set()
        probes = set()
        ids = set()
        for t in PLAN["tasks"]:
            with self.subTest(t["id"]):
                self.assertNotIn(t["id"], ids)
                ids.add(t["id"])
                for key in ("title_tr", "title_en", "accept_tr", "accept_en", "prompt"):
                    self.assertTrue(t[key].strip())
                self.assertTrue(t["files"])
                self.assertTrue(set(t["context"]) <= sources)
                self.assertTrue(sources.isdisjoint(t["files"]))
                sources.update(t["files"])
                probe = (ROOT / t["probe"]).resolve()
                self.assertEqual(probe.parent, ROOT / "gece/kabul")
                self.assertNotIn(probe, probes)
                probes.add(probe)
                rust = probe.read_text()
                includes = re.findall(r'#\[path = "([^"]+)"\]', rust)
                actual = {(probe.parent / name).resolve() for name in includes}
                self.assertEqual(actual, {ROOT / f for f in t["context"] + t["files"]})
                self.assertIn("#![cfg_attr(not(test), no_std)]", rust)
                self.assertIn("#![forbid(unsafe_code)]", rust)
                self.assertIn("#[test]", rust)
                self.assertRegex(rust, r"#\[test\]\s+fn acceptance\(")
                if t.get("guest"):
                    self.assertIn("pub fn guest_ok() -> bool", rust)
                    self.assertIn("assert!(guest_ok());", rust)
        self.assertEqual(probes, set((ROOT / "gece/kabul").glob("*.rs")))
