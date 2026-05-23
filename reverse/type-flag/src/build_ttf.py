from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.ttx import main as ttx_main


def build_ttf(ttx_path: Path, out_path: Path) -> None:
    if not ttx_path.exists():
        raise FileNotFoundError(f"Missing TTX: {ttx_path}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    ttx_main(["-o", str(out_path), str(ttx_path)])


def main() -> None:
    parser = argparse.ArgumentParser(description="Build type-flag TTF from TTX")
    parser.add_argument(
        "--ttx",
        default=Path(__file__).with_name("type-flag.ttx"),
        type=Path,
        help="Path to input TTX",
    )
    parser.add_argument(
        "--out",
        default=Path(__file__).parents[1] / "public" / "type-flag.ttf",
        type=Path,
        help="Path to output TTF",
    )
    args = parser.parse_args()

    build_ttf(args.ttx, args.out)


if __name__ == "__main__":
    main()
