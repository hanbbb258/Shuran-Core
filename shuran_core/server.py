"""Loopback-only, single-user playground. Run with python -m shuran_core.server."""

import json
import os
import secrets
import sqlite3
import threading
import time
from datetime import datetime
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .chat import Chat
from .model import configured


def serve():
    path = Path(os.environ.get("SHURAN_DATA") or Path.home() / ".shuran-core")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    database = path / "demo.sqlite3"
    model = configured()
    options = {
        "database": database,
        "model": model,
        "limit": int(os.getenv("SHURAN_LIMIT") or 40),
    }
    if os.getenv("SHURAN_PERSONA"):
        options["persona"] = os.environ["SHURAN_PERSONA"]
    nonce = secrets.token_hex(24)
    lock = threading.Lock()
    port = int(os.getenv("SHURAN_PORT", "8765"))
    origins = {f"http://{host}:{port}" for host in ("localhost", "127.0.0.1")}
    panel = (
        Path(__file__)
        .with_name("panel.html")
        .read_text("utf8")
        .replace("__NONCE__", nonce)
        .encode()
    )

    def run(data):
        with lock:
            app = Chat(**options)
            try:
                app.tick()
                notice = None
                if data.get("op") == "chat":
                    answer = app.ask(data["text"], data["id"])
                    if data["text"].strip().startswith("/"):
                        notice = answer
                elif data.get("op") == "tick":
                    if os.getenv("SHURAN_OFFERS") == "1":
                        app.offer(datetime.now().astimezone().tzinfo)
                elif data.get("op") != "state":
                    raise ValueError("invalid operation")
                state = app.state()
                state["notice"] = notice
                state["offers"] = os.getenv("SHURAN_OFFERS") == "1"
                return state
            finally:
                app.close()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; img-src data:; frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if (
                "http://" + self.headers.get("Host", "") not in origins
                or self.path != "/"
            ):
                return self.reply(404, b"{}")
            self.reply(200, panel, "text/html")

        def do_POST(self):
            origin = "http://" + self.headers.get("Host", "")
            if (
                self.path != "/api"
                or origin not in origins
                or self.headers.get("Origin") != origin
                or self.headers.get("X-Panel") != nonce
            ):
                return self.reply(403, b"{}")
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 16000:
                    raise TypeError()
                data = json.loads(self.rfile.read(n))
                if not isinstance(data, dict):
                    raise TypeError()
                result = run(data)
            except (
                OSError,
                sqlite3.Error,
                ValueError,
                RuntimeError,
                TypeError,
                KeyError,
                IndexError,
                HTTPException,
            ) as exc:
                print("Request failed", type(exc).__name__, flush=True)
                return self.reply(400, b'{"error":true}')
            self.reply(200, json.dumps(result).encode())

    def life():
        while True:
            time.sleep(60)
            try:
                run({"op": "tick"})
            except (
                OSError,
                sqlite3.Error,
                ValueError,
                RuntimeError,
                TypeError,
                KeyError,
                IndexError,
                HTTPException,
            ) as exc:
                print("Activity skipped", type(exc).__name__, flush=True)

    run({"op": "tick"})
    host = "0.0.0.0" if os.getenv("SHURAN_CONTAINER") == "1" else "127.0.0.1"
    with ThreadingHTTPServer((host, port), Handler) as server:
        threading.Thread(target=life, daemon=True).start()
        print(f"http://127.0.0.1:{port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    serve()
