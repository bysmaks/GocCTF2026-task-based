#!/usr/bin/env python3

import argparse
from pathlib import Path


def xor_repeat(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def encode_chunks(data: bytes, chunk_size: int = 8) -> list[int]:
    padded = data + (b"\x00" * ((chunk_size - len(data) % chunk_size) % chunk_size))
    chunks = []
    for offset in range(0, len(padded), chunk_size):
        chunk = padded[offset : offset + chunk_size]
        chunks.append(int.from_bytes(chunk, "little"))
    return chunks


def render_header(flag: str, key: str) -> str:
    flag_bytes = flag.encode("utf-8")
    key_bytes = key.encode("utf-8")
    enc_chunks = encode_chunks(xor_repeat(flag_bytes, key_bytes))

    lines = [
        "#ifndef GHOSTWATCH_FLAG_BLOB_H",
        "#define GHOSTWATCH_FLAG_BLOB_H",
        "",
        f"#define GHOSTWATCH_FLAG_LEN {len(flag_bytes)}",
        f"#define GHOSTWATCH_KEY_LEN {len(key_bytes)}",
        f"#define GHOSTWATCH_CHUNK_COUNT {len(enc_chunks)}",
        "",
        'static const char GHOSTWATCH_TRIGGER_PATH[] = "/opt/challenge/.cache/.trigger";',
        f'static const char GHOSTWATCH_KEY[] = "{key}";',
    ]

    for idx, chunk in enumerate(enc_chunks):
        lines.append(f"#define GHOSTWATCH_CHUNK_{idx} 0x{chunk:016x}ULL")

    lines.extend(
        [
            "",
            "#define GHOSTWATCH_UPDATE_FLAG_CHUNKS(map_name) do { \\",
        ]
    )

    for idx, chunk in enumerate(enc_chunks):
        lines.append(
            f"    __u32 key_{idx} = {idx}; __u64 value_{idx} = 0x{chunk:016x}ULL; "
            f"bpf_map_update_elem(&(map_name), &key_{idx}, &value_{idx}, BPF_ANY); \\"
        )

    lines.extend(
        [
            "} while (0)",
            "",
            "#endif",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Render shared Ghostwatch flag material.")
    parser.add_argument("--flag", required=True, help="Flag to encode.")
    parser.add_argument("--key", required=True, help="Repeating XOR key.")
    parser.add_argument("--out", required=True, help="Header path to write.")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_header(args.flag, args.key), encoding="ascii")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
