from __future__ import annotations

import argparse
from pathlib import Path


ALLOWED = {
    "HELP",
    "STAT",
    "SCAN",
    "RUN",
    "CAL:NEW",
    "CAL:USE",
    "CAL:DEL",
    "CAL:COEFF",
    "MAC:NEW",
}


def lint(path: Path) -> list[str]:
    errors: list[str] = []
    coeff_writes = 0

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        verb = line.split(" ", 1)[0].upper()
        if verb not in ALLOWED:
            errors.append(f"{path}:{lineno}: forbidden verb {verb}")
        if verb == "CAL:COEFF":
            coeff_writes += 1

    if coeff_writes > 4:
        errors.append(f"{path}: too many CAL:COEFF writes for one maintenance cycle ({coeff_writes} > 4)")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()

    errors = lint(args.transcript)
    if errors:
        for error in errors:
            print(error)
        return 1
    print("transcript ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
