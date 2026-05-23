from flask import request

from common.remote_validation import validate_service_token_with_issuer

from .config import PROMOGEN_URL, RENDERER_URL, SERVICE_NAME


SERVICE_URLS = {
    "promogen": PROMOGEN_URL,
    "renderer": RENDERER_URL,
}


def require_service_claims(expected_issuers: set[str] | None = None) -> dict:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ValueError("service auth required")
    token = header.split(" ", 1)[1]
    claims = validate_service_token_with_issuer(token, SERVICE_NAME, SERVICE_URLS)
    issuer = claims.get("iss", "")
    if expected_issuers is not None and issuer not in expected_issuers:
        raise ValueError("service is not allowed for this resource")
    return claims
