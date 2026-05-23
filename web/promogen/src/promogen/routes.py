import html
import secrets

import requests
from flask import Response, current_app, jsonify, request

from .preview_client import preview_remote
from .render_store import render_store
from .renderer_client import render_banner as call_renderer
from .url_validation import validate_user_url


def register_routes(app) -> None:
    @app.get("/")
    def promogen_index() -> str:
        return current_app.send_static_file("index.html")

    @app.post("/api/preview-asset")
    def preview_asset():
        data = request.get_json(silent=True) or {}
        try:
            url = validate_user_url(data.get("url", ""), request.host)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        try:
            content, content_type = preview_remote(url)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except requests.RequestException:
            return jsonify({"error": "preview unavailable"}), 502

        return jsonify(
            {
                "ok": True,
                "content_type": content_type or "application/octet-stream",
                "size": len(content),
                "previewable": "svg" in (content_type or "").lower() or content[:32].lstrip().startswith(b"<svg"),
            }
        )

    @app.post("/api/render")
    def render_api():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "Untitled launch").strip()[:80]
        price = (data.get("price") or "$0").strip()[:40]
        try:
            background_url = validate_user_url(data.get("background_url", ""), request.host)
            logo_url = (data.get("logo_url") or "").strip()
            if logo_url:
                logo_url = validate_user_url(logo_url, request.host)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        try:
            resp = call_renderer(
                {
                    "title": title,
                    "price": price,
                    "background_url": background_url,
                    "logo_url": logo_url,
                }
            )
        except requests.RequestException:
            return jsonify({"error": "renderer unavailable"}), 502

        payload = resp.json()
        if resp.status_code != 200:
            return jsonify({"error": payload.get("error", "render failed")}), resp.status_code

        render_id = secrets.token_hex(8)
        render_store[render_id] = payload["svg"]
        return jsonify(
            {
                "ok": True,
                "render_id": render_id,
                "result_path": f"/renders/{render_id}.svg",
                "view_path": f"/renders/{render_id}",
            }
        )

    @app.get("/renders/<render_id>")
    def render_view(render_id: str):
        svg = render_store.get(render_id)
        if svg is None:
            return jsonify({"error": "render not found"}), 404
        html_page = current_app.send_static_file("render.html").get_data(as_text=True)
        return Response(html_page.replace("__RENDER_ID__", html.escape(render_id)), content_type="text/html; charset=utf-8")

    @app.get("/renders/<render_id>.svg")
    def render_svg(render_id: str):
        svg = render_store.get(render_id)
        if svg is None:
            return jsonify({"error": "render not found"}), 404
        return Response(svg, content_type="image/svg+xml")
