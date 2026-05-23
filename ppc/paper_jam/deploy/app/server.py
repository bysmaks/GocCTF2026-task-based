#!/usr/bin/env python3
import socketserver
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.runtime import ANSWERS_PATH, FLAG_PATH_DEFAULT, TRANSCRIPT_PATH, load_answers, read_flag


TRANSCRIPT = TRANSCRIPT_PATH.read_bytes()
ANSWERS = load_answers(ANSWERS_PATH)


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        self.request.settimeout(180)
        self.wfile.write(TRANSCRIPT)

        for index, expected in enumerate(ANSWERS, start=1):
            line = self.rfile.readline()
            if not line:
                self.wfile.write(f"unexpected eof on answer #{index}\n".encode("ascii"))
                return
            if line.strip().upper() != expected:
                self.wfile.write(f"wrong answer on query #{index}\n".encode("ascii"))
                return

        flag = read_flag(FLAG_PATH_DEFAULT).decode("utf-8")
        self.wfile.write(b"OK\n")
        self.wfile.write(flag.encode("utf-8") + b"\n")


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    with ThreadedTCPServer(("0.0.0.0", 31337), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
