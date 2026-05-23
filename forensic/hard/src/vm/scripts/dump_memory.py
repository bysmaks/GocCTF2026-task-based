#!/usr/bin/env python3

import argparse
import socket
import sys
from pathlib import Path

MAX_CHUNK_SIZE = (1 << 31) - 1


def send_command(sock_path: Path, command: str) -> str:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(1.0)
        sock.connect(str(sock_path))
        sock.sendall((command + "\n").encode("ascii"))
        chunks = []
        while True:
            try:
                data = sock.recv(8192)
            except TimeoutError:
                break
            if not data:
                break
            chunks.append(data.decode("utf-8", errors="replace"))
    return "".join(chunks)


def main() -> int:
    parser = argparse.ArgumentParser(description="Dump guest RAM via the QEMU monitor socket.")
    parser.add_argument("output", help="Raw memory output path.")
    parser.add_argument("--monitor", default="vm/runtime/monitor.sock", help="Monitor socket path.")
    parser.add_argument("--memory-mb", type=int, default=4096, help="Guest memory size in MiB.")
    args = parser.parse_args()

    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    monitor_path = Path(args.monitor).resolve()
    size = args.memory_mb * 1024 * 1024
    remaining = size
    offset = 0
    part_paths = []

    while remaining > 0:
        chunk_size = min(remaining, MAX_CHUNK_SIZE)
        part_path = out_path.with_name(f"{out_path.name}.part{len(part_paths):02d}")
        response = send_command(
            monitor_path,
            f'pmemsave {offset} {chunk_size} "{part_path}"',
        )
        sys.stdout.write(response)
        part_paths.append(part_path)
        offset += chunk_size
        remaining -= chunk_size

    with out_path.open("wb") as merged:
        for part_path in part_paths:
            with part_path.open("rb") as part_file:
                while True:
                    chunk = part_file.read(1024 * 1024)
                    if not chunk:
                        break
                    merged.write(chunk)
            part_path.unlink()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
