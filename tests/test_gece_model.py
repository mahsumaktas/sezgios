import contextlib
import hashlib
import json
from pathlib import Path
import subprocess
import sys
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

    def test_long_accepted_dependency_retains_api_and_digest(self):
        prior = self.work / "previous.rs"
        prior.write_text("pub fn previous() {}\n" + "// preceding module's tests\n" * 600)
        (self.work / "gece").mkdir()
        contract = "Implement pub fn previous()."
        (self.work / "gece/plan.json").write_text(json.dumps({"tasks": [
            {"files": ["previous.rs"], "prompt": contract}]}))
        self.ask("mimar", {"design": "Call previous once."})
        request = json.loads(next(self.logs.glob("mimar-*/request.json")).read_text())
        packet = json.loads(request["messages"][1]["content"])
        self.assertEqual(packet["sources"]["previous.rs"], {
            "accepted_api": contract, "sha256": hashlib.sha256(prior.read_bytes()).hexdigest()})

    def test_reject_before_writing_any_file(self):
        valid = {"path": "boot/pure.rs", "content": "valid"}
        for files in [[], [valid, valid], [valid, {"path": "../outside", "content": "bad"}],
                      [dict(valid, content=42)], [dict(valid, command="touch nope")]]:
            with self.subTest(files=files), self.assertRaises(ValueError):
                self.ask("gelistirici", {"files": files})
            self.assertFalse((self.work / "boot").exists())

    def test_developer_is_told_its_paths_and_unexpected_path_names_both(self):
        code = "pub fn unit() -> u8 { 1 }\n"
        with self.assertRaisesRegex(ValueError, r"'gece/kabul/pure.rs'.*\['boot/pure.rs'\]"):
            self.ask("gelistirici", {"files": [{"path": "boot/pure.rs", "content": code},
                                               {"path": "gece/kabul/pure.rs", "content": code}]})
        self.assertFalse((self.work / "boot").exists())
        system = json.loads(next(self.logs.glob("gelistirici-*/request.json")).read_text())["messages"][0]["content"]
        self.assertIn('Authorized paths: ["boot/pure.rs"]', system)
        self.assertIn("#[no_mangle]", system)
        self.assertIn("Write no tests", system)
        self.assertIn("# Working in this project", system)
        self.assertNotIn("# Projede çalışma", system)

    def test_verifier_treats_probe_as_frozen(self):
        (self.work / "boot").mkdir()
        (self.work / "boot/pure.rs").write_text("pub fn unit() {}")
        self.ask("inceleyen", {"verdict": "ACCEPT", "rationale": "Safe"}, {"stage": "source_review"})
        system = json.loads(next(self.logs.glob("inceleyen-*/request.json")).read_text())["messages"][0]["content"]
        self.assertIn("frozen, trusted and not part of the candidate", system)
        self.assertIn("judge the current candidate", system)
        self.assertIn("Do not recompute hash, checksum", system)
        self.assertIn("never reject for missing tests", system)

    def test_resumed_developer_records_identical_file_without_rewriting(self):
        path = self.work / "boot/pure.rs"
        reply = {"files": [{"path": "boot/pure.rs", "content": "pub fn unit() {}\n"}]}
        first = json.loads(self.ask("gelistirici", reply))["boot/pure.rs"]
        inode = path.stat().st_ino
        repeated = json.loads(self.ask("gelistirici", reply))["boot/pure.rs"]
        self.assertEqual(repeated, {"before": first["after"], "after": first["after"], "outcome": "unchanged"})
        self.assertEqual(path.stat().st_ino, inode)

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

    def test_window_follows_the_role_profile(self):
        self.logs.mkdir()
        alias = local.LOCAL_ALIASES["qwen4"]
        reply = {"model": alias, "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}
        with patch.object(local, "backend", return_value=contextlib.nullcontext(("http://127.0.0.1:123/v1", alias))), \
             patch.object(model, "post", side_effect=[{"prompt": "long"}, {"tokens": [0] * 9000}, reply]):
            model.complete("gelistirici", self.logs, [], 10)
        self.assertEqual(json.loads((self.logs / "request.json").read_text())["max_tokens"], 3300)
        with patch.object(local, "backend", return_value=contextlib.nullcontext(("http://127.0.0.1:123/v1", alias))), \
             patch.object(model, "post", side_effect=[{"prompt": "long"}, {"tokens": [0] * 32300}]), \
             self.assertRaisesRegex(ValueError, "32768-token window"):
            model.complete("gelistirici", self.logs, [], 10)

    def test_architect_can_run_on_qwen4_but_not_on_other_profiles(self):
        self.logs.mkdir()
        alias = local.LOCAL_ALIASES["qwen4"]
        reply = {"model": alias, "choices": [{"finish_reason": "stop", "message": {"content": '{"design":"d"}'}}]}
        with patch.object(local, "backend", return_value=contextlib.nullcontext(("http://127.0.0.1:123/v1", alias))) as backend, \
             patch.object(model, "post", side_effect=[{"prompt": "p"}, {"tokens": [0] * 9000}, reply]):
            model.complete("mimar", self.logs, [], 10, profile="qwen4")
        self.assertEqual(backend.call_args.args[0], "qwen4")
        with self.assertRaisesRegex(ValueError, "installed inkling or qwen4"):
            model.complete("mimar", self.logs, [], 10, profile="bonsai")

    def test_architect_is_asked_for_a_short_design_without_code(self):
        self.ask("mimar", {"design": "Call parse, then apply."})
        request = json.loads(next(self.logs.glob("mimar-*/request.json")).read_text())
        self.assertIn("at most 150 words of plain text, no code blocks and no tests", request["messages"][0]["content"])
        self.assertEqual(request["max_tokens"], 900)

    def test_private_model_lock_is_never_created(self):
        lock = self.work / "missing-parent" / "absent.lock"
        with patch.object(local, "LOCK", lock), self.assertRaises(FileNotFoundError):
            with local.backend("inkling", private_dir=self.logs):
                self.fail()
        self.assertFalse(lock.parent.exists())
        with patch.object(local, "LOCK", lock), self.assertRaisesRegex(RuntimeError, "readable shared lock"):
            local.check_private_lock()
        self.assertFalse(lock.parent.exists())

    def test_malformed_local_responses_fail_one_turn(self):
        self.logs.mkdir()
        prompt = {"prompt": "text"}
        tokens = {"tokens": [1]}
        cases = [[None], [{}], [prompt, []], [prompt, {"tokens": "wrong"}],
                 [prompt, tokens, None], [prompt, tokens, {"model": local.INKLING, "choices": [None]}],
                 [prompt, tokens, {"model": local.INKLING, "choices": [{"message": []}]}]]
        for replies in cases:
            with self.subTest(replies=replies), patch.object(local, "backend", return_value=contextlib.nullcontext(
                    ("http://127.0.0.1:2345/v1", local.INKLING))), patch.object(model, "post", side_effect=replies), \
                    self.assertRaises(ValueError):
                model.complete("mimar", self.logs, [], 10)

    def test_private_lock_retries_contention_until_deadline(self):
        lock = self.work / "existing.lock"
        lock.touch()
        with patch.object(local, "LOCK", lock), patch.object(local.fcntl, "flock", side_effect=[BlockingIOError, None]), \
             patch.object(local.time, "monotonic", return_value=1), patch.object(local.time, "sleep") as sleep, \
             patch.object(local, "managed_backend", return_value=contextlib.nullcontext("available")):
            with local.backend("inkling", private_dir=self.logs, deadline=2) as result:
                self.assertEqual(result, "available")
            sleep.assert_called_once_with(0.25)
        with patch.object(local, "LOCK", lock), patch.object(local.fcntl, "flock", side_effect=BlockingIOError), \
             patch.object(local.time, "monotonic", side_effect=[1, 1.5, 2]), patch.object(local.time, "sleep") as sleep, \
             self.assertRaisesRegex(RuntimeError, "Another SezgiOS model session"):
            with local.backend("inkling", private_dir=self.logs, deadline=2):
                self.fail()
        sleep.assert_called_once_with(0.25)

    @unittest.skipUnless(sys.platform == "darwin", "macOS sandbox")
    def test_private_sandbox_restricts_home_reads_and_writes(self):
        self.logs.mkdir()
        runtime = self.work / "runtime"
        runtime.mkdir()
        library = runtime / "lib"
        weights = self.work / "weights.gguf"
        private = self.logs / "allowed"
        for path in [library, weights, private]:
            path.write_text("sample")
        sibling = self.work / "previous.rs"
        command = ["/usr/bin/sandbox-exec", "-p", local.private_profile(self.logs, runtime, [weights])]
        for path in [library, weights, private]:
            result = subprocess.run([*command, "/bin/cat", str(path)], capture_output=True)
            self.assertEqual((result.returncode, result.stdout), (0, b"sample"))
        self.assertNotEqual(subprocess.run([*command, "/bin/cat", str(sibling)], capture_output=True).returncode, 0)
        for path in [weights, sibling, library]:
            self.assertNotEqual(subprocess.run([*command, "/usr/bin/touch", str(path)], capture_output=True).returncode, 0)
        subprocess.run([*command, "/usr/bin/touch", str(self.logs / "output")], check=True)

    @unittest.skipUnless(sys.platform == "darwin", "private model runs need the macOS sandbox")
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
