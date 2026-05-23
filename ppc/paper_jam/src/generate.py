#!/usr/bin/env python3
from array import array
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TRANSCRIPT_PATH = ROOT / "transcript.txt"
ANSWERS_PATH = ROOT / "answers.txt"
META_PATH = ROOT / "meta.txt"

DESKS = 16
TRAYS = 16
STAMPS = 8
MOODS = 16
STATE_COUNT = DESKS * TRAYS * STAMPS * MOODS

OPS = [
    "FORWARD",
    "REJECT",
    "STAMP_RED",
    "STAMP_BLUE",
    "ESCALATE",
    "ARCHIVE",
    "LOOPBACK",
    "COUNTERSIGN",
    "PANIC",
    "COFFEE",
]

MACROS = 144
ANCHORS = 24
QUERIES = 12000
SEED = 0x0FF1CEB00C5A11


class XorShift64:
    def __init__(self, seed: int):
        self.state = seed & ((1 << 64) - 1)

    def next(self) -> int:
        x = self.state
        x ^= (x << 7) & ((1 << 64) - 1)
        x ^= x >> 9
        x ^= (x << 8) & ((1 << 64) - 1)
        self.state = x & ((1 << 64) - 1)
        return self.state

    def randint(self, left: int, right: int) -> int:
        return left + self.next() % (right - left + 1)


def rol4(value: int) -> int:
    return ((value << 1) & 0xF) | (value >> 3)


def ror4(value: int) -> int:
    return (value >> 1) | ((value & 1) << 3)


def popcount4(value: int) -> int:
    return (value & 1) + ((value >> 1) & 1) + ((value >> 2) & 1) + ((value >> 3) & 1)


def encode_state(desk: int, tray: int, stamp: int, mood: int) -> int:
    return (((desk * TRAYS + tray) * STAMPS + stamp) * MOODS + mood)


def decode_state(state: int) -> tuple[int, int, int, int]:
    mood = state % MOODS
    state //= MOODS
    stamp = state % STAMPS
    state //= STAMPS
    tray = state % TRAYS
    desk = state // TRAYS
    return desk, tray, stamp, mood


def format_state(state: int) -> str:
    desk, tray, stamp, mood = decode_state(state)
    hex_digits = "0123456789ABCDEF"
    return f"{hex_digits[desk]}{hex_digits[tray]}{hex_digits[stamp]}{hex_digits[mood]}"


def apply_op(name: str, state: int) -> int:
    d, t, s, m = decode_state(state)
    if name == "FORWARD":
        nd = (d + t + 1) & 0xF
        nt = rol4(t ^ m)
        ns = (s + (d & 7) + 1) & 7
        nm = (m + s + 3) & 0xF
    elif name == "REJECT":
        nd = d ^ 0xB
        nt = (t + 5) & 0xF
        ns = s ^ (m & 7)
        nm = ror4(m) ^ (d & 3)
    elif name == "STAMP_RED":
        nd = (d + 3) & 0xF
        nt = t ^ ((s << 1) & 0xF)
        ns = (s + 3) & 7
        nm = m ^ d
    elif name == "STAMP_BLUE":
        nd = rol4(d ^ 0x6)
        nt = (t + m + 1) & 0xF
        ns = s ^ ((t >> 1) & 7)
        nm = (m + 9) & 0xF
    elif name == "ESCALATE":
        nd = t
        nt = (d + m) & 0xF
        ns = (s + popcount4(d & t)) & 7
        nm = rol4(m ^ d)
    elif name == "ARCHIVE":
        nd = (d + 8) & 0xF
        nt = ror4(t ^ 0xC)
        ns = (s + 7) & 7
        nm = (m + t + 2) & 0xF
    elif name == "LOOPBACK":
        nd = m
        nt = d
        ns = (s + 2) & 7
        nm = t
    elif name == "COUNTERSIGN":
        nd = d ^ t
        nt = t ^ m
        ns = (s + ((d ^ m) & 7)) & 7
        nm = (m + d + 4) & 0xF
    elif name == "PANIC":
        nd = rol4((d + s) & 0xF)
        nt = rol4((t + d) & 0xF)
        ns = s ^ 7
        nm = m ^ 0xF
    elif name == "COFFEE":
        nd = (d + 1) & 0xF
        nt = (t + 2) & 0xF
        ns = (s + (m & 1)) & 7
        nm = rol4((m + 1) & 0xF)
    else:
        raise ValueError(name)

    return encode_state(nd, nt, ns, nm)


