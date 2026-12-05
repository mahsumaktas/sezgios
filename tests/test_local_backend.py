import contextlib
import io
import json
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import Mock, patch

from tools import local_backend as local


@contextlib.contextmanager
def endpoint(routes):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            seen.append(self.path)
            status, data = routes[self.path]
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "/redirect-target")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as service:
        worker = Thread(target=service.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            yield service.server_port, seen
        finally:
            service.shutdown()
            worker.join()


class LocalBackendTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        lock = patch.object(local, "LOCK", Path(folder.name) / "local-backend.lock")
        lock.start()
        self.addCleanup(lock.stop)

    def test_exact_alias_in_advertised_models_only(self):
        for payload in [None, [], {}, {"data": {"id": "inkling-unbound"}},
                        {"data": [None, "inkling-unbound", {"id": "inkling-unbound-other"}]}]:
            self.assertFalse(local.has_alias(payload, "inkling-unbound"))
        self.assertTrue(local.has_alias({"data": [None, {"id": "inkling-unbound"}]}, "inkling-unbound"))

    def test_inkling_checks_alias_without_loading_a_model(self):
        routes = {"/health": (200, {"status": "ok"}),
                  "/v1/models": (200, {"data": [{"id": "inkling-unbound"}]})}
        with endpoint(routes) as (port, seen), patch.object(local, "INKLING_PORT", port):
            with local.backend("inkling") as result:
                self.assertEqual(result, (f"http://127.0.0.1:{port}/v1", "inkling-unbound"))
            self.assertEqual(seen, ["/health", "/v1/models"])
            routes["/v1/models"] = (200, {"data": [{"id": "unrelated"}]})
            with self.assertRaisesRegex(RuntimeError, "inkling-unbound start"):
                with local.backend("inkling"):
                    self.fail("incorrect model accepted")

    def test_redirect_never_followed(self):
        with endpoint({"/health": (302, {})}) as (port, seen):
            self.assertFalse(local.ready(port, "inkling-unbound"))
            self.assertEqual(seen, ["/health"])

    def test_inkling_sleep_poll_never_wakes_model(self):
        with patch.object(local, "read_json", side_effect=[
                {"is_sleeping": False}, {"is_sleeping": True}]) as get:
            with patch.object(local.time, "sleep"), contextlib.redirect_stderr(io.StringIO()):
                local.wait_for_inkling()
            self.assertEqual([c.args[1] for c in get.call_args_list], ["/props", "/props"])
        with patch.object(local, "read_json", side_effect=ConnectionRefusedError):
            local.wait_for_inkling()

    def test_ambiguous_inkling_state_never_loads_qwen(self):
        for state in [{}, {"is_sleeping": "false"}]:
            with patch.object(local, "read_json", return_value=state):
                with self.assertRaises(RuntimeError):
                    local.wait_for_inkling()

    def test_busy_inkling_times_out(self):
        with patch.object(local, "read_json", return_value={"is_sleeping": False}), \
             patch.object(local.time, "monotonic", side_effect=[0, 151]):
            with self.assertRaisesRegex(RuntimeError, "remains active"):
                local.wait_for_inkling()

    def test_active_inkling_session_excludes_qwen(self):
        with patch.object(local, "doctor"), local.backend("inkling"):
            with self.assertRaisesRegex(RuntimeError, "Another SezgiOS model session"):
                with local.backend("qwen"):
                    self.fail("concurrent model load accepted")

    def test_qwen4_checks_both_default_shards_and_uses_its_own_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "part1.gguf"
            companion = Path(folder) / "part2.gguf"
            model.write_bytes(b"1")
            server = Path(folder) / "llama-server"
            server.touch(mode=0o700)
            env = {"SEZGI_QWEN4_LLAMA_SERVER": str(server), "SEZGI_LLAMA_SERVER": "/missing",
                   "SEZGI_QWEN_GGUF": "/missing", "SEZGI_QWEN_TEMPLATE": "/missing"}
            with patch.dict(local.os.environ, env, clear=True), patch.object(local, "QWEN4_MODEL", model), \
                 patch.object(local, "QWEN4_COMPANION", companion):
                with self.assertRaisesRegex(RuntimeError, "part2.gguf"):
                    local.doctor("qwen4")
                companion.write_bytes(b"2")
                self.assertEqual(local.doctor("qwen4"), f"{model.resolve()} via {server.resolve()}")
                custom = Path(folder) / "custom.gguf"
                custom.write_bytes(b"3")
                with patch.dict(local.os.environ, {"SEZGI_QWEN4_GGUF": str(custom)}):
                    self.assertEqual(local.model_files("qwen4"), (server.resolve(), custom.resolve()))

    def test_bonsai_has_independent_defaults_and_overrides(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "bonsai.gguf"
            model.write_bytes(b"weights")
            server = Path(folder) / "llama-server"
            server.touch(mode=0o700)
            env = {"SEZGI_QWEN4_GGUF": "/missing", "SEZGI_QWEN4_LLAMA_SERVER": "/missing",
                   "SEZGI_QWEN4_TEMPLATE": "/missing", "SEZGI_QWEN_TEMPLATE": "/missing"}
            with patch.dict(local.os.environ, env, clear=True), patch.object(local, "BONSAI_MODEL", model), \
                 patch.object(local, "SEZGIOS_SERVER", server):
                self.assertEqual(local.doctor("bonsai"), f"{model.resolve()} via {server.resolve()}")
                with patch.dict(local.os.environ, {"SEZGI_BONSAI_GGUF": "/missing"}):
                    with self.assertRaisesRegex(RuntimeError, "SEZGI_BONSAI_GGUF"):
                        local.doctor("bonsai")
                with patch.dict(local.os.environ, {"SEZGI_BONSAI_LLAMA_SERVER": "/missing"}):
                    with self.assertRaisesRegex(RuntimeError, "SEZGI_BONSAI_LLAMA_SERVER"):
                        local.doctor("bonsai")

    @patch.object(local, "model_files", return_value=(Path("/llama-server"), Path("/weights.gguf")))
    @patch.object(local, "wait_for_inkling")
    @patch.object(local, "ready", return_value=True)
    @patch.object(local.subprocess, "Popen")
    def test_qwen_owned_server_cleanup_after_interrupt(self, spawn, ready, wait, files):
        process = Mock()
        process.poll.return_value = None
        spawn.return_value = process
        for profile, expected_alias in local.LOCAL_ALIASES.items():
            with self.subTest(profile=profile), self.assertRaises(KeyboardInterrupt):
                with local.backend(profile) as (base, alias):
                    port = int(base.split(":")[-1].split("/")[0])
                    self.assertGreater(port, 0)
                    self.assertEqual(alias, expected_alias)
                    raise KeyboardInterrupt
            command = spawn.call_args.args[0]
            for flag, value in [("--model", "/weights.gguf"), ("--alias", alias),
                                ("--port", str(port)), ("--host", "127.0.0.1")]:
                self.assertEqual(command[command.index(flag) + 1], value)
            self.assertIn("--offline", command)
            if profile == "qwen4":
                self.assertEqual(command[command.index("-ot") + 1], "per_layer_token_embd=CPU")
                self.assertNotIn("--chat-template-file", command)
                self.assertEqual(command[command.index("--ctx-size") + 1], "32768")
                self.assertEqual(command[command.index("--cache-type-k") + 1], "q8_0")
                self.assertEqual(command[command.index("--cache-type-v") + 1], "q8_0")
            else:
                self.assertNotIn("-ot", command)
                self.assertEqual(command[command.index("--ctx-size") + 1], "8192")
                self.assertNotIn("--cache-type-k", command)
            ready.assert_called_with(port, alias)
            process.terminate.assert_called_once()
            process.wait.assert_called()
            process.reset_mock()
