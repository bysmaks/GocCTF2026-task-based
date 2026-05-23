from flask import request

from common.remote_validation import validate_service_token_with_issuer

from .config import PROMOGEN_URL, SERVICE_NAME


SERVICE_URLS = {
    "promogen": PROMOGEN_URL,
}


def require_service_claims() -> dict:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ValueError("service auth required")
    token = header.split(" ", 1)[1]
    return validate_service_token_with_issuer(token, SERVICE_NAME, SERVICE_URLS)
