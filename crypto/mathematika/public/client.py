#!/usr/bin/env python3
import argparse
import json
import socket
import sys


def recv_line(sock: socket.socket) -> str:
    chunks = []
    while True:
        byte = sock.recv(1)
        if not byte:
            break
        if byte == b"\n":
            break
        chunks.append(byte)
    return b"".join(chunks).decode("ascii")


def send_json(sock: socket.socket, payload) -> None:
    sock.sendall(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive client for Mathematika")
    parser.add_argument("host")
    parser.add_argument("port", type=int)
    args = parser.parse_args()

    with socket.create_connection((args.host, args.port)) as sock:
        banner = json.loads(recv_line(sock))
        print(json.dumps(banner, indent=2, sort_keys=True))

        print("Paste commitment JSON on one line:", file=sys.stderr)
        commitment = json.loads(sys.stdin.readline())
        send_json(sock, commitment)

        challenge = json.loads(recv_line(sock))
        print(json.dumps(challenge, indent=2, sort_keys=True))

        print("Paste response JSON on one line:", file=sys.stderr)
        response = json.loads(sys.stdin.readline())
        send_json(sock, response)

        result = json.loads(recv_line(sock))
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
