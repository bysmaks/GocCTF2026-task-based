#!/usr/bin/env python3
"""Recover boundary-nonce exfiltrated data from the generated PCAP."""

from __future__ import annotations

import argparse
import base64
import re
from pathlib import Path


BOUNDARY_RE = re.compile(
    rb"POST /api/support/tickets/draft HTTP/1\.1\r\n"
    rb"(?:(?!\r\n\r\n).)*?"
    rb"Content-Type: multipart/form-data; boundary=----WebKitFormBoundary([A-Za-z0-9_-]+)\r\n",
    re.DOTALL,
)


def decode_token(token: bytes) -> bytes:
    padding = b"=" * (-len(token) % 4)
    return base64.urlsafe_b64decode(token + padding)


def recover_file(pcap_path: Path) -> bytes:
    data = pcap_path.read_bytes()
    chunks: list[bytes] = []
    for match in BOUNDARY_RE.finditer(data):
        token = match.group(1)
        chunks.append(decode_token(token))

    if not chunks:
        raise SystemExit("No boundary-nonce chunks found in the PCAP.")

    return b"".join(chunks)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract boundary-nonce exfiltrated bytes from a PCAP.")
    parser.add_argument("pcap", type=Path, help="Input PCAP path.")
    parser.add_argument("output", type=Path, help="Recovered output file path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    recovered = recover_file(args.pcap)
    args.output.write_bytes(recovered)
    print(f"Recovered {len(recovered)} bytes into {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
