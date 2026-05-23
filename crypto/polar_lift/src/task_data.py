#!/usr/bin/env python3
import json
import os
from hashlib import shake_256
from pathlib import Path


FIELD_PRIME = 730750818665451459112596905638433048232067471723
CURVE_A = 425706413842211054102700238164133538302169176474
CURVE_B = 203362936548826936673264444982866339953265530166

BASE_POINT = (
    244019106552899928292442047704797606056107310302,
    51430193471846210687511959333944663447986251412,
)
LONG_TERM_SECRET = 621992180044411127196295793817149800725903720782
EPHEMERAL_SECRET = 449386022374774805234242602682028270625197983608

POLAR_POINT = (
    30900428291194803390117172016520330071088152043,
    91562960370941191890398399284400628076734838268,
)

CONIC = {
    "xx": 0,
    "xy": 0,
    "yy": 1,
    "x": FIELD_PRIME - 1,
    "y": 0,
    "c": 0,
}

POINT_A = (
    474870885629533437303646720561316665458206851351,
    638443168435111407973107575689068056742667694953,
)
POINT_B = (
    673352072868140607140393204263922688937342923822,
    660797450883303855996881773557318418612611857850,
)
POINT_C = (
    460481544191984875675813379665730143070920606994,
    88573764508841729703118227954327487809297266928,
)
POINT_D = (
    346894546788449097620124102990297300094733967711,
    708673507624754812146293168508990508151601665626,
)

PUBLIC_POINT = (
    564315832702977954361999711626551505257323309982,
    429297765180009964787592911361583852589328745145,
)
EPHEMERAL_POINT = (
    75382716077892944537956123765095799451874954477,
    62475517024764351027808539940697690357659140551,
)

FLAG_PATH_DEFAULT = Path(os.environ.get("FLAG_PATH", "/flag.txt"))
SAMPLE_FLAG = b"goctf{geomtriya_blin_demo_instance}"


def inv(value: int) -> int:
    return pow(value % FIELD_PRIME, -1, FIELD_PRIME)


