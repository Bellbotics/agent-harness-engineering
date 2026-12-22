"""Local single-user presentation server with optional reviewer credential."""

import json
import os
import secrets
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

from harness.engine import ROOT, SCOPES, Harness
from harness.mission import Denied, Mission
from memory.store import Store

TOKEN = secrets.token_hex(24)
HOST = "127.0.0.1:8765"
PIN = os.getenv("GUARDIAN_REVIEWER_PIN", "")


DATABASE = ROOT / "guardian-v3.sqlite"
NAMES = (*SCOPES, "mission")
WRITE_LOCK = Lock()


@contextmanager
def application(name):
    # Each request owns a SQLite connection on its own thread.
    store = Store(DATABASE)
    try:
        yield Mission(store) if name == "mission" else Harness(store, name)
    finally:
        store.db.close()


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def headers_for(self, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'",
        )
        self.end_headers()

    def reply(self, text, mime="application/json"):
        self.headers_for(mime)
        self.wfile.write(text.encode())

    def state(self, app):
        return dict(app.state(), locked=bool(PIN))

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send_error(403)
        if self.path in (
            "/",
            "/mission.css",
            "/mission.js",
            "/lab",
            "/style.css",
            "/app.js",
        ):
            file, mime = {
                "/": ("mission.html", "text/html"),
                "/mission.css": ("mission.css", "text/css"),
                "/mission.js": ("mission.js", "text/javascript"),
                "/lab": ("index.html", "text/html"),
                "/style.css": ("style.css", "text/css"),
                "/app.js": ("app.js", "text/javascript"),
            }[self.path]
            return self.reply(
                (ROOT / "dashboard" / file)
                .read_text(encoding="utf8")
                .replace("TOKEN_HERE", TOKEN),
                mime,
            )
        if self.path in ["/" + s + "/state" for s in NAMES]:
            with application(self.path.split("/")[1]) as app:
                return self.reply(json.dumps(self.state(app)))
        self.send_error(404)

    def do_POST(self):
        parts = self.path.split("/")
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("X-Demo") != TOKEN
            or len(parts) != 3
            or parts[1] not in NAMES
        ):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 4096:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError
        except (TypeError, ValueError, RecursionError):
            return self.send_error(400)
        role = "operator"
        if body.get("reviewer") is True:
            if PIN and not secrets.compare_digest(
                PIN.encode(), str(body.get("pin", "")).encode()
            ):
                return self.send_error(403)
            role = "reviewer"
        self.headers_for("application/x-ndjson")

        def send(item):
            try:
                self.wfile.write((json.dumps(item) + "\n").encode())
                self.wfile.flush()
            except OSError:
                pass

        # Keep state transitions serialized while allowing independent browser reads.
        with WRITE_LOCK, application(parts[1]) as app:
            try:
                app.step(parts[2], role, body, lambda event: send(dict(event=event)))
            except Denied as exc:
                send(dict(error=str(exc)))
            result = self.state(app)
        send(dict(state=result))


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("Open http://" + HOST, flush=True)
        server.serve_forever()
