from __future__ import annotations

import argparse
import socket
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def recv_banner(sock: socket.socket) -> str:
    buf = bytearray()
    while b"BEGIN TRANSCRIPT\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            break
        buf.extend(chunk)
    return buf.decode("utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit the intended ORCHID-86 solve transcript.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=31337)
    parser.add_argument("--file", type=Path, default=ROOT / "solve.txt")
    args = parser.parse_args()

    transcript = args.file.read_text(encoding="utf-8")
    if not transcript.endswith("\n"):
        transcript += "\n"

    with socket.create_connection((args.host, args.port)) as sock:
        print(recv_banner(sock), end="")
        sock.sendall(transcript.encode("utf-8"))
        sock.sendall(b"EOF\n")
        sock.shutdown(socket.SHUT_WR)

        response = bytearray()
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response.extend(chunk)

    print(response.decode("utf-8", errors="replace"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
