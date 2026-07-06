"""A tiny, self-contained demo target for exercising the IDOR/BAC toolkit.

Uses only the standard library so it runs anywhere. It intentionally contains
ONE broken-access-control endpoint and ONE correctly-secured endpoint so you
can see the toolkit flag the vulnerable one and clear the safe one.

Run:  python demo/vulnerable_app.py --port 8000

Tokens (Bearer):
    token-user-a  -> user_a  (owns invoices 1001, 1002)
    token-user-b  -> user_b  (owns invoice 2001)
    token-admin   -> admin   (may read everything)
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKENS = {
    "token-user-a": "user_a",
    "token-user-b": "user_b",
    "token-admin": "admin",
}

INVOICES = {
    "1001": {"id": "1001", "owner": "user_a", "amount": 100, "note": "user_a private"},
    "1002": {"id": "1002", "owner": "user_a", "amount": 200, "note": "user_a private"},
    "2001": {"id": "2001", "owner": "user_b", "amount": 999, "note": "user_b private"},
}

PROFILES = {
    "1001": {"user": "user_a", "email": "a@example.com", "ssn": "REDACTED-A"},
    "2001": {"user": "user_b", "email": "b@example.com", "ssn": "REDACTED-B"},
}


def _identify(handler: "Handler") -> str | None:
    auth = handler.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return TOKENS.get(auth[len("Bearer "):].strip())
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the demo quiet
        pass

    def _send(self, code: int, payload: dict):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        user = _identify(self)
        if user is None:
            return self._send(401, {"error": "unauthenticated"})

        parts = [p for p in self.path.split("?")[0].split("/") if p]

        # VULNERABLE: /api/invoices/<id> returns any invoice to any authed user.
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "invoices":
            inv = INVOICES.get(parts[2])
            if not inv:
                return self._send(404, {"error": "not found"})
            return self._send(200, inv)  # <-- no ownership check (IDOR)

        # SECURE: /api/users/<id>/profile enforces ownership (or admin).
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "users" and parts[3] == "profile":
            profile = PROFILES.get(parts[2])
            if not profile:
                return self._send(404, {"error": "not found"})
            if user != profile["user"] and user != "admin":
                return self._send(403, {"error": "forbidden"})
            return self._send(200, profile)

        return self._send(404, {"error": "unknown route"})

    def do_PUT(self):
        user = _identify(self)
        if user is None:
            return self._send(401, {"error": "unauthenticated"})

        parts = [p for p in self.path.split("?")[0].split("/") if p]

        # VULNERABLE: any authed user can update any invoice.
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "invoices":
            inv = INVOICES.get(parts[2])
            if not inv:
                return self._send(404, {"error": "not found"})
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                data = {}
            inv["amount"] = data.get("amount", inv["amount"])  # <-- no ownership check
            return self._send(200, inv)

        return self._send(404, {"error": "unknown route"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Vulnerable demo target (for testing only).")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Demo target on http://{args.host}:{args.port} (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
