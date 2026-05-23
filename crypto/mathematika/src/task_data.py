#!/usr/bin/env python3
import json
import os
from pathlib import Path


PRIME = 730750818665451459112596905638433048232067471723
ORDER = PRIME
INV2 = pow(2, -1, PRIME)

WEAK_A = 425706413842211054102700238164133538302169176474
WEAK_B = 203362936548826936673264444982866339953265530166
STRONG_A = 45720748381794239940228391840707027342
STRONG_B = 32271483334849567083368426806587272013

SURFACE_COEFFS = {
    "0,0": 473157765764913837041154502339856035033278133901,
    "0,1": 119306256019232293189731742721258292828424702424,
    "0,2": 329447957241672489690111384428918243390025777603,
    "0,3": 248611189934974865499921979876975153943690519627,
    "0,4": 338768758464729991901017547937693903482103973123,
    "0,6": 34253944624943037145902979951801549135878162737,
    "1,0": 267083323331574139917431862226607226969759304309,
    "1,2": 532980362883819069448415820548858692679986970644,
    "1,3": 418588711057287017771411702597204667423716504503,
    "2,0": 401302861423778969422485521209514804842041694120,
    "2,1": 15082751139473137387169033992492413599004087158,
    "2,4": 627988984790622347674887965783028400824432983512,
    "3,0": 664827333404907329224536543941908263048040638030,
    "3,1": 312162107608164441341185203041228380808350967220,
    "4,0": 391982060200721467211579357700739144749963498600,
    "4,2": 102761833874829111437708939855404647407634488211,
    "6,0": 696496874040508421966693925686631499096189308986,
}

GENERATOR_WEAK = (
    244019106552899928292442047704797606056107310302,
    51430193471846210687511959333944663447986251412,
)
GENERATOR_STRONG = (
    426456561530196781427496729103751350722175957707,
    478664756579674554094797651768580884435084457409,
)

BASE_WEAK = (
    38844321782850324653705924606920317413900973881,
    360344724682802339722942583736829183520874132917,
)
BASE_STRONG = (
    725849342746764269153289032680752372672394492644,
    410808736642524530132038571915500081211785573718,
)
TARGET_WEAK = BASE_WEAK
TARGET_STRONG = (
    534893543692989305293840720726029526959138493138,
    309177845893284493717794456335785053095835993260,
)
FILLER_STRONG = (
    55250935673226059831496679425693815284807228998,
    245338822757068285553919899497113606603650686561,
)

WITNESS = 295862446048310900176686805859744640966738126693
EXAMPLE_CHALLENGE = 31337
EXAMPLE_R = 599606395466802958776071105988389282648418804025
EXAMPLE_RESPONSE = 274690984137368574980967592367687288849013761142

FLAG_PATH_DEFAULT = Path(os.environ.get("FLAG_PATH", "/flag.txt"))


def mod(value: int) -> int:
    return value % PRIME


def curve_rhs(x: int, a: int, b: int) -> int:
    return mod(x * x * x + a * x + b)


