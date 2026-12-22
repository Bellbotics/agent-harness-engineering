"""Local-only API and reviewer boundary tests using an ephemeral port."""

import http.client
import json
import threading
import unittest
from unittest.mock import patch

import guardian
from harness.engine import SCOPES, Harness
from memory.store import Store


class QuietHandler(guardian.Handler):
    def log_message(self, *args):
        pass


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = guardian.HTTPServer(("127.0.0.1", 0), QuietHandler)
        self.port = self.server.server_port
        self.config = patch.multiple(
            guardian, create=True, HOST=f"127.0.0.1:{self.port}", PIN="fixture", apps={}
        )
        self.config.start()
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        store = Store(":memory:")
        guardian.apps.update({s: Harness(store, s) for s in SCOPES})
        self.server.serve_forever(poll_interval=0.02)
        store.db.close()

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
