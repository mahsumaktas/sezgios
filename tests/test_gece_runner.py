import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import gece


class NightQueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "gece/kabul").mkdir(parents=True)
        self.folder = self.root / ".sezgios/gece/ana"
        self.folder.mkdir(parents=True)
        self.tasks = []
        for name, context in (("first", []), ("second", ["boot/first.rs"]), ("third", [])):
            probe = f"gece/kabul/{name}.rs"
            (self.root / probe).write_text("trusted\n")
            self.tasks.append({"id": name, "files": [f"boot/{name}.rs"], "context": context,
                               "probe": probe, "accept_tr": "ornek", "accept_en": "sample",
                               "title_tr": name, "title_en": name})
        (self.root / "gece/plan.json").write_text(json.dumps({"tasks": self.tasks}))
        for path in ("MAP.md", "MAP.en.md"):
            (self.root / path).write_text("| A | B | C |\n|---|---|---|\n")
        for cmd in [("init", "-q"), ("add", "."), ("commit", "-qm", "source")]:
            gece.git(self.root, *cmd)
        self.events = []
        self.bad = set()
        self.interrupt = None

    def model(self, role, task, work, handoff, logs):
        self.events.append((role, task["id"], handoff.get("stage")))
        if self.interrupt == (role, handoff.get("stage")):
            self.interrupt = None
            raise KeyboardInterrupt()
        if role == "mimar":
            return "Plan with a boundary case"
        if role == "gelistirici":
            dest = work / task["files"][0]
            dest.parent.mkdir(exist_ok=True)
            dest.write_text("pub fn ok() -> bool { true }\n")
            return "written"
        if handoff.get("stage") == "verified":
            self.assertIn("test result", handoff["gate"])
        return "ACCEPT\nreviewed"

    def gate(self, task, work, logs):
        self.events.append(("test", task["id"], None))
        for path in task["context"]:
            self.assertTrue((work / path).is_file())
        return task["id"] not in self.bad, "test result"

    def run_queue(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return gece.drive(self.root, self.folder, model=self.model, check=self.gate, **kwargs)

    def state(self):
        return json.loads((self.folder / gece.STATE).read_text())

    def test_pause_and_resume_with_real_git_history(self):
        self.interrupt = ("inceleyen", "verified")
        self.assertEqual(self.run_queue(), 0)
        self.assertEqual(self.state()["status"], "paused")
        self.assertEqual(self.run_queue(limit=1), 0)
        first = self.state()["tip"]
        self.assertEqual(self.state()["status"], "limit")
        self.assertEqual(self.run_queue(), 0)
        state = self.state()
        self.assertEqual(state["status"], "complete")
        self.assertEqual(self.events.count(("test", "first", None)), 1)
        self.assertEqual(self.events.count(("mimar", "first", None)), 1)
        work = self.folder / state["last_work"]
        self.assertEqual(gece.git(work, "rev-parse", "HEAD~2"), first)
        self.assertTrue((work / "gece/notlar/second.en.md").is_file())
        self.assertIn("second.rs", (work / "MAP.md").read_text())
        self.assertEqual(gece.git(work, "status", "--porcelain"), "")
        self.assertFalse((self.root / "boot").exists())
        before = self.events[:]
        self.run_queue()
        self.assertEqual(self.events, before)

    def test_failed_dependency_waits_while_independent_work_advances(self):
        self.bad.add("first")
        self.assertEqual(self.run_queue(), 2)
        state = self.state()
        self.assertEqual(state["tasks"]["third"]["stage"], "accepted")
        self.assertNotIn("second", state["tasks"])
        self.assertEqual(self.events.count(("test", "first", None)), gece.MAX_ATTEMPTS)
        self.bad.clear()
        self.assertEqual(self.run_queue(), 0)
        self.assertEqual(self.events.count(("test", "third", None)), 1)

    def test_trusted_gate_uses_git_blobs(self):
        self.run_queue(limit=1)
        state = self.state()
        tree = self.folder / state["last_work"]
        (tree / self.tasks[0]["probe"]).write_text("changed working tree")
        out = self.root / "evidence"
        out.mkdir()
        with patch.object(gece, "verify", return_value=(True, "fixture")) as verify:
            gece.frozen_check(self.tasks[0], tree, out)
        pinned = verify.call_args.kwargs["reference"]
        self.assertEqual((pinned / self.tasks[0]["probe"]).read_bytes(), b"trusted\n")
