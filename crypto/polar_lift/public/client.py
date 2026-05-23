#!/usr/bin/env python3
import json
import socket
import sys


def main() -> None:
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} HOST PORT", file=sys.stderr)
        raise SystemExit(1)

    host = sys.argv[1]
    port = int(sys.argv[2])

    with socket.create_connection((host, port)) as sock:
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)

    payload = b"".join(chunks).decode("ascii").strip()
    print(json.dumps(json.loads(payload), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
