#!/usr/bin/env python3
import argparse
import re
from fractions import Fraction
from math import isqrt
from pathlib import Path


ASSIGNMENT_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([0-9]+)\s*$")


def parse_task(path: Path) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = ASSIGNMENT_RE.match(line)
        if match:
            values[match.group(1)] = int(match.group(2))

    missing = {"n", "e", "c", "alpha", "beta"} - values.keys()
    if missing:
        missing_names = ", ".join(sorted(missing))
        raise ValueError(f"missing values in {path}: {missing_names}")

    return values


def exact_sqrt(value: int, label: str) -> int:
    root = isqrt(value)
    if root * root != value:
        raise ValueError(f"{label} is not a perfect square")
    return root


def exact_sqrt_fraction(value: Fraction, label: str) -> Fraction:
    numerator = exact_sqrt(value.numerator, f"{label} numerator")
    denominator = exact_sqrt(value.denominator, f"{label} denominator")
    return Fraction(numerator, denominator)


def recover_primes(n: int, alpha: int, beta: int) -> tuple[int, int]:
    w = Fraction(13 * alpha - 8 * beta, 5 * beta - 7 * alpha)
    delta = exact_sqrt_fraction(w * w - 4, "w^2 - 4")
    z1 = (w + delta) / 2
    z2 = (w - delta) / 2
    z = z1 if 0 < z1 < 1 else z2
    if not (0 < z < 1):
        raise ValueError("failed to recover the intended ratio")

    a_sq = Fraction(n, 1) / (Fraction(2, 1) + 5 * z + 2 * z * z)
    if a_sq.denominator != 1:
        raise ValueError("A^2 is not integral")
    a = exact_sqrt(a_sq.numerator, "A^2")
    b = z * a
    if b.denominator != 1:
        raise ValueError("B is not integral")
    b_int = b.numerator

    p = a + 2 * b_int
    q = 2 * a + b_int
    if p * q != n:
        raise ValueError("recovered factors do not multiply back to n")

    return p, q


def long_to_bytes(value: int) -> bytes:
    if value == 0:
        return b"\x00"
    size = (value.bit_length() + 7) // 8
    return value.to_bytes(size, "big")


def main() -> None:
    parser = argparse.ArgumentParser(description="Solve the Shortlist RSA task")
    default_path = Path(__file__).resolve().parents[1] / "public" / "task.txt"
    parser.add_argument("task", nargs="?", type=Path, default=default_path)
    args = parser.parse_args()

    params = parse_task(args.task)
    p, q = recover_primes(params["n"], params["alpha"], params["beta"])
    phi = (p - 1) * (q - 1)
    d = pow(params["e"], -1, phi)
    plaintext = long_to_bytes(pow(params["c"], d, params["n"]))

    try:
        print(plaintext.decode("utf-8"))
    except UnicodeDecodeError:
        print(plaintext)


if __name__ == "__main__":
    main()
