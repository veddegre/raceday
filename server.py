#!/usr/bin/env python3
"""Race Day local server.

  python3 server.py

Operator:  http://127.0.0.1:8080/
Finish:    http://127.0.0.1:8080/score
OBS overlays:
  lanes   http://127.0.0.1:8080/overlay/lanes
  podium  http://127.0.0.1:8080/overlay/podium
  combined fallback http://127.0.0.1:8080/overlay
"""

from __future__ import annotations

import getpass
import hmac
import json
import os
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from logic import apply_action, decorate, empty_state

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA_DIR = Path(os.environ.get("DATA_DIR", str(ROOT)))
STATE_PATH = DATA_DIR / "raceday-state.json"
PASSWORD_PATH = DATA_DIR / "operator.password"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8080"))
COOKIE = "raceday_op"
SESSION_SECONDS = 12 * 60 * 60
LOGIN_WINDOW = 10 * 60
LOGIN_LIMIT = 8

sessions: dict[str, float] = {}
login_failures: dict[str, list[float]] = {}
operator_password = ""
state_lock = threading.Lock()


def load_state() -> dict:
    if not STATE_PATH.is_file():
        return empty_state()
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return empty_state()
    state = empty_state()
    state.update(data)
    state.setdefault("log", [])
    return state


def save_state(current: dict) -> None:
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(current, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def generate_password() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(8))


def load_password() -> str:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if PASSWORD_PATH.is_file():
        saved = PASSWORD_PATH.read_text(encoding="utf-8").strip()
        if saved:
            return saved
    chosen = ""
    if sys.stdin.isatty():
        try:
            chosen = getpass.getpass("Operator password (leave blank to generate): ").strip()
        except (EOFError, KeyboardInterrupt):
            print(flush=True)
            chosen = ""
    if not chosen:
        chosen = generate_password()
        print(f"Generated operator password: {chosen}", flush=True)
    PASSWORD_PATH.write_text(chosen + "\n", encoding="utf-8")
    PASSWORD_PATH.chmod(0o600)
    return chosen


def password_matches(candidate: str) -> bool:
    return hmac.compare_digest(candidate.encode("utf-8"), operator_password.encode("utf-8"))


def new_session() -> str:
    token = secrets.token_urlsafe(32)
    sessions[token] = time.time() + SESSION_SECONDS
    return token


def session_valid(token: str | None) -> bool:
    if not token:
        return False
    expires = sessions.get(token)
    if not expires:
        return False
    if expires < time.time():
        sessions.pop(token, None)
        return False
    return True


state = load_state()
operator_password = load_password()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        print(f"{self.address_string()} {args[0]}")

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code: int, payload: dict, cookie: str | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _cookie_token(self) -> str | None:
        raw = self.headers.get("Cookie", "")
        for part in raw.split(";"):
            name, _, value = part.strip().partition("=")
            if name == COOKIE and value:
                return value
        return None

    def _authorized(self) -> bool:
        return session_valid(self._cookie_token())

    def _session_cookie(self, token: str, max_age: int) -> str:
        secure = ""
        forwarded = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip()
        if forwarded == "https":
            secure = "; Secure"
        return (
            f"{COOKIE}={token}; HttpOnly; SameSite=Lax; Path=/{secure}; Max-Age={max_age}"
        )

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        data = json.loads(raw.decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise json.JSONDecodeError("Expected object", raw.decode("utf-8", "replace"), 0)
        return data

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            with state_lock:
                payload = decorate(state)
            self._send_json(200, payload)
            return
        if path == "/api/session":
            self._send_json(200, {"ok": self._authorized()})
            return
        self._serve_static(path)

    def do_POST(self) -> None:
        global state
        path = urlparse(self.path).path
        if path == "/api/login":
            self._login()
            return
        if path == "/api/logout":
            token = self._cookie_token()
            if token:
                sessions.pop(token, None)
            self._send_json(200, {"ok": False}, self._session_cookie("", 0))
            return
        if path != "/api/action":
            self._send_json(404, {"error": "Not found"})
            return
        if not self._authorized():
            self._send_json(401, {"error": "Operator password required"})
            return
        try:
            action = self._read_json()
            with state_lock:
                state = apply_action(state, action)
                save_state(state)
                payload = decorate(state)
            self._send_json(200, payload)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON"})

    def _login(self) -> None:
        ip = self.client_address[0]
        now = time.time()
        recent = [stamp for stamp in login_failures.get(ip, []) if now - stamp < LOGIN_WINDOW]
        login_failures[ip] = recent
        if len(recent) >= LOGIN_LIMIT:
            self._send_json(429, {"error": "Too many tries. Wait a few minutes."})
            return
        try:
            payload = self._read_json()
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON"})
            return
        candidate = str(payload.get("password") or "")
        if not password_matches(candidate):
            login_failures[ip].append(now)
            self._send_json(401, {"error": "Wrong password"})
            return
        login_failures[ip] = []
        token = new_session()
        self._send_json(200, {"ok": True}, self._session_cookie(token, SESSION_SECONDS))

    def _serve_static(self, path: str) -> None:
        routes = {
            "/": "console.html",
            "/score": "score.html",
            "/overlay": "overlay.html",
            "/overlay/lanes": "overlay-lanes.html",
            "/overlay/bug": "overlay-bug.html",
            "/overlay/podium": "overlay-podium.html",
            "/log": "log.html",
            "/preview": "preview.html",
            "/obs": "obs.html",
        }
        filename = routes.get(path)
        if filename:
            file_path = STATIC / filename
        else:
            safe = Path(path.lstrip("/"))
            if ".." in safe.parts:
                self._send_json(403, {"error": "Forbidden"})
                return
            file_path = STATIC / safe
        if not file_path.is_file():
            self._send_json(404, {"error": "Not found"})
            return
        data = file_path.read_bytes()
        types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
        }
        self._send(200, data, types.get(file_path.suffix, "application/octet-stream"))


def main() -> None:
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        raise SystemExit(
            f"Port {PORT} is already in use. Stop the other Race Day server "
            f"(lsof -nP -iTCP:{PORT} -sTCP:LISTEN) and try again."
        ) from exc
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Operator  http://127.0.0.1:{PORT}/", flush=True)
    print(f"Finish    http://127.0.0.1:{PORT}/score", flush=True)
    print(f"Password  {operator_password}  ({PASSWORD_PATH})", flush=True)
    print(f"Lanes     http://127.0.0.1:{PORT}/overlay/lanes", flush=True)
    print(f"Podium    http://127.0.0.1:{PORT}/overlay/podium", flush=True)
    print(f"Preview   http://127.0.0.1:{PORT}/preview", flush=True)
    print(f"Combined  http://127.0.0.1:{PORT}/overlay", flush=True)
    print(f"Results   http://127.0.0.1:{PORT}/log", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
