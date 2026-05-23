#!/usr/bin/env python3
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TRANSCRIPT_PATH = ROOT / "transcript.txt"
ANSWERS_PATH = ROOT / "answers.txt"
META_PATH = ROOT / "meta.txt"


def main() -> None:
    if not TRANSCRIPT_PATH.exists() or not ANSWERS_PATH.exists():
        raise SystemExit("dataset files are missing, run generate.py first")

    lines = TRANSCRIPT_PATH.read_text(encoding="utf-8").splitlines()
    ops, macros, queries = map(int, lines[0].split())
    position = 1 + ops
    for _ in range(macros):
        _, _, length = lines[position].split()
        position += 1 + int(length)

    asks = lines[position:]
    if len(asks) != queries:
        raise SystemExit(f"query count mismatch: {len(asks)} != {queries}")

    answers = ANSWERS_PATH.read_text(encoding="utf-8").splitlines()
    if len(answers) != queries:
        raise SystemExit(f"answer count mismatch: {len(answers)} != {queries}")

    META_PATH.write_text(
        "\n".join(
            [
                f"ops={ops}",
                f"macros={macros}",
                f"queries={queries}",
                f"answers={len(answers)}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"transcript ok: ops={ops} macros={macros} queries={queries}")


if __name__ == "__main__":
    main()
