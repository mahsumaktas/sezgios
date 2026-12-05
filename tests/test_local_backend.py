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

    @patch.object(local, "qwen_files", return_value=(Path("/llama-server"), Path("/weights.gguf")))
    @patch.object(local, "wait_for_inkling")
    @patch.object(local, "ready", return_value=True)
    @patch.object(local.subprocess, "Popen")
    def test_qwen_owned_server_cleanup_after_interrupt(self, spawn, ready, wait, files):
        process = Mock()
        process.poll.return_value = None
        spawn.return_value = process
        with self.assertRaises(KeyboardInterrupt):
            with local.backend("qwen") as (base, alias):
                port = int(base.split(":")[-1].split("/")[0])
                self.assertGreater(port, 0)
                self.assertEqual(alias, "qwen-local")
                raise KeyboardInterrupt
        command = spawn.call_args.args[0]
        for flag, value in [("--model", "/weights.gguf"), ("--alias", alias),
                            ("--port", str(port)), ("--host", "127.0.0.1")]:
            self.assertEqual(command[command.index(flag) + 1], value)
        self.assertIn("--offline", command)
        process.terminate.assert_called_once()
        process.wait.assert_called()
