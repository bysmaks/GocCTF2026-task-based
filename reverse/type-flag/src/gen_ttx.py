from __future__ import annotations

import string
from io import StringIO
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables._g_l_y_f import Glyph

FLAG = "goctf{ju5t_typ3_the_fl4g_l0l}"
PASSPHRASE = "six seven brainrot cow"
KEY = 100
UNITS_PER_EM = 1000

# 3x5 pixel patterns for characters used in FLAG
PIXEL_FONT: dict[str, list[str]] = {
    "0": ["111", "101", "101", "101", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "c": ["111", "100", "100", "100", "111"],
    "e": ["111", "100", "111", "100", "111"],
    "f": ["111", "100", "111", "100", "100"],
    "g": ["111", "100", "101", "101", "111"],
    "h": ["101", "101", "111", "101", "101"],
    "j": ["001", "001", "001", "101", "111"],
    "l": ["100", "100", "100", "100", "111"],
    "o": ["111", "101", "101", "101", "111"],
    "p": ["111", "101", "111", "100", "100"],
    "t": ["111", "010", "010", "010", "010"],
    "u": ["101", "101", "101", "101", "111"],
    "y": ["101", "101", "111", "001", "111"],
    "{": ["011", "010", "110", "010", "011"],
    "}": ["110", "010", "011", "010", "110"],
    "_": ["000", "000", "000", "000", "111"],
}


def build_box_glyph(width: int = 520, height: int = 680) -> Glyph:
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    pen.lineTo((width, 0))
    pen.lineTo((width, height))
    pen.lineTo((0, height))
    pen.closePath()
    return pen.glyph()


def build_pixel_glyph(text: str, pixel: int = 52, gap: int = 10, char_gap: int = 18) -> tuple[Glyph, int]:
    pen = TTGlyphPen(None)
    x_cursor = 0
    for ch in text:
        pattern = PIXEL_FONT[ch]
        for row, line in enumerate(pattern):
            for col, bit in enumerate(line):
                if bit != "1":
                    continue
                x0 = x_cursor + col * (pixel + gap)
                y0 = (len(pattern) - 1 - row) * (pixel + gap)
                x1 = x0 + pixel
                y1 = y0 + pixel
                pen.moveTo((x0, y0))
                pen.lineTo((x1, y0))
                pen.lineTo((x1, y1))
                pen.lineTo((x0, y1))
                pen.closePath()
        x_cursor += 3 * (pixel + gap) + char_gap
    return pen.glyph(), x_cursor


def contour_point_groups(glyph: Glyph) -> list[list[int]]:
    if glyph.coordinates is None or glyph.endPtsOfContours is None:
        return []
    groups: list[list[int]] = []
    start = 0
    for end in glyph.endPtsOfContours:
        groups.append(list(range(start, end + 1)))
        start = end + 1
    return groups


def scramble_glyph_contours(glyph: Glyph, key: int) -> Glyph:
    if glyph.coordinates is None:
        return glyph
    groups = contour_point_groups(glyph)
    for contour_index, points in enumerate(groups):
        for idx in points:
            x, y = glyph.coordinates[idx]
            if contour_index % 2 == 0:
                glyph.coordinates[idx] = (x + key, y - key)
            else:
                glyph.coordinates[idx] = (x - key, y + key)
    return glyph


def _push_values(values: list[int]) -> list[str]:
    if not values:
        return []
    lines: list[str] = []
    for i in range(0, len(values), 8):
        chunk = values[i : i + 8]
        if any(v < 0 or v > 255 for v in chunk):
            lines.append("PUSHW[ ] " + " ".join(str(v) for v in chunk))
        else:
            lines.append("PUSHB[ ] " + " ".join(str(v) for v in chunk))
    return lines


def build_font(out_ttx: Path) -> None:
    letters = sorted(set(PASSPHRASE.replace(" ", "")) | set(string.ascii_lowercase) | set(string.ascii_uppercase))
    glyph_order = [".notdef", "space"] + letters + ["flag"]

    fb = FontBuilder(UNITS_PER_EM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)

    glyphs: dict[str, Glyph] = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph()}
    for letter in letters:
        glyphs[letter] = build_box_glyph()

    flag_glyph, flag_width = build_pixel_glyph(FLAG)
    scramble_glyph_contours(flag_glyph, KEY)
    glyphs["flag"] = flag_glyph

    fb.setupGlyf(glyphs)

    adv = {".notdef": 600, "space": 300}
    lsb = {".notdef": 40, "space": 0}
    for letter in letters:
        adv[letter] = 600
        lsb[letter] = 40
    adv["flag"] = flag_width
    lsb["flag"] = 0

    fb.setupHorizontalMetrics({g: (adv[g], lsb[g]) for g in glyph_order})
    fb.setupHorizontalHeader(ascent=820, descent=-180)
    fb.setupMaxp()

    cmap = {0x20: "space"}
    for letter in letters:
        cmap[ord(letter)] = letter
    fb.setupCharacterMap(cmap)

    fb.setupOS2(
        sTypoAscender=820,
        sTypoDescender=-180,
        usWinAscent=820,
        usWinDescent=180,
    )
    fb.setupPost()
    fb.setupNameTable(
        {
            "familyName": "Type Flag",
            "styleName": "Regular",
            "uniqueFontIdentifier": "Type Flag Regular",
            "fullName": "Type Flag Regular",
            "psName": "TypeFlag-Regular",
        }
    )

    font = fb.font

    gasp = newTable("gasp")
    gasp.gaspRange = {65535: 0x0F}
    font["gasp"] = gasp

    cvt = newTable("cvt ")
    cvt.values = [0, KEY]
    font["cvt "] = cvt

    contour_groups = contour_point_groups(flag_glyph)
    even_points = [p for i, g in enumerate(contour_groups) if i % 2 == 0 for p in g]
    odd_points = [p for i, g in enumerate(contour_groups) if i % 2 == 1 for p in g]

    def rcvt(negate: bool = False) -> list[str]:
        lines = ["PUSHB[ ] 0", "RCVT[ ]"]
        if negate:
            lines.extend(["PUSHB[ ] 0", "SWAP[ ]", "SUB[ ]"])
        return lines

    def append_shpix(points: list[int], negate: bool) -> None:
        program_lines.append(
            f"PUSHW[ ] {len(points)}" if len(points) > 255 else f"PUSHB[ ] {len(points)}"
        )
        program_lines.append("SLOOP[ ]")
        program_lines.extend(_push_values(points))
        program_lines.extend(rcvt(negate=negate))
        program_lines.append("SHPIX[ ]")

    program_lines: list[str] = []

    # X axis: even -key, odd +key
    # SVTCA[1] => X axis, SVTCA[0] => Y axis.
    program_lines.append("SVTCA[1]")
    append_shpix(even_points, negate=True)
    append_shpix(odd_points, negate=False)

    # Y axis: even +key, odd -key
    program_lines.append("SVTCA[0]")
    append_shpix(even_points, negate=False)
    append_shpix(odd_points, negate=True)

    gprog = ttProgram.Program()
    gprog.fromAssembly(program_lines)
    font["glyf"]["flag"].program = gprog

    maxp = font["maxp"]
    maxp.maxStackElements = max(maxp.maxStackElements, max(len(even_points), len(odd_points)) + 16)
    maxp.maxSizeOfInstructions = max(maxp.maxSizeOfInstructions, len(gprog.getBytecode()))

    seq = []
    seq_nospace = []
    for ch in PASSPHRASE:
        if ch == " ":
            seq.append("space")
        else:
            seq.append(ch)
            seq_nospace.append(ch)

    fea = (
        "feature liga { sub "
        + " ".join(seq)
        + " by flag; sub "
        + " ".join(seq_nospace)
        + " by flag; } liga;"
    )
    addOpenTypeFeatures(font, StringIO(fea))

    out_ttx.parent.mkdir(parents=True, exist_ok=True)
    font.saveXML(str(out_ttx))


def main() -> None:
    build_font(Path(__file__).with_name("type-flag.ttx"))


if __name__ == "__main__":
    main()
