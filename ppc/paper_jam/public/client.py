#!/usr/bin/env python3
import argparse
import socket
import sys
from pathlib import Path


def recv_line(sock: socket.socket) -> str:
    chunks = []
    while True:
        byte = sock.recv(1)
        if not byte:
            break
        if byte == b"\n":
            break
        chunks.append(byte)
    return b"".join(chunks).decode("utf-8")


def fetch_transcript(sock: socket.socket) -> str:
    header = recv_line(sock)
    if not header:
        raise RuntimeError("empty response")
    parts = header.split()
    if len(parts) != 3:
        raise RuntimeError(f"bad header: {header!r}")

    macros = int(parts[1])
    queries = int(parts[2])

    lines = [header]
    for _ in range(10):
        lines.append(recv_line(sock))
    for _ in range(macros):
        macro_head = recv_line(sock)
        lines.append(macro_head)
        _, _, length = macro_head.split()
        for _ in range(int(length)):
            lines.append(recv_line(sock))
    for _ in range(queries):
        lines.append(recv_line(sock))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch or submit for Paper Jam")
    parser.add_argument("host")
    parser.add_argument("port", type=int)
    parser.add_argument("--answers", type=Path, help="File with answers for all ASK queries")
    args = parser.parse_args()

    with socket.create_connection((args.host, args.port)) as sock:
        transcript = fetch_transcript(sock)
        sys.stdout.write(transcript)
        sys.stdout.flush()

        if args.answers is None:
            return

        with args.answers.open("rb") as handle:
            sock.sendall(handle.read())

        chunks = []
        while True:
            data = sock.recv(65536)
            if not data:
                break
            chunks.append(data)
        if chunks:
            sys.stderr.write(b"".join(chunks).decode("utf-8", errors="replace"))


if __name__ == "__main__":
    main()
