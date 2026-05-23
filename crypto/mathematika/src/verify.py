#!/usr/bin/env python3
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task_data import build_banner, self_check


def main() -> None:
    report = self_check()
    print(json.dumps(report, indent=2, sort_keys=True))
    sample_path = ROOT / "public" / "sample.json"
    sample_path.write_text(json.dumps(build_banner(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(sample_path)


if __name__ == "__main__":
    main()
