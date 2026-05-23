#!/usr/bin/env python3
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TRANSCRIPT_PATH = ROOT / "transcript.txt"
ANSWERS_PATH = ROOT / "answers.txt"
META_PATH = ROOT / "meta.txt"
FLAG_PATH_DEFAULT = Path(os.environ.get("FLAG_PATH", "/flag.txt"))


def load_answers(path: Path) -> list[bytes]:
    return [line.strip().upper() for line in path.read_bytes().splitlines()]


def read_flag(path: Path) -> bytes:
    data = path.read_bytes().strip()
    if not data:
        raise ValueError(f"empty flag file: {path}")
    return data
