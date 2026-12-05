import contextlib
import io
import json
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tools import yerel_ajan as agent


class LocalAgentTest(unittest.TestCase):
    def test_role_defaults_and_explicit_model(self):
        for role, explicit, expected in (
            ("mimar", None, "inkling"), ("gelistirici", None, "qwen4"),
            ("inceleyen", None, "qwen4"), ("gelistirici", "bonsai", "bonsai"),
        ):
            with self.subTest(role=role, explicit=explicit), patch.object(agent, "pi_binary"), \
                    patch.object(agent, "backend", side_effect=RuntimeError("selected")) as select:
                with self.assertRaisesRegex(RuntimeError, "selected"):
                    agent.run(SimpleNamespace(doctor=False, model=explicit, rol=role))
                select.assert_called_once_with(expected)

    def test_one_shot_requires_completed_assistant_text(self):
        for reason, text, child_code, expected_code, expected_output in (
            ("stop", "review complete", 0, 0, "review complete\n"),
            ("error", "partial", 0, 1, ""),
            ("length", "partial", 0, 1, ""),
            ("stop", "  ", 0, 1, ""),
            ("stop", "review complete", 7, 7, ""),
        ):
            with self.subTest(reason=reason, text=text, child_code=child_code):
                child = Mock()
                child.stdout = [json.dumps({"type": "message_end", "message": {
                    "role": "assistant", "stopReason": reason,
                    "content": [{"type": "text", "text": text}],
                }})]
                child.wait.return_value = child_code
                output = io.StringIO()
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(agent.one_shot(child), expected_code)
                self.assertEqual(output.getvalue(), expected_output)

    @unittest.skipUnless((agent.ROOT / "ajanlar/runtime/node_modules/.bin/pi").is_file(),
                         "install the pinned Pi runtime to check the wire request")
    def test_pi_role_request_and_session(self):
        requests = []
        counted = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path in ("/apply-template", "/tokenize"):
                    counted.append((self.path, body))
                    if self.path == "/tokenize" and profile == "inkling":
                        self.send_error(503)
                        return
                    result = {"prompt": "rendered tools and messages"} if self.path == "/apply-template" else {"tokens": [42] * 7200}
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps(result).encode())
                    return
                requests.append(body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                delta = {"role": "assistant", "content": "review complete"}
                reason = "stop"
                if profile == "qwen" and len(requests) == 1:
                    cases = [("read", {"path": "@.sezgios/sessions/private.jsonl"}),
                             ("grep", {"pattern": "private", "path": ".sezgios/checks/../sessions"}),
                             ("ls", {"path": str(root / ".sezgios/sessions")}),
                             ("find", {"pattern": "*.jsonl", "path": "session-link"}),
                             ("edit", {"path": ".sezgios/sessions/private.jsonl",
                                       "edits": [{"oldText": "old", "newText": "new"}]}),
                             ("write", {"path": "session-link/new/history.jsonl", "content": "private"}),
                             ("read", {"path": ".sezgios/checks/report.txt"})]
                    delta = {"role": "assistant", "tool_calls": [
                        {"index": i, "id": f"call_{i}", "type": "function",
                         "function": {"name": name, "arguments": json.dumps(params)}}
                        for i, (name, params) in enumerate(cases)
                    ]}
                    reason = "tool_calls"
                for delta, finish in [(delta, None), ({}, reason)]:
                    chunk = {"choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
                    if finish:
                        tokens = 128 if reason == "tool_calls" else 4769
                        chunk["usage"] = {"prompt_tokens": tokens, "completion_tokens": 2, "total_tokens": tokens + 2}
                    self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")

        with tempfile.TemporaryDirectory() as folder, HTTPServer(("127.0.0.1", 0), Handler) as server:
            root = Path(folder)
            checks = root / ".sezgios/checks"
            checks.mkdir(parents=True)
            (checks / "report.txt").write_text("Public check result")
            (root / "session-link").symlink_to(root / ".sezgios/sessions")
            for path in ["AGENTS.en.md", "AGENTS.md", "ajanlar", "tools"]:
                (root / path).symlink_to(agent.ROOT / path)
            worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
            worker.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/v1"
                for profile, alias, language, template in [
                    ("qwen", "qwen-local", "en", {"enable_thinking": False}),
                    ("bonsai", "bonsai-local", "en", {"enable_thinking": False}),
                    ("qwen4", "qwen4-local", "tr", {"enable_thinking": False}),
                    ("inkling", "inkling-unbound", "en", {"reasoning_effort": "none"}),
                ]:
                    with self.subTest(profile=profile):
                        role = "gelistirici" if profile == "qwen" else "inceleyen"
                        args = SimpleNamespace(model=profile, rol=role, lang=language, devam=False,
                                               doctor=False, prompt="@nonexistent-file review this")
                        output = io.StringIO()
                        requests.clear()
                        counted.clear()
                        first_prompt = args.prompt
                        sessions = root / ".sezgios/sessions" / profile / args.rol
                        with patch.object(agent, "ROOT", root), patch.dict(agent.os.environ, {"SEZGI_PI": ""}), \
                             patch.object(agent, "backend", return_value=contextlib.nullcontext((url, alias))), \
                             contextlib.redirect_stdout(output):
                            self.assertEqual(agent.run(args), 0)
                            session, = sessions.glob("*.jsonl")
                            args.devam = True
                            args.prompt = "Summarize the earlier review"
                            self.assertEqual(agent.run(args), 0)
                        self.assertEqual(output.getvalue(), "review complete\n" * 2)
                        request, *after_tools, continuation = requests
                        if profile == "qwen":
                            tool_request, = after_tools
                            results = [m["content"] for m in tool_request["messages"] if m["role"] == "tool"]
                            self.assertEqual(len(results), 7)
                            for result in results[:-1]:
                                self.assertIn("Private Pi session history", result)
                            self.assertIn("Public check result", results[-1])
                            self.assertFalse((root / "session-link/new").exists())
                        else:
                            self.assertFalse(after_tools)
                        if agent.local_backend.window(profile) > 8192:
                            # The 32K window leaves Pi's own budget intact: no server-side recount.
                            self.assertEqual(counted, [])
                            self.assertEqual(continuation["max_tokens"], 1800)
                        else:
                            self.assertEqual([path for path, _ in counted], ["/apply-template", "/tokenize"])
                            self.assertEqual(counted[0][1], {key: continuation[key] for key in
                                                            ("messages", "tools", "chat_template_kwargs")})
                            self.assertEqual(counted[1][1], {"content": "rendered tools and messages",
                                                             "add_special": True, "parse_special": True})
                            self.assertEqual(continuation["max_tokens"], 1 if profile == "inkling" else 928)
                        self.assertEqual(request["model"], alias)
                        self.assertEqual((request.get("temperature"), request.get("chat_template_kwargs")),
                                         (0.1, template))
                        role_tools = {"edit", "write"} if role == "gelistirici" else {"sezgi_changes", "sezgi_check"}
                        self.assertSetEqual({tool["function"]["name"] for tool in request["tools"]},
                                            {"read", "grep", "find", "ls", "rust_doc"} | role_tools)
                        self.assertIn(first_prompt, json.dumps(request["messages"][-1]))
                        self.assertIn(agent.ROLES[args.rol][0], json.dumps(request["messages"][0]))
                        rules = root / ("AGENTS.md" if language == "tr" else "AGENTS.en.md")
                        self.assertIn(rules.read_text().splitlines()[0],
                                      request["messages"][0]["content"])
                        users = [m for m in continuation["messages"] if m["role"] == "user"]
                        earlier, later = users
                        self.assertIn(first_prompt, json.dumps(earlier["content"]))
                        self.assertIn(args.prompt, json.dumps(later["content"]))
                        self.assertEqual(list(sessions.glob("*.jsonl")), [session])
                        self.assertIn(args.prompt, session.read_text())
            finally:
                server.shutdown()
                worker.join()


class AgentWindowTest(unittest.TestCase):
    def test_pi_window_matches_the_served_profile(self):
        expected = {"qwen4-local": 32768, "inkling-unbound": 8192, "bonsai-local": 8192}
        for alias, size in expected.items():
            with self.subTest(alias=alias), tempfile.TemporaryDirectory() as folder:
                agent.configure(Path(folder), "http://127.0.0.1:1/v1", alias)
                models = json.loads((Path(folder) / "models.json").read_text())
                self.assertEqual(models["providers"]["sezgios"]["models"][0]["contextWindow"], size)
