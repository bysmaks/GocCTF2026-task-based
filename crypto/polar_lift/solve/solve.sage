#!/usr/bin/env sage
import argparse
import json
import operator
import socket
from hashlib import shake_256
from pathlib import Path


def parse_bigint(value):
    if isinstance(value, str):
        return int(value)
    return int(value)


def parse_point(obj):
    return (parse_bigint(obj["x"]), parse_bigint(obj["y"]))


def line_mod(p, P, Q):
    x1, y1 = P
    x2, y2 = Q
    return (
        (y1 - y2) % p,
        (x2 - x1) % p,
        (x1 * y2 - x2 * y1) % p,
    )


def intersect_mod(p, L1, L2):
    a1, b1, c1 = L1
    a2, b2, c2 = L2
    x = (b1 * c2 - c1 * b2) % p
    y = (c1 * a2 - a1 * c2) % p
    z = (a1 * b2 - b1 * a2) % p
    if z == 0:
        raise ValueError("unexpected point at infinity during intersection")
    z_inv = inverse_mod(z, p)
    return ((x * z_inv) % p, (y * z_inv) % p)


def slope_from_geometry(challenge):
    p = parse_bigint(challenge["p"])
    A = parse_point(challenge["A"])
    B = parse_point(challenge["B"])
    C = parse_point(challenge["C"])
    D = parse_point(challenge["D"])

    X = intersect_mod(p, line_mod(p, A, C), line_mod(p, B, D))
    Y = intersect_mod(p, line_mod(p, A, D), line_mod(p, B, C))
    polar = line_mod(p, X, Y)
    if polar[1] == 0:
        raise ValueError("polar line is vertical, unexpected task data")
    return (-polar[0] * inverse_mod(polar[1], p)) % p


def reconstruct_curve(challenge):
    p = parse_bigint(challenge["p"])
    gx, gy = parse_point(challenge["G"])
    m = slope_from_geometry(challenge)
    a = (2 * gy * m - 3 * gx * gx) % p
    b = (gy * gy - gx * gx * gx - a * gx) % p
    return p, a, b


def bytes_from_int(value):
    if value == 0:
        return b"\\x00"
    return int(value).to_bytes((int(value).bit_length() + 7) // 8, "big")


def read_from_socket(host, port):
    with socket.create_connection((host, port)) as sock:
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    return json.loads(b"".join(chunks).decode("ascii"))


def smart_attack(G, P):
    E = G.curve()
    assert E.trace_of_frobenius() == 1

    F = E.base_ring()
    p = F.characteristic()
    qq = Qp(p, 2)

    lifted = EllipticCurve(qq, [ZZ(a) + p * ZZ.random_element(1, p) for a in E.a_invariants()])

    def lift_point(point):
        px = ZZ(point.xy()[0])
        py = ZZ(point.xy()[1])
        for cand in lifted.lift_x(px, all=True):
            if ZZ(cand.xy()[1]) % p == py:
                return cand
        raise ValueError("could not lift point")

    g1 = p * lift_point(G)
    p1 = p * lift_point(P)
    phi_g = -(g1.xy()[0] / g1.xy()[1])
    phi_p = -(p1.xy()[0] / p1.xy()[1])
    return int(ZZ((phi_p / phi_g).residue()))


def decrypt_flag(challenge):
    p, a, b = reconstruct_curve(challenge)
    field = GF(p)
    E = EllipticCurve(field, [field(a), field(b)])

    Gx, Gy = parse_point(challenge["G"])
    Qx, Qy = parse_point(challenge["Q"])
    Rx, Ry = parse_point(challenge["R"])
    G = E((field(Gx), field(Gy)))
    Q = E((field(Qx), field(Qy)))
    R = E((field(Rx), field(Ry)))

    secret = smart_attack(G, Q)
    shared = secret * R
    shared_x = int(shared.xy()[0])

    ciphertext = bytes.fromhex(challenge["ct"])
    stream = shake_256(bytes_from_int(shared_x)).digest(len(ciphertext))
    plaintext = bytes(operator.xor(a, b) for a, b in zip(ciphertext, stream))
    return plaintext


def main():
    parser = argparse.ArgumentParser(description="Solve the Polar Lift task")
    parser.add_argument("source", nargs="?", help="Path to sample.json or host")
    parser.add_argument("port", nargs="?", type=int, help="Port when source is a host")
    args = parser.parse_args()

    default_path = Path(__file__).resolve().parents[1] / "public" / "sample.json"
    if args.source is None:
        challenge = json.loads(default_path.read_text(encoding="utf-8"))
    elif args.port is None:
        challenge = json.loads(Path(args.source).read_text(encoding="utf-8"))
    else:
        challenge = read_from_socket(args.source, args.port)

    print(decrypt_flag(challenge).decode("utf-8"))


if __name__ == "__main__":
    main()
