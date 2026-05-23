from __future__ import annotations

import requests

from .jwt_tokens import unverified_claims


def validate_service_token_with_issuer(
    token: str,
    expected_aud: str,
    service_urls: dict[str, str],
    timeout: float = 3.0,
) -> dict:
    claims = unverified_claims(token)
    issuer = claims.get("iss", "")
    if issuer not in service_urls:
        raise ValueError("unknown token issuer")

    resp = requests.post(
        f"{service_urls[issuer].rstrip('/')}/validate-token",
        json={"token": token, "expected_aud": expected_aud},
        timeout=timeout,
    )
    if resp.status_code != 200:
        raise ValueError("issuer rejected token")

    payload = resp.json()
    if not payload.get("valid"):
        raise ValueError("token is not valid")
    return payload.get("claims", {})
