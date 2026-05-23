from __future__ import annotations

from flask import jsonify, request

from .jwt_tokens import validate_own_token


def register_token_validation_route(app, service_name: str, jwt_secret: str) -> None:
    @app.post("/validate-token")
    def validate_token():
        data = request.get_json(silent=True) or {}
        token = (data.get("token") or "").strip()
        expected_aud = (data.get("expected_aud") or "").strip()
        if not token or not expected_aud:
            return jsonify({"valid": False, "error": "token and expected_aud are required"}), 400

        try:
            claims = validate_own_token(token, service_name, expected_aud, jwt_secret)
        except Exception:
            return jsonify({"valid": False}), 403
        return jsonify({"valid": True, "claims": claims})
