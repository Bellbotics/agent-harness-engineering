"""Local-only API and reviewer boundary tests using an ephemeral port."""

import http.client
import json
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

import guardian


class QuietHandler(guardian.Handler):
    def log_message(self, *args):
        pass


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.server = guardian.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.port = self.server.server_port
        self.config = patch.multiple(
            guardian,
            create=True,
            HOST=f"127.0.0.1:{self.port}",
            PIN="fixture",
            DATABASE=self.tmp.name + "/demo.sqlite",
        )
        self.config.start()
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        self.server.serve_forever(poll_interval=0.02)

    def test_idle_browser_connection_does_not_block_lab(self):
        with socket.create_connection(("127.0.0.1", self.port), timeout=2):
            for path in [
                "/",
                "/lab",
                "/app.js",
                "/style.css",
                "/change-guardian/state",
                "/mission/state",
            ]:
                client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                try:
                    client.request("GET", path)
                    response = client.getresponse()
                    self.assertEqual(response.status, 200, path)
                    self.assertTrue(response.read())
                finally:
                    client.close()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.config.stop()

    def post(self, action, data, token=guardian.TOKEN):
        client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        client.request(
            "POST", "/change-guardian/" + action, json.dumps(data), {"X-Demo": token}
        )
        res = client.getresponse()
        body = res.read()
        client.close()
        return res.status, body

    @patch("harness.planner.MODEL", "")
    def test_reviewer(self):
        self.assertEqual(self.post("run", {})[0], 200)
        review = dict(reviewer=True, revision=1, pin="incorrect")
        self.assertEqual(self.post("approve", review)[0], 403)
        review["pin"] = "fixture"
        code, body = self.post("approve", review)
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body.splitlines()[-1])["state"]["active"])
        self.assertNotIn(b'"pin":', body)

    def test_request_boundary(self):
        self.assertEqual(self.post("run", {}, "wrong")[0], 403)
        self.assertEqual(self.post("challenge", {"text": "a" * 5000})[0], 400)
