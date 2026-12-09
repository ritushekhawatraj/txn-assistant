"""Minimal HTTP API. POST /chat {"session":"s1","message":"..."} commiting changes to local branch"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from .dialogue import Assistant

SESSIONS = {}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            sid = body.get("session", "default")
            new = sid not in SESSIONS
            bot = SESSIONS.setdefault(sid, Assistant())
            msg = body.get("message", "")
            reply = bot.start() if new and not msg else bot.handle(msg)
            code, out = 200, {"session": sid, "reply": reply}
        except (ValueError, KeyError) as e:
            code, out = 400, {"error": f"bad request: {e}"}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    print("Serving on http://127.0.0.1:8000/chat")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
