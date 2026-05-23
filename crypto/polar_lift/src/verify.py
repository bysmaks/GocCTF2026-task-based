#!/usr/bin/env python3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task_data import self_check


def main() -> None:
    report = self_check()
    for key, value in report.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
