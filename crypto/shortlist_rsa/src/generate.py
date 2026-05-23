#!/usr/bin/env python3
import argparse
import re
from math import gcd
from pathlib import Path


U = 633351000575390258154581423710085847337
V = 115240349391294630404257544700886865313
A = U * U
B = V * V
P = A + 2 * B
Q = 2 * A + B
ALPHA = P * P + Q * Q
BETA = P * P + P * Q + Q * Q
E = 65537
README_FLAG_RE = re.compile(r"(`)(goctf\{[^`\r\n]+\})(`)")


def task_root() -> Path:
    return Path(__file__).resolve().parents[1]


def long_to_bytes(value: int) -> bytes:
    if value == 0:
        return b"\x00"
    size = (value.bit_length() + 7) // 8
    return value.to_bytes(size, "big")


def bytes_to_long(data: bytes) -> int:
    return int.from_bytes(data, "big")


def ensure_parameters() -> None:
    if P * Q <= 0:
        raise ValueError("invalid RSA parameters")
    if P != A + 2 * B or Q != 2 * A + B:
        raise ValueError("P and Q do not satisfy the intended quadratic-form relation")
    phi = (P - 1) * (Q - 1)
    if gcd(E, phi) != 1:
        raise ValueError("public exponent is not coprime with phi")


def write_task_file(path: Path, n: int, e: int, c: int, alpha: int, beta: int) -> None:
    content = "\n".join(
        [
            "# textbook RSA",
            "# two symmetric sums are public on purpose",
            "",
            f"n = {n}",
            f"e = {e}",
            f"c = {c}",
            f"alpha = {alpha}",
            f"beta = {beta}",
            "",
        ]
    )
    path.write_text(content, encoding="utf-8")


def update_readme_flag(path: Path, flag: str) -> None:
    content = path.read_text(encoding="utf-8")
    updated, count = README_FLAG_RE.subn(rf"\1{flag}\3", content, count=1)
    if count != 1:
        raise ValueError(f"could not update flag in {path}")
    path.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate Shortlist RSA with a chosen flag")
    parser.add_argument("--flag", required=True, help="Flag to embed into the ciphertext and README")
    parser.add_argument(
        "--update-readme",
        action="store_true",
        default=True,
        help="Update the README flag to match the generated ciphertext (default: enabled)",
    )
    parser.add_argument(
        "--no-update-readme",
        dest="update_readme",
        action="store_false",
        help="Leave the README flag unchanged",
    )
    args = parser.parse_args()

    flag = args.flag.strip()
    if not flag:
        raise ValueError("flag must not be empty")
    if not flag.lower().startswith("goctf{") or not flag.endswith("}"):
        raise ValueError("flag must match goctf{...}")

    ensure_parameters()
    n = P * Q
    plaintext = flag.encode("utf-8")
    message = bytes_to_long(plaintext)
    if message >= n:
        raise ValueError("flag is too long for this modulus")

    ciphertext = pow(message, E, n)

    root = task_root()
    write_task_file(root / "public" / "task.txt", n, E, ciphertext, ALPHA, BETA)
    if args.update_readme:
        update_readme_flag(root / "README.md", flag)

    recovered = long_to_bytes(pow(ciphertext, pow(E, -1, (P - 1) * (Q - 1)), n))
    if recovered != plaintext:
        raise ValueError("self-check failed after regeneration")

    print(f"updated public/task.txt with flag: {flag}")
    if args.update_readme:
        print("updated README flag")


if __name__ == "__main__":
    main()
