#!/usr/bin/env sage
import json
from hashlib import sha256
from pathlib import Path


P = 730750818665451459112596905638433048232067471723
WEAK_A = 425706413842211054102700238164133538302169176474
WEAK_B = 203362936548826936673264444982866339953265530166
STRONG_A = 45720748381794239940228391840707027342
STRONG_B = 32271483334849567083368426806587272013


def deterministic_scalar(label):
    return int.from_bytes(sha256(label.encode()).digest(), "big") % P


def main():
    field = GF(P)
    weak = EllipticCurve(field, [field(WEAK_A), field(WEAK_B)])
    strong = EllipticCurve(field, [field(STRONG_A), field(STRONG_B)])

    generator_weak = weak(
        field(244019106552899928292442047704797606056107310302),
        field(51430193471846210687511959333944663447986251412),
    )
    generator_strong = strong(
        field(426456561530196781427496729103751350722175957707),
        field(478664756579674554094797651768580884435084457409),
    )
    base_strong = strong(
        field(725849342746764269153289032680752372672394492644),
        field(410808736642524530132038571915500081211785573718),
    )
    target_strong = strong(
        field(534893543692989305293840720726029526959138493138),
        field(309177845893284493717794456335785053095835993260),
    )
    filler_strong = strong(
        field(55250935673226059831496679425693815284807228998),
        field(245338822757068285553919899497113606603650686561),
    )

    witness = deterministic_scalar("shadow-prym-witness")
    nonce = deterministic_scalar("shadow-prym-rnonce")
    target_weak = witness * generator_weak
    commitment_weak = nonce * generator_weak

    def surface_point(left, right):
        return {
            "u": str(int(left[0] + right[0])),
            "v": str(int(left[0] - right[0])),
            "w": str(int(left[1] * right[1])),
        }

    output = {
        "p": str(P),
        "generator": surface_point(generator_weak, generator_strong),
        "base_statement": surface_point(target_weak, base_strong),
        "target_statement": surface_point(target_weak, target_strong),
        "example_commitment": surface_point(commitment_weak, filler_strong),
        "example_challenge": "31337",
        "example_response": str((nonce + 31337 * witness) % P),
    }

    out_path = Path(__file__).resolve().parents[1] / "public" / "sample_from_sage.json"
    out_path.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(out_path)


if __name__ == "__main__":
    main()
