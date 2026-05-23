#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task_data import SAMPLE_FLAG, build_challenge, self_check


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sample artifacts for the Polar Lift task")
    default_output = ROOT / "public" / "sample.json"
    parser.add_argument("--flag", help="Sample flag to encrypt into the output JSON")
    parser.add_argument("--output", type=Path, default=default_output, help="Output path for the JSON blob")
    args = parser.parse_args()

    self_check()
    flag = args.flag.encode("utf-8") if args.flag else SAMPLE_FLAG
    challenge = build_challenge(flag)
    args.output.write_text(json.dumps(challenge, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
