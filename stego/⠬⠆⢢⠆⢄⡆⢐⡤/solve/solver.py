#!/usr/bin/env python3
from pathlib import Path
import sys

DOTS = [
    (0, 0, 0x01),
    (0, 1, 0x02),
    (0, 2, 0x04),
    (1, 0, 0x08),
    (1, 1, 0x10),
    (1, 2, 0x20),
    (0, 3, 0x40),
    (1, 3, 0x80),
]


def read_braille(path: str):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    h = len(lines) * 4
    w = max(len(line) for line in lines) * 2
    grid = [[0] * w for _ in range(h)]
    for by, line in enumerate(lines):
        for bx, ch in enumerate(line):
            bits = ord(ch) - 0x2800
            for dx, dy, bit in DOTS:
                if bits & bit:
                    grid[by * 4 + dy][bx * 2 + dx] = 1
    return grid


def step(grid):
    h = len(grid)
    w = len(grid[0])
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            n = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    yy = y + dy
                    xx = x + dx
                    if 0 <= yy < h and 0 <= xx < w:
                        n += grid[yy][xx]
            out[y][x] = 1 if n == 3 or (grid[y][x] and n == 2) else 0
    return out


def write_braille(grid, path: str):
    h = len(grid)
    w = len(grid[0])
    lines = []
    for by in range(0, h, 4):
        chars = []
        for bx in range(0, w, 2):
            bits = 0
            for dx, dy, bit in DOTS:
                if grid[by + dy][bx + dx]:
                    bits |= bit
            chars.append(chr(0x2800 + bits))
        lines.append("".join(chars))
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "state.txt"
    dst = sys.argv[2] if len(sys.argv) > 2 else "out.txt"
    grid = read_braille(src)
    grid = step(step(grid))
    write_braille(grid, dst)


if __name__ == "__main__":
    main()
