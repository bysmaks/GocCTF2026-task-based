#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path


def ensure_volatility_runtime() -> None:
    try:
        import volatility3  # noqa: F401

        return
    except ImportError:
        pass

    if os.environ.get("_GHOSTWATCH_REEXECED") == "1":
        raise SystemExit("volatility3 is not importable even after re-exec")

    vol_path = shutil.which("vol")
    if not vol_path:
        raise SystemExit("vol command not found")

    first_line = Path(vol_path).read_text(encoding="utf-8").splitlines()[0]
    if not first_line.startswith("#!"):
        raise SystemExit("failed to locate volatility python interpreter")

    interpreter = first_line[2:]
    env = dict(os.environ)
    env["_GHOSTWATCH_REEXECED"] = "1"
    os.execve(interpreter, [interpreter, *sys.argv], env)


ensure_volatility_runtime()

from volatility3.framework import contexts  # noqa: E402
from volatility3.framework.interfaces.configuration import path_join  # noqa: E402
from volatility3.framework.layers import lime, physical  # noqa: E402


ARCHIVE_WORKER = b"archive-worker\x00"
FLAG_MAP_NAME = b"flag_chunks\x00"
FLAG_RE = re.compile(rb"goctf\{[^}]+\}", re.IGNORECASE)
KEY_RE = re.compile(r"^[a-z][a-z-]{6,63}$")


def build_lime_layer(dump_path: Path) -> lime.LimeLayer:
    context = contexts.Context()
    base_name = "ghostwatch_base"
    layer_name = "ghostwatch_lime"

    context.config[path_join(base_name, "location")] = f"file://{dump_path.resolve().as_posix()}"
    base_layer = physical.FileLayer(context, base_name, base_name)
    context.layers.add_layer(base_layer)

    context.config[path_join(layer_name, "base_layer")] = base_name
    lime_layer = lime.LimeLayer(context, layer_name, layer_name)
    context.layers.add_layer(lime_layer)
    return lime_layer


def iter_hits(layer: lime.LimeLayer, needle: bytes, chunk_size: int = 16 * 1024 * 1024):
    overlap = len(needle) - 1
    carry = b""
    carry_addr = layer.minimum_address
    addr = layer.minimum_address

    while addr <= layer.maximum_address:
        size = min(chunk_size, layer.maximum_address - addr + 1)
        data = layer.read(addr, size, pad=True)
        haystack = carry + data
        start = 0
        while True:
            index = haystack.find(needle, start)
            if index < 0:
                break
            yield carry_addr + index
            start = index + 1
        carry = haystack[-overlap:] if overlap else b""
        carry_addr = addr + size - len(carry)
        addr += size


def recover_key(layer: lime.LimeLayer) -> bytes:
    candidates: Counter[str] = Counter()

    for hit in iter_hits(layer, ARCHIVE_WORKER):
        window = layer.read(hit, 0x100, pad=True)
        for raw in window.split(b"\x00"):
            if not raw:
                continue
            try:
                text = raw.decode("ascii")
            except UnicodeDecodeError:
                continue
            if text == "archive-worker":
                continue
            if "/" in text:
                continue
            if "-" not in text:
                continue
            if not KEY_RE.fullmatch(text):
                continue
            candidates[text] += 1

    if not candidates:
        raise SystemExit("failed to recover xor key from archive-worker strings")

    return candidates.most_common(1)[0][0].encode("ascii")


def recover_flag_chunks(layer: lime.LimeLayer) -> tuple[int, int, int, list[int]]:
    matches = []

    for hit in iter_hits(layer, FLAG_MAP_NAME):
        if hit < layer.minimum_address + 0x50:
            continue

        window = layer.read(hit - 0x50, 0x240, pad=True)
        key_size = int.from_bytes(window[0x0C:0x10], "little")
        value_size = int.from_bytes(window[0x10:0x14], "little")
        max_entries = int.from_bytes(window[0x14:0x18], "little")
        map_type = int.from_bytes(window[0x70:0x74], "little")

        if key_size != 4 or value_size != 8 or not (1 <= max_entries <= 64) or map_type != 2:
            continue

        values_offset = 0x140
        values = [
            int.from_bytes(window[values_offset + index * 8 : values_offset + (index + 1) * 8], "little")
            for index in range(max_entries)
        ]

        if not any(values):
            continue

        matches.append((hit, key_size, value_size, values))

    if not matches:
        raise SystemExit("failed to locate kernel bpf map flag_chunks")

    matches.sort(key=lambda item: sum(value != 0 for value in item[3]), reverse=True)
    hit, key_size, value_size, values = matches[0]
    return hit, key_size, value_size, values


def xor_repeat(data: bytes, key: bytes) -> bytes:
    return bytes(byte ^ key[index % len(key)] for index, byte in enumerate(data))


def recover_flag(chunks: list[int], key: bytes) -> str:
    encoded = b"".join(chunk.to_bytes(8, "little") for chunk in chunks)
    decoded = xor_repeat(encoded, key)
    match = FLAG_RE.search(decoded)
    if not match:
        raise SystemExit("failed to recover flag from decoded bytes")
    return match.group(0).decode("ascii")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recover Ghostwatch flag from the memory dump using Volatility layers.")
    parser.add_argument(
        "dump",
        nargs="?",
        default="public/ghostwatch.lime",
        help="Path to the LiME memory dump.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dump_path = Path(args.dump)
    if not dump_path.is_file():
        raise SystemExit(f"dump not found: {dump_path}")

    layer = build_lime_layer(dump_path)
    key = recover_key(layer)
    map_addr, key_size, value_size, chunks = recover_flag_chunks(layer)
    flag = recover_flag(chunks, key)

    print(f"[+] key: {key.decode('ascii')}")
    print(f"[+] map address: 0x{map_addr:x}")
    print(f"[+] map key_size={key_size} value_size={value_size} entries={len(chunks)}")
    print("[+] chunks:")
    for index, chunk in enumerate(chunks):
        print(f"    [{index}] 0x{chunk:016x}")
    print(f"[+] flag: {flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