def sqrt_mod(rhs: int) -> int:
    return pow(rhs % PRIME, (PRIME + 1) // 4, PRIME)


def canonical_lift_x(x: int, a: int, b: int) -> tuple[int, int]:
    y = sqrt_mod(curve_rhs(x, a, b))
    other = mod(-y)
    if other < y:
        y = other
    if mod(y * y) != curve_rhs(x, a, b):
        raise ValueError("x does not lift to a point on the curve")
    return mod(x), y


def add_points(point_a, point_b, a: int):
    if point_a is None:
        return point_b
    if point_b is None:
        return point_a

    x1, y1 = point_a
    x2, y2 = point_b
    if x1 == x2 and mod(y1 + y2) == 0:
        return None

    if point_a == point_b:
        slope = mod((3 * x1 * x1 + a) * pow(mod(2 * y1), -1, PRIME))
    else:
        slope = mod((y2 - y1) * pow(mod(x2 - x1), -1, PRIME))

    x3 = mod(slope * slope - x1 - x2)
    y3 = mod(slope * (x1 - x3) - y1)
    return x3, y3


def mul_point(scalar: int, point, a: int):
    result = None
    addend = point
    scalar %= ORDER

    while scalar:
        if scalar & 1:
            result = add_points(result, addend, a)
        addend = add_points(addend, addend, a)
        scalar >>= 1

    return result


def to_surface(point_left, point_right) -> dict[str, str]:
    x1, y1 = point_left
    x2, y2 = point_right
    return {
        "u": str(mod(x1 + x2)),
        "v": str(mod(x1 - x2)),
        "w": str(mod(y1 * y2)),
    }


def split_surface(point: dict[str, int]) -> tuple[int, int]:
    x1 = mod((point["u"] + point["v"]) * INV2)
    x2 = mod((point["u"] - point["v"]) * INV2)
    return x1, x2


def strong_y_from_surface(point: dict[str, int], weak_y: int) -> int:
    return mod(point["w"] * pow(weak_y, -1, PRIME))


def left_factor_value(x: int) -> int:
    return curve_rhs(x, WEAK_A, WEAK_B)


def right_factor_value(x: int) -> int:
    return curve_rhs(x, STRONG_A, STRONG_B)


def surface_membership(point: dict[str, int]) -> bool:
    x1, x2 = split_surface(point)
    return mod(point["w"] * point["w"]) == mod(left_factor_value(x1) * right_factor_value(x2))


def evaluate_surface_polynomial(u: int, v: int) -> int:
    total = 0
    for key, coeff in SURFACE_COEFFS.items():
        i_str, j_str = key.split(",")
        i = int(i_str)
        j = int(j_str)
        total = mod(total + coeff * pow(u, i, PRIME) * pow(v, j, PRIME))
    return total


def parse_surface_point(obj) -> dict[str, int]:
    return {
        "u": mod(int(str(obj["u"]))),
        "v": mod(int(str(obj["v"]))),
        "w": mod(int(str(obj["w"]))),
    }


def parse_commitment(obj) -> dict[str, int]:
    if "commitment" not in obj:
        raise ValueError("missing commitment field")
    return parse_surface_point(obj["commitment"])


def read_flag(path: Path) -> bytes:
    data = path.read_bytes().strip()
    if not data:
        raise ValueError(f"empty flag file: {path}")
    return data


def build_banner() -> dict:
    return {
        "p": str(PRIME),
        "surface": {
            "mix_matrix": [["1", "1"], ["1", str(PRIME - 1)]],
            "left_factor": ["1", "0", str(WEAK_A), str(WEAK_B)],
            "right_factor": ["1", "0", str(STRONG_A), str(STRONG_B)],
            "sextic_coeffs": {key: str(value) for key, value in SURFACE_COEFFS.items()},
            "equation": "w^2 = f((u+v)/2) * g((u-v)/2)",
        },
        "generator": to_surface(GENERATOR_WEAK, GENERATOR_STRONG),
        "base_statement": to_surface(BASE_WEAK, BASE_STRONG),
        "target_statement": to_surface(TARGET_WEAK, TARGET_STRONG),
        "example_proof": {
            "statement": "base_statement",
            "commitment": to_surface(
                mul_point(EXAMPLE_R, GENERATOR_WEAK, WEAK_A),
                FILLER_STRONG,
            ),
            "challenge": str(EXAMPLE_CHALLENGE),
            "response": str(EXAMPLE_RESPONSE),
        },
    }


def verify_target_proof(commitment: dict[str, int], challenge: int, response: int) -> bool:
    if not surface_membership(commitment):
        return False

    commit_x, _ = split_surface(commitment)
    left_value = evaluate_surface_polynomial(commitment["u"], commitment["v"])
    if mod(commitment["w"] * commitment["w"]) != left_value:
        return False

    expected = add_points(
        mul_point(response, GENERATOR_WEAK, WEAK_A),
        mul_point(-challenge, TARGET_WEAK, WEAK_A),
        WEAK_A,
    )
    if expected is None:
        return False
    return mod(expected[0]) == commit_x


def self_check() -> dict[str, str]:
    for point, coeffs in [
        (GENERATOR_WEAK, (WEAK_A, WEAK_B)),
        (BASE_WEAK, (WEAK_A, WEAK_B)),
        (TARGET_WEAK, (WEAK_A, WEAK_B)),
        (GENERATOR_STRONG, (STRONG_A, STRONG_B)),
        (BASE_STRONG, (STRONG_A, STRONG_B)),
        (TARGET_STRONG, (STRONG_A, STRONG_B)),
        (FILLER_STRONG, (STRONG_A, STRONG_B)),
    ]:
        if mod(point[1] * point[1]) != curve_rhs(point[0], coeffs[0], coeffs[1]):
            raise ValueError("stored point is not on its curve")

    if mul_point(WITNESS, GENERATOR_WEAK, WEAK_A) != TARGET_WEAK:
        raise ValueError("witness mismatch")
    if mul_point(ORDER, GENERATOR_WEAK, WEAK_A) is not None:
        raise ValueError("weak factor is not anomalous with the stored generator")

    generator_surface = parse_surface_point(to_surface(GENERATOR_WEAK, GENERATOR_STRONG))
    base_surface = parse_surface_point(to_surface(BASE_WEAK, BASE_STRONG))
    target_surface = parse_surface_point(to_surface(TARGET_WEAK, TARGET_STRONG))
    example_surface = parse_surface_point(build_banner()["example_proof"]["commitment"])
    for point in (generator_surface, base_surface, target_surface, example_surface):
        if not surface_membership(point):
            raise ValueError("surface membership failed")

    if not verify_target_proof(example_surface, EXAMPLE_CHALLENGE, EXAMPLE_RESPONSE):
        raise ValueError("example proof should verify against the target projection")

    base_x, _ = split_surface(base_surface)
    target_x, _ = split_surface(target_surface)
    if base_x != target_x:
        raise ValueError("base and target should share the same weak factor")

    return {
        "weak_x": str(base_x),
        "target_projection_collision": str(base_x == target_x),
        "example_proof_target_valid": "true",
    }
