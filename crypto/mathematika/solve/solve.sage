#!/usr/bin/env sage
import argparse
import json
import operator
import socket
from hashlib import sha256
from pathlib import Path


def recv_line(sock):
    chunks = []
    while True:
        data = sock.recv(1)
        if not data:
            break
        if data == b"\n":
            break
        chunks.append(data)
    return b"".join(chunks).decode("ascii")


def send_json(sock, payload):
    sock.sendall(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n")


def parse_bigint(value):
    return int(str(value))


def parse_surface_point(obj):
    return {
        "u": parse_bigint(obj["u"]),
        "v": parse_bigint(obj["v"]),
        "w": parse_bigint(obj["w"]),
    }


def split_point(p, point):
    inv2 = inverse_mod(2, p)
    x1 = ((point["u"] + point["v"]) * inv2) % p
    x2 = ((point["u"] - point["v"]) * inv2) % p
    return x1, x2


def curve_rhs(x, a, b, p):
    return (x * x * x + a * x + b) % p


def canonical_y(x, a, b, p):
    rhs = curve_rhs(x, a, b, p)
    field = GF(p)
    y = field(rhs).sqrt()
    other = -y
    return int(min(int(y), int(other)))


def surface_point_from_split(x1, y1, x2, y2, p):
    return {
        "u": str((x1 + x2) % p),
        "v": str((x1 - x2) % p),
        "w": str((y1 * y2) % p),
    }


def smart_attack(G, P):
    E = G.curve()
    assert E.trace_of_frobenius() == 1

    field = E.base_ring()
    p = field.characteristic()
    qp = Qp(p, 2)
    lifted = EllipticCurve(qp, [ZZ(a) + p * ZZ.random_element(1, p) for a in E.a_invariants()])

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


def verify_locally(banner, commitment, challenge, response):
    p = parse_bigint(banner["p"])
    weak = banner["surface"]["left_factor"]
    a = parse_bigint(weak[2])
    b = parse_bigint(weak[3])
    generator = parse_surface_point(banner["generator"])
    target = parse_surface_point(banner["target_statement"])

    gx, _ = split_point(p, generator)
    qx, _ = split_point(p, target)
    cx, _ = split_point(p, parse_surface_point(commitment["commitment"]))

    field = GF(p)
    curve = EllipticCurve(field, [field(a), field(b)])
    gy = canonical_y(gx, a, b, p)
    qy = canonical_y(qx, a, b, p)
    G = curve((field(gx), field(gy)))
    Q = curve((field(qx), field(qy)))
    value = Integer(response) * G - Integer(challenge) * Q
    return int(value.xy()[0]) == cx


def solve_banner(banner):
    p = parse_bigint(banner["p"])
    weak = banner["surface"]["left_factor"]
    a = parse_bigint(weak[2])
    b = parse_bigint(weak[3])

    generator = parse_surface_point(banner["generator"])
    target = parse_surface_point(banner["target_statement"])

    gx, sx = split_point(p, generator)
    qx, _ = split_point(p, target)

    gy = canonical_y(gx, a, b, p)
    qy = canonical_y(qx, a, b, p)
    strong_y = (generator["w"] * inverse_mod(gy, p)) % p

    field = GF(p)
    curve = EllipticCurve(field, [field(a), field(b)])
    G = curve((field(gx), field(gy)))
    Q = curve((field(qx), field(qy)))
    witness = smart_attack(G, Q)

    seed = int.from_bytes(sha256(b"shadow-prym-solver-r").digest(), "big") % p
    r = seed or 1
    R = Integer(r) * G
    rx = int(R.xy()[0])
    ry = int(R.xy()[1])

    commitment = {
        "commitment": surface_point_from_split(rx, ry, sx, strong_y, p),
    }

    return {
        "p": p,
        "witness": witness,
        "nonce": r,
        "commitment": commitment,
    }


def read_banner_from_socket(host, port):
    with socket.create_connection((host, port)) as sock:
        banner = json.loads(recv_line(sock))
        solved = solve_banner(banner)
        send_json(sock, solved["commitment"])
        challenge_obj = json.loads(recv_line(sock))
        challenge = parse_bigint(challenge_obj["challenge"])
        response = (solved["nonce"] + challenge * solved["witness"]) % solved["p"]
        send_json(sock, {"response": str(response)})
        result = json.loads(recv_line(sock))
        return banner, challenge, response, result


def main():
    parser = argparse.ArgumentParser(description="Forge a proof for Mathematika")
    parser.add_argument("source", nargs="?", help="Path to sample.json or host")
    parser.add_argument("port", nargs="?", type=int, help="Port when source is a host")
    args = parser.parse_args()

    default_path = Path(__file__).resolve().parents[1] / "public" / "sample.json"
    if args.source is not None and args.port is not None:
        _, _, _, result = read_banner_from_socket(args.source, args.port)
        print(json.dumps(result, indent=2, sort_keys=True))
        return

    banner_path = Path(args.source) if args.source else default_path
    banner = json.loads(banner_path.read_text(encoding="utf-8"))
    solved = solve_banner(banner)
    sample_challenge = parse_bigint(banner["example_proof"]["challenge"])
    response = (solved["nonce"] + sample_challenge * solved["witness"]) % solved["p"]
    ok = verify_locally(banner, solved["commitment"], sample_challenge, response)
    output = {
        "witness": str(solved["witness"]),
        "commitment": solved["commitment"]["commitment"],
        "response": str(response),
        "sample_challenge": str(sample_challenge),
        "local_verification": ok,
    }
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
