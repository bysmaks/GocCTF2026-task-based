from __future__ import annotations

import time

import jwt


def mint_service_token(issuer: str, audience: str, secret: str, ttl_sec: int = 300) -> str:
    now = int(time.time())
    payload = {
        "iss": issuer,
        "sub": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + ttl_sec,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def validate_own_token(token: str, issuer: str, expected_aud: str, secret: str) -> dict:
    return jwt.decode(
        token,
        secret,
        algorithms=["HS256"],
        audience=expected_aud,
        issuer=issuer,
    )


def unverified_claims(token: str) -> dict:
    return jwt.decode(token, options={"verify_signature": False})
