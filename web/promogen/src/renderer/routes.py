import requests
from flask import jsonify, request

from .auth import require_service_claims
from .fetcher import fetch_following_redirects
from .rendering import compose_banner, ensure_svg


def register_routes(app) -> None:
    @app.post("/api/render")
    def render_api():
        try:
            require_service_claims()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 403

        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "Untitled launch").strip()
        price = (data.get("price") or "$0").strip()
        background_url = (data.get("background_url") or "").strip()
        logo_url = (data.get("logo_url") or "").strip()
        if not background_url:
            return jsonify({"error": "background_url is required"}), 400

        try:
            bg_bytes, bg_type = fetch_following_redirects(background_url)
            background_svg = ensure_svg(bg_bytes, bg_type)
            logo_svg = None
            if logo_url:
                logo_bytes, logo_type = fetch_following_redirects(logo_url)
                logo_svg = ensure_svg(logo_bytes, logo_type)
            svg = compose_banner(title, price, background_svg, logo_svg)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except requests.RequestException:
            return jsonify({"error": "failed to fetch remote asset"}), 502

        return jsonify({"ok": True, "svg": svg})