def make_identity() -> array:
    return array("H", range(STATE_COUNT))


def compose(after: array, before: array) -> array:
    return array("H", (after[state] for state in before))


def get_power(cache: dict[int, list[array]], macro_id: int, base: array, exponent: int) -> array:
    if exponent == 0:
        return make_identity()
    powers = cache.setdefault(macro_id, [base])
    need_bits = exponent.bit_length()
    while len(powers) < need_bits:
        powers.append(compose(powers[-1], powers[-1]))

    result = make_identity()
    bit = 0
    value = exponent
    while value:
        if value & 1:
            result = compose(powers[bit], result)
        value >>= 1
        bit += 1
    return result


def pick_large_repeat(rng: XorShift64) -> int:
    base = 1 << rng.randint(25, 39)
    offset = rng.next() % 1_000_003
    return base + offset + 17


def build_macros(rng: XorShift64) -> list[list[tuple]]:
    definitions: list[list[tuple]] = []
    for index in range(MACROS):
        if index < ANCHORS:
            length = rng.randint(3, 5)
            commands = [("DO", OPS[rng.randint(0, len(OPS) - 1)]) for _ in range(length)]
            definitions.append(commands)
            continue

        length = rng.randint(4, 7)
        commands = []
        for _ in range(length):
            mode = rng.randint(0, 99)
            if mode < 28:
                commands.append(("DO", OPS[rng.randint(0, len(OPS) - 1)]))
            elif mode < 62:
                left = max(0, index - 24)
                ref = rng.randint(left, index - 1)
                commands.append(("USE", ref))
            else:
                ref = rng.randint(0, ANCHORS - 1)
                commands.append(("REP", pick_large_repeat(rng), ref))
        definitions.append(commands)
    return definitions


def compile_macros(definitions: list[list[tuple]]) -> list[array]:
    primitives = {name: array("H", (apply_op(name, state) for state in range(STATE_COUNT))) for name in OPS}
    transforms: list[array] = []
    power_cache: dict[int, list[array]] = {}

    for macro_id, commands in enumerate(definitions):
        current = make_identity()
        for command in commands:
            if command[0] == "DO":
                current = compose(primitives[command[1]], current)
            elif command[0] == "USE":
                current = compose(transforms[command[1]], current)
            else:
                repeated = get_power(power_cache, command[2], transforms[command[2]], command[1])
                current = compose(repeated, current)
        transforms.append(current)
    return transforms


def choose_query_states(rng: XorShift64) -> list[int]:
    states = list(range(STATE_COUNT))
    for i in range(QUERIES):
        j = rng.randint(i, STATE_COUNT - 1)
        states[i], states[j] = states[j], states[i]
    return states[:QUERIES]


def build_transcript(definitions: list[list[tuple]], query_states: list[int], query_macros: list[int]) -> str:
    lines = [f"{len(OPS)} {MACROS} {QUERIES}"]
    lines.extend(OPS)
    for macro_id, commands in enumerate(definitions):
        lines.append(f"MAC {macro_id} {len(commands)}")
        for command in commands:
            if command[0] == "DO":
                lines.append(f"DO {command[1]}")
            elif command[0] == "USE":
                lines.append(f"USE {command[1]}")
            else:
                lines.append(f"REP {command[1]} {command[2]}")
    for state, macro_id in zip(query_states, query_macros):
        lines.append(f"ASK {format_state(state)} {macro_id}")
    return "\n".join(lines) + "\n"


def main() -> None:
    rng = XorShift64(SEED)
    definitions = build_macros(rng)
    transforms = compile_macros(definitions)
    query_states = choose_query_states(rng)
    query_macros = [rng.randint(ANCHORS, MACROS - 1) for _ in range(QUERIES)]

    transcript = build_transcript(definitions, query_states, query_macros)
    answers = "\n".join(format_state(transforms[macro_id][state]) for state, macro_id in zip(query_states, query_macros)) + "\n"
    meta = "\n".join(
        [
            f"state_count={STATE_COUNT}",
            f"macros={MACROS}",
            f"queries={QUERIES}",
            f"anchors={ANCHORS}",
            "",
        ]
    )

    TRANSCRIPT_PATH.write_text(transcript, encoding="utf-8")
    ANSWERS_PATH.write_text(answers, encoding="utf-8")
    META_PATH.write_text(meta, encoding="utf-8")
    print(TRANSCRIPT_PATH)
    print(ANSWERS_PATH)
    print(META_PATH)


if __name__ == "__main__":
    main()
