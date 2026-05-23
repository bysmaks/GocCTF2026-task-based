#!/usr/bin/env python3
import json
import secrets
import socketserver
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task_data import (
    FLAG_PATH_DEFAULT,
    ORDER,
    build_banner,
    parse_commitment,
    read_flag,
    verify_target_proof,
)


class Handler(socketserver.StreamRequestHandler):
    def send_json(self, payload) -> None:
        self.wfile.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n")

    def recv_json(self):
        line = self.rfile.readline()
        if not line:
            raise ValueError("unexpected eof")
        return json.loads(line.decode("ascii"))

    def handle(self) -> None:
        banner = build_banner()
        self.send_json(banner)

        try:
            first = self.recv_json()
            commitment = parse_commitment(first)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"bad commitment: {exc}"})
            return

        challenge = secrets.randbelow(ORDER - 1) + 1
        self.send_json({"challenge": str(challenge)})

        try:
            second = self.recv_json()
            response = int(str(second["response"]))
        except Exception as exc:
            self.send_json({"ok": False, "error": f"bad response: {exc}"})
            return

        if verify_target_proof(commitment, challenge, response):
            flag = read_flag(FLAG_PATH_DEFAULT).decode("utf-8")
            self.send_json({"ok": True, "flag": flag})
            return

        self.send_json({"ok": False, "error": "invalid proof"})


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    with ThreadedTCPServer(("0.0.0.0", 31337), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
