#!/usr/bin/env python3
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TRANSCRIPT_PATH = ROOT / "transcript.txt"
ANSWERS_PATH = ROOT / "answers.txt"
META_PATH = ROOT / "meta.txt"


def main() -> None:
    if not TRANSCRIPT_PATH.exists() or not ANSWERS_PATH.exists():
        raise SystemExit("dataset files are missing, run generate.py first")

    first = TRANSCRIPT_PATH.read_text(encoding="utf-8").splitlines()[0]
    n, q, start = map(int, first.split())
    answers = ANSWERS_PATH.read_text(encoding="utf-8").splitlines()
    ask_count = 0
    lines = TRANSCRIPT_PATH.read_text(encoding="utf-8").splitlines()
    for line in lines[n:]:
        if line.startswith("ASK "):
            ask_count += 1

    if ask_count != len(answers):
        raise SystemExit(f"answer count mismatch: {ask_count} != {len(answers)}")

    META_PATH.write_text(
        "\n".join(
            [
                f"n={n}",
                f"q={q}",
                f"start={start}",
                f"answers={len(answers)}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"transcript ok: n={n} q={q} answers={len(answers)}")


if __name__ == "__main__":
    main()
