#!/usr/bin/env python3
import json
import socketserver
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task_data import FLAG_PATH_DEFAULT, build_challenge, read_flag


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        flag = read_flag(FLAG_PATH_DEFAULT)
        payload = json.dumps(build_challenge(flag), ensure_ascii=True, separators=(",", ":"))
        self.wfile.write(payload.encode("ascii") + b"\n")


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    host = "0.0.0.0"
    port = 31337
    with ThreadedTCPServer((host, port), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
