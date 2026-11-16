"""Real httplib2 integration against a local HTTP fixture; no Google calls."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest

import httplib2

from .api_trace import Journal
from .transport_trace import http_attempts


@contextmanager
def server(mode):
    class Handler(BaseHTTPRequestHandler):
        count = 0

        def do_GET(self):
            Handler.count += 1
            if mode == "retry" and Handler.count == 1:
                self.close_connection = True
                return
            if mode == "redirect" and self.path.startswith("/start"):
                self.send_response(302)
                self.send_header("Location", "/done?token=private")
            else:
                self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass

    service = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=service.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{service.server_port}/start?token=private"
    finally:
        service.shutdown()
        service.server_close()
        thread.join(timeout=2)


class TransportTests(unittest.TestCase):
    def record(self, mode):
        with tempfile.TemporaryDirectory() as directory, server(mode) as url:
            path = Path(directory) / "events.jsonl"
            journal = Journal(path)
            original = httplib2.Http._conn_request
            client = httplib2.Http(proxy_info=None, timeout=3)
            try:
                with http_attempts(journal, 7):
                    response, _ = client.request(url)
                self.assertEqual(response.status, 200)
                self.assertIs(httplib2.Http._conn_request, original)
            finally:
                client.close()
                journal.close()
            text = path.read_text()
            self.assertNotIn("private", text)
            return [json.loads(line) for line in text.splitlines()]

    def test_redirect_is_a_separate_attempt(self):
        rows = self.record("redirect")
        calls = [r for r in rows if r["event"] == "wire_request"]
        self.assertEqual([r["endpoint"]["path"] for r in calls], ["/start", "/done"])
        self.assertEqual(
            [r["status"] for r in rows if r["event"] == "wire_return"], [302, 200]
        )
        self.assertTrue(rows[-1]["hooks_intact"])

    def test_connection_retry_is_a_separate_attempt(self):
        rows = self.record("retry")
        self.assertEqual(len([r for r in rows if r["event"] == "wire_request"]), 2)
        self.assertEqual(len([r for r in rows if r["event"] == "wire_exception"]), 1)
        self.assertEqual(len([r for r in rows if r["event"] == "wire_return"]), 1)
        self.assertTrue(
            all(
                r["pending_attempt"] is None
                for r in rows
                if r["event"] == "wire_connection_stop"
            )
        )

    def test_patch_restored_when_outer_operation_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Journal(Path(directory) / "events.jsonl")
            original = httplib2.Http._conn_request
            with self.assertRaises(ValueError):
                with http_attempts(journal, 1):
                    raise ValueError("not recorded")
            journal.close()
            self.assertIs(httplib2.Http._conn_request, original)


if __name__ == "__main__":
    unittest.main()