def add_points(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P

    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % FIELD_PRIME == 0:
        return None

    if P == Q:
        slope = ((3 * x1 * x1 + CURVE_A) * inv(2 * y1)) % FIELD_PRIME
    else:
        slope = ((y2 - y1) * inv(x2 - x1)) % FIELD_PRIME

    x3 = (slope * slope - x1 - x2) % FIELD_PRIME
    y3 = (slope * (x1 - x3) - y1) % FIELD_PRIME
    return (x3, y3)


def mul_point(scalar: int, point):
    result = None
    addend = point
    scalar %= FIELD_PRIME

    while scalar:
        if scalar & 1:
            result = add_points(result, addend)
        addend = add_points(addend, addend)
        scalar >>= 1

    return result


def line_through(P, Q):
    x1, y1 = P
    x2, y2 = Q
    return (
        (y1 - y2) % FIELD_PRIME,
        (x2 - x1) % FIELD_PRIME,
        (x1 * y2 - x2 * y1) % FIELD_PRIME,
    )


def intersect_lines(L1, L2):
    a1, b1, c1 = L1
    a2, b2, c2 = L2
    x = (b1 * c2 - c1 * b2) % FIELD_PRIME
    y = (c1 * a2 - a1 * c2) % FIELD_PRIME
    z = (a1 * b2 - b1 * a2) % FIELD_PRIME
    if z == 0:
        raise ValueError("parallel lines in task geometry")
    z_inv = inv(z)
    return ((x * z_inv) % FIELD_PRIME, (y * z_inv) % FIELD_PRIME)


def point_on_curve(P) -> bool:
    x, y = P
    left = (y * y) % FIELD_PRIME
    right = (x * x * x + CURVE_A * x + CURVE_B) % FIELD_PRIME
    return left == right


def point_on_conic(P) -> bool:
    x, y = P
    value = (
        CONIC["xx"] * x * x
        + CONIC["xy"] * x * y
        + CONIC["yy"] * y * y
        + CONIC["x"] * x
        + CONIC["y"] * y
        + CONIC["c"]
    ) % FIELD_PRIME
    return value == 0


def tangent_slope_at_base() -> int:
    xg, yg = BASE_POINT
    return ((3 * xg * xg + CURVE_A) * inv(2 * yg)) % FIELD_PRIME


def bytes_from_int(value: int) -> bytes:
    if value == 0:
        return b"\x00"
    return value.to_bytes((value.bit_length() + 7) // 8, "big")


def xor_bytes(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def shared_secret_x() -> int:
    return mul_point(LONG_TERM_SECRET, EPHEMERAL_POINT)[0]


def encrypt_flag(flag: bytes) -> str:
    stream = shake_256(bytes_from_int(shared_secret_x())).digest(len(flag))
    return xor_bytes(flag, stream).hex()


def point_to_json(P):
    x, y = P
    return {"x": str(x), "y": str(y)}


def conic_to_json():
    return {key: str(value) for key, value in CONIC.items()}


def build_challenge(flag: bytes):
    return {
        "p": str(FIELD_PRIME),
        "conic": conic_to_json(),
        "A": point_to_json(POINT_A),
        "B": point_to_json(POINT_B),
        "C": point_to_json(POINT_C),
        "D": point_to_json(POINT_D),
        "G": point_to_json(BASE_POINT),
        "Q": point_to_json(PUBLIC_POINT),
        "R": point_to_json(EPHEMERAL_POINT),
        "ct": encrypt_flag(flag),
    }


def read_flag(path: Path) -> bytes:
    data = path.read_bytes().strip()
    if not data:
        raise ValueError(f"empty flag file: {path}")
    return data


def reconstruct_curve_from_geometry():
    X = intersect_lines(line_through(POINT_A, POINT_C), line_through(POINT_B, POINT_D))
    Y = intersect_lines(line_through(POINT_A, POINT_D), line_through(POINT_B, POINT_C))
    polar = line_through(X, Y)
    slope = (-polar[0] * inv(polar[1])) % FIELD_PRIME

    xg, yg = BASE_POINT
    recovered_a = (2 * yg * slope - 3 * xg * xg) % FIELD_PRIME
    recovered_b = (yg * yg - xg * xg * xg - recovered_a * xg) % FIELD_PRIME
    return {
        "slope": slope,
        "a": recovered_a,
        "b": recovered_b,
        "X": X,
        "Y": Y,
    }


def self_check():
    if not point_on_curve(BASE_POINT):
        raise ValueError("base point is not on the hidden curve")
    if not point_on_curve(PUBLIC_POINT):
        raise ValueError("public point is not on the hidden curve")
    if not point_on_curve(EPHEMERAL_POINT):
        raise ValueError("ephemeral point is not on the hidden curve")
    for point in (POINT_A, POINT_B, POINT_C, POINT_D):
        if not point_on_conic(point):
            raise ValueError("geometry point is not on the conic")

    recovered = reconstruct_curve_from_geometry()
    if recovered["slope"] != tangent_slope_at_base():
        raise ValueError("geometry did not recover the tangent slope")
    if recovered["a"] != CURVE_A or recovered["b"] != CURVE_B:
        raise ValueError("geometry did not recover the hidden curve")

    if mul_point(FIELD_PRIME, BASE_POINT) is not None:
        raise ValueError("curve is not anomalous for the chosen base point")
    if mul_point(LONG_TERM_SECRET, BASE_POINT) != PUBLIC_POINT:
        raise ValueError("public point mismatch")
    if mul_point(EPHEMERAL_SECRET, BASE_POINT) != EPHEMERAL_POINT:
        raise ValueError("ephemeral point mismatch")
    if mul_point(LONG_TERM_SECRET, EPHEMERAL_POINT) != mul_point(EPHEMERAL_SECRET, PUBLIC_POINT):
        raise ValueError("ECDH shared secret mismatch")

    demo = build_challenge(SAMPLE_FLAG)
    json.dumps(demo)
    return {
        "shared_x": shared_secret_x(),
        "tangent_slope": tangent_slope_at_base(),
        "sample_ct": demo["ct"],
    }
