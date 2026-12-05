import contextlib
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import gece_model as model
from tools import local_backend as local


class GeceModelTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=model.ROOT)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve() / "work"
        self.work.mkdir()
        self.logs = self.work.parent / "logs"
        self.task = {"files": ["boot/pure.rs"], "context": ["previous.rs"]}
        (self.work / "previous.rs").write_text("pub fn previous() {}")

    def ask(self, role, reply, handoff="test"):
        profile = model.DEFAULT_MODELS[role]
        alias = local.INKLING if profile == "inkling" else local.LOCAL_ALIASES[profile]
        result = {"model": alias, "choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps(reply), "reasoning_content": "hidden-internal-sentinel"}}]}
        with patch.object(local, "backend", return_value=contextlib.nullcontext(("http://127.0.0.1:2345/v1", alias))), \
             patch.object(model, "post", side_effect=[{"prompt": "rendered"}, {"tokens": [1, 2]}, result]):
            return model.ask(role, self.task, self.work, handoff, self.logs)

    def test_design_edit_independent_review_and_log_only_visible_answer(self):
        plan = self.ask("mimar", {"design": "Return one for unit input"})
        code = "pub fn unit() -> u8 { 1 }\n"
        change = json.loads(self.ask("gelistirici", {"files": [{"path": "boot/pure.rs", "content": code}]}, plan))
        self.assertEqual(change["boot/pure.rs"]["after"], hashlib.sha256(code.encode()).hexdigest())
        self.assertEqual((self.work / "boot/pure.rs").read_text(), code)
        verdict = self.ask("inceleyen", {"verdict": "ACCEPT", "rationale": "Observed unit = 1"}, "gate: unit = 1")
        self.assertEqual(verdict, "ACCEPT\nObserved unit = 1")
        request = json.loads(next(self.logs.glob("inceleyen-*/request.json")).read_text())
        self.assertEqual(request["model"], "qwen4-local")
        self.assertNotIn("tools", request)
        packet = json.loads(request["messages"][1]["content"])
        self.assertEqual(packet["sources"]["boot/pure.rs"], code)
        self.assertIn("previous.rs", packet["sources"])
        self.assertEqual(packet["handoff"], "gate: unit = 1")
        for path in self.logs.rglob("*"):
            if path.is_file():
                self.assertNotIn("hidden-internal-sentinel", path.read_text())

    def test_reject_before_writing_any_file(self):
        valid = {"path": "boot/pure.rs", "content": "valid"}
        for files in [[], [valid, valid], [valid, {"path": "../outside", "content": "bad"}],
                      [dict(valid, content=42)], [dict(valid, command="touch nope")]]:
            with self.subTest(files=files), self.assertRaises(ValueError):
                self.ask("gelistirici", {"files": files})
            self.assertFalse((self.work / "boot").exists())

    def test_rejects_symlink_traversal_and_duplicate_context(self):
        outside = self.work.parent / "outside"
        outside.mkdir()
        (self.work / "boot").symlink_to(outside, target_is_directory=True)
        for names in [["boot/crate.rs"], ["a/../src.rs"], ["/x.rs"], ["a.rs", "A.rs"]]:
            with self.subTest(names=names), self.assertRaises(ValueError):
                model.source_paths(self.work, names)
        with self.assertRaises(ValueError):
            self.ask("gelistirici", {"files": [{"path": "boot/pure.rs", "content": "x"}]})
        self.assertFalse(list(outside.iterdir()))

    def test_verdict_requires_strict_schema(self):
        (self.work / "boot").mkdir()
        (self.work / "boot/pure.rs").write_text("pub fn unit() {}")
        for reply in [{"verdict": "ACCEPT"}, {"verdict": "ok", "rationale": "OK"},
                      {"verdict": "ACCEPT", "rationale": ""}]:
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.ask("inceleyen", reply)
        self.assertEqual(self.ask("inceleyen", {"verdict": "REJECT", "rationale": "missing check"}),
                         "REJECT\nmissing check")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            json.loads('{"verdict":"REJECT","verdict":"ACCEPT"}', object_pairs_hook=model.unique)

    def test_source_review_is_explicitly_before_execution(self):
        (self.work / "boot").mkdir()
        (self.work / "boot/pure.rs").write_text("pub fn unit() {}")
        self.ask("inceleyen", {"verdict": "ACCEPT", "rationale": "Safe to exercise"},
                 {"stage": "source_review"})
        request = json.loads(next(self.logs.glob("inceleyen-*/request.json")).read_text())
        self.assertIn("No test has run yet", request["messages"][0]["content"])

    def test_external_endpoint_and_oversized_window_fail_closed(self):
        self.logs.mkdir()
        for base in ["https://127.0.0.1:123/v1", "http://localhost:123/v1", "http://example.com:123/v1"]:
            with patch.object(local, "backend", return_value=contextlib.nullcontext((base, local.INKLING))), \
                 patch.object(model, "post") as post, self.assertRaisesRegex(ValueError, "endpoint"):
                model.complete("mimar", self.logs, [], 10)
            post.assert_not_called()
        with patch.object(local, "backend", return_value=contextlib.nullcontext(("http://127.0.0.1:123/v1", local.INKLING))), \
             patch.object(model, "post", side_effect=[{"prompt": "long"}, {"tokens": [0] * 8000}]) as post, \
             self.assertRaisesRegex(ValueError, "8192"):
            model.complete("mimar", self.logs, [], 10)
        self.assertEqual(post.call_count, 2)

    def test_private_model_lock_is_never_created(self):
        lock = self.work / "missing-parent" / "absent.lock"
        with patch.object(local, "LOCK", lock), self.assertRaises(FileNotFoundError):
            with local.backend("inkling", private_dir=self.logs):
                self.fail()
        self.assertFalse(lock.parent.exists())

    def test_private_server_uses_only_installed_profile_and_private_environment(self):
        lock = self.work / "existing.lock"
        lock.touch(mode=0o400)
        self.logs.mkdir()
        weights = self.work / "weights.gguf"
        weights.write_bytes(b"x")
        with patch.object(local, "LOCK", lock), patch.object(local, "SERVER", Path("/usr/bin/true")), \
             patch.object(local, "INKLING_MODEL", weights), patch.object(local, "ready", return_value=True), \
             patch.object(local, "wait_for_inkling"), patch.object(local.subprocess, "Popen") as spawn:
            spawn.return_value.poll.return_value = None
            with local.backend("inkling", private_dir=self.logs) as (_, alias):
                self.assertEqual(alias, local.INKLING)
            command = spawn.call_args.args[0]
            self.assertEqual(command[command.index("--model") + 1], str(weights))
            options = spawn.call_args.kwargs
            self.assertEqual(options["cwd"], str(self.logs))
            self.assertEqual(options["env"]["TMPDIR"], str(self.logs))
            self.assertEqual(options["env"]["HOME"], str(self.logs))
            spawn.return_value.terminate.assert_called_once()
