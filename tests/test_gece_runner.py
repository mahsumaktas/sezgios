import contextlib
import io
import hashlib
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

    def test_later_round_retries_a_stalled_task_without_restart(self):
        calls = {"n": 0}
        gate = self.gate

        def flaky(task, work, logs):
            if task["id"] == "first":
                calls["n"] += 1
                if calls["n"] <= gece.MAX_ATTEMPTS:
                    self.events.append(("test", task["id"], None))
                    return False, "first round fails"
            return gate(task, work, logs)

        with contextlib.redirect_stdout(io.StringIO()):
            code = gece.drive(self.root, self.folder, model=self.model, check=flaky, rounds=2)
        self.assertEqual(code, 0)
        self.assertEqual(self.state()["status"], "complete")
        self.assertEqual(self.state()["tasks"]["second"]["stage"], "accepted")
        events = (self.folder / "olaylar.jsonl").read_text()
        self.assertIn('"event": "yeni-tur", "detail": "2/2 first"', events)

    def test_unusable_architect_answer_falls_back_to_qwen4_design(self):
        profiles = []

        def model(role, task, work, handoff, logs, profile=None):
            if role == "mimar":
                profiles.append(profile)
                if profile is None:
                    raise ValueError("Incomplete local model answer")
            return self.model(role, task, work, handoff, logs)

        with contextlib.redirect_stdout(io.StringIO()):
            code = gece.drive(self.root, self.folder, model=model, check=self.gate)
        self.assertEqual(code, 0)
        self.assertEqual(profiles, [None, "qwen4"] * 3)
        events = (self.folder / "olaylar.jsonl").read_text()
        self.assertEqual(events.count('"event": "mimar-yedek"'), 3)

    def test_rounds_are_bounded(self):
        self.bad.add("first")
        with contextlib.redirect_stdout(io.StringIO()):
            code = gece.drive(self.root, self.folder, model=self.model, check=self.gate, rounds=2)
        self.assertEqual(code, 2)
        self.assertEqual(self.events.count(("test", "first", None)), 2 * gece.MAX_ATTEMPTS)

    def test_paused_worktree_finishes_before_older_blocked_task_retries(self):
        self.bad.add("first")
        self.interrupt = ("inceleyen", "verified")
        self.assertEqual(self.run_queue(), 0)
        state = self.state()
        self.assertEqual(state["status"], "paused")
        self.assertEqual(state["tasks"]["first"]["stage"], "blocked")
        self.assertEqual(state["tasks"]["third"]["stage"], "review")
        self.bad.clear()
        self.events.clear()
        self.assertEqual(self.run_queue(), 0)
        state = self.state()
        self.assertEqual(self.events[0], ("inceleyen", "third", "verified"))
        self.assertEqual(state["status"], "complete")
        self.assertEqual(state["tasks"]["third"]["commit"],
                         gece.git(self.folder / "depo.git", "rev-parse", state["tip"] + "~2"))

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

    def test_alpha_retries_release_without_repeating_accepted_modules(self):
        (self.root / "gece/tracks").mkdir()
        (self.root / "gece/tracks/extra.json").write_text("[]")
        common = {"start":"2026-12-05", "end":"2027-02-04"}
        for i, task in enumerate(self.tasks):
            task["week"] = i + 1
        (self.root / "gece/plan.json").write_text(json.dumps(dict(common, tasks=self.tasks)))
        (self.root / "gece/alfa.json").write_text(json.dumps(dict(
            common, tracks=["gece/tracks/extra.json"], release="qemu-product")))
        gece.git(self.root, "add", "gece")
        gece.git(self.root, "commit", "-qm", "alpha plan")
        attempts = []
        digest = hashlib.sha256(b"kernel").hexdigest()
        def product(task, work, log, reference):
            self.assertEqual((reference / self.tasks[0]["probe"]).read_text(), "trusted\n")
            self.assertEqual((work / "boot/second.rs").read_text(), "pub fn ok() -> bool { true }\n")
            attempts.append(log)
            if len(attempts) == 1:
                return False, "reopen failed"
            (log / "product.elf").write_bytes(b"kernel")
            (log / "product.json").write_text(json.dumps({"passed":True, "sha256":digest}))
            return True, "passed"
        with patch.object(gece.gece_urun, "FEATURE_FILES", ["boot/second.rs"]), \
              patch.object(gece.gece_urun, "TRUSTED_FILES", [self.tasks[0]["probe"]]), \
              patch.object(gece.gece_urun, "product_check", side_effect=product):
            self.assertEqual(self.run_queue(alpha=True), 2)
            events = self.events[:]
            self.assertIsNone(gece.release_image(self.folder, self.state()))
            self.assertEqual(self.run_queue(alpha=True), 0)
            self.assertEqual(self.state()["status"], "complete")
            self.assertEqual(self.run_queue(alpha=True), 0)
            self.assertEqual(len(attempts), 2)
            image = gece.release_image(self.folder, self.state())
            self.assertEqual(image.read_bytes(), b"kernel")
            (image.parent / "product.json").write_text("{}")
            self.assertIsNone(gece.release_image(self.folder, self.state()))
            self.assertEqual(self.run_queue(alpha=True), 0)
            self.assertEqual(len(attempts), 3)
            self.assertEqual(self.events, events)

    def test_carried_draft_keeps_crlf_bytes(self):
        state = gece.new_state(self.root, self.folder, "fingerprint")
        task = self.tasks[0]
        previous = self.folder / "denemeler/first/tur-old/calisma/boot"
        previous.mkdir(parents=True)
        payload = b"pub fn raw() {\r\n    let x = 1;\r\n}\r\n"
        (previous / "first.rs").write_bytes(payload)
        item = {"stage": "retry", "attempt": "denemeler/first/tur-old"}
        gece.begin(self.folder, state, task, item)
        copied = gece.current_work(self.folder, item) / task["files"][0]
        self.assertEqual(copied.read_bytes(), payload)
