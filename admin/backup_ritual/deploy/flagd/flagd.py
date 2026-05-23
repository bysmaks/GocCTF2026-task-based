#!/usr/bin/env python3
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("FLAG")

class Handler(BaseHTTPRequestHandler):
    server_version = "flagd/1.0"

    def log_message(self, fmt, *args):
        return

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/flag":
            self._json(404, {"error": "not_found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            req = json.loads(body.decode())
        except Exception:
            self._json(400, {"error": "bad_json"})
            return

        instance_id = str(req.get("instance_id", ""))
        token = str(req.get("token", ""))
        local_status = str(req.get("local_status", ""))

        if not instance_id or len(token) < 24:
            self._json(403, {"error": "bad_instance_auth"})
            return

        # The local checker only sends this after validating the restored service.
        if not hmac.compare_digest(local_status, "ledgerd-restored-and-healthy"):
            self._json(403, {"error": "local_check_failed"})
            return

        self._json(200, {"flag": FLAG})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
