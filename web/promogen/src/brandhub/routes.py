from flask import Response, current_app, jsonify, request

from .data import BRANDS, CAMPAIGNS
from .policy import require_service_claims
from .serializers import public_brand_view, public_campaign_view


def register_routes(app) -> None:
    def require_service_access(expected_issuers: set[str]):
        try:
            return require_service_claims(expected_issuers), None
        except ValueError as exc:
            return None, (jsonify({"error": str(exc)}), 403)

    @app.get("/")
    def index():
        return current_app.send_static_file("index.html")

    @app.get("/api")
    def api_root():
        return jsonify(
            {
                "service": "brandhub",
                "collections": {
                    "public": "/api/public",
                    "assets": "/api/assets/<campaign>/<slot>.svg",
                    "internal": "service-auth required",
                },
            }
        )

    @app.get("/api/public")
    def public_root():
        return jsonify(
            {
                "service": "brandhub",
                "collections": {
                    "brands": "/api/public/brands",
                    "campaigns": "/api/public/campaigns",
                },
            }
        )

    @app.get("/api/public/brands")
    def public_brands():
        return jsonify({"brands": [public_brand_view(item) for item in BRANDS.values()]})

    @app.get("/api/public/brands/<slug>")
    def public_brand(slug: str):
        item = BRANDS.get(slug)
        if item is None:
            return jsonify({"error": "brand not found"}), 404
        campaigns = [public_campaign_view(CAMPAIGNS[campaign_slug]) for campaign_slug in item["campaigns"]]
        payload = public_brand_view(item)
        payload["campaigns_detail"] = campaigns
        return jsonify(payload)

    @app.get("/api/public/campaigns")
    def public_campaigns():
        return jsonify({"campaigns": [public_campaign_view(item) for item in CAMPAIGNS.values()]})

    @app.get("/api/public/campaigns/<slug>")
    def public_campaign(slug: str):
        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify(public_campaign_view(item))

    @app.get("/api/assets/<slug>/<slot>.svg")
    def campaign_asset(slug: str, slot: str):
        stage = request.args.get("stage", "published")
        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        if stage != "published":
            return jsonify({"error": "unsupported stage"}), 400
        asset = item["published_assets"].get(slot)
        if asset is None:
            return jsonify({"error": "asset not found"}), 404
        return Response(asset, content_type="image/svg+xml")

    @app.get("/api/internal")
    def internal_root():
        return jsonify({"error": "internal collection is required", "expected": "/api/internal/campaigns/<slug>/<action>"}), 400

    @app.get("/api/internal/campaign")
    def internal_campaign_alias_root():
        return jsonify({"error": "campaign slug is required", "expected": "/api/internal/campaigns/<slug>/<action>"}), 400

    @app.get("/api/internal/campaigns")
    def internal_campaigns_root():
        return jsonify({"error": "campaign slug is required", "expected": "/api/internal/campaigns/<slug>/<action>"}), 400

    @app.get("/api/internal/campaign/<slug>")
    def internal_campaign_alias(slug: str):
        if slug not in CAMPAIGNS:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify({"error": "internal campaign action is required", "expected": f"/api/internal/campaigns/{slug}/<action>"}), 400

    @app.get("/api/internal/campaigns/<slug>")
    def internal_campaign_root(slug: str):
        if slug not in CAMPAIGNS:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify(
            {
                "error": "internal campaign action is required",
                "expected": f"/api/internal/campaigns/{slug}/<action>",
                "available_actions": ["manifest", "summary", "bundle"],
            }
        ), 400

    @app.get("/api/internal/campaigns/<slug>/manifest")
    def campaign_manifest(slug: str):
        claims, auth_error = require_service_access({"promogen"})
        if auth_error is not None:
            return auth_error

        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        if not item["review_assets"]:
            return jsonify({"error": "no review assets for campaign"}), 404

        return jsonify(
            {
                "slug": slug,
                "issuer": claims.get("iss", ""),
                "active_revision": item["review_revision"],
                "assets": {
                    slot: {
                        "asset_name": asset_name,
                        "storage_key": item["review_storage"][slot],
                    }
                    for slot, asset_name in item["review_asset_names"].items()
                },
            }
        )

    @app.get("/api/internal/campaigns/<slug>/summary")
    def campaign_summary(slug: str):
        _, auth_error = require_service_access({"promogen"})
        if auth_error is not None:
            return auth_error

        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify({"error": "summary action is unavailable for this campaign"}), 400

    @app.get("/api/internal/campaigns/<slug>/bundle")
    def campaign_bundle(slug: str):
        _, auth_error = require_service_access({"promogen"})
        if auth_error is not None:
            return auth_error

        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify({"error": "bundle action is unavailable for this campaign"}), 400

    @app.get("/api/internal/storage")
    def internal_storage_root():
        return jsonify(
            {
                "error": "internal storage requires campaign slug",
                "expected": "/api/internal/storage/<slug>/<revision>/<storage_key>.svg",
            }
        ), 400

    @app.get("/api/internal/storage/<slug>")
    def internal_storage_slug(slug: str):
        if slug not in CAMPAIGNS:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify(
            {
                "error": "storage revision is required",
                "expected": f"/api/internal/storage/{slug}/<revision>/<storage_key>.svg",
            }
        ), 400

    @app.get("/api/internal/storage/<slug>/<revision>")
    def internal_storage_revision(slug: str, revision: str):
        if slug not in CAMPAIGNS:
            return jsonify({"error": "campaign not found"}), 404
        return jsonify(
            {
                "error": "storage key is required",
                "expected": f"/api/internal/storage/{slug}/{revision}/<storage_key>.svg",
            }
        ), 400

    @app.get("/api/internal/storage/<slug>/<revision>/<storage_key>.svg")
    def review_asset(slug: str, revision: str, storage_key: str):
        _, auth_error = require_service_access({"renderer"})
        if auth_error is not None:
            return auth_error

        item = CAMPAIGNS.get(slug)
        if item is None:
            return jsonify({"error": "campaign not found"}), 404
        if revision != item.get("review_revision"):
            return jsonify({"error": "revision not found"}), 404

        slot_name = next((slot for slot, key in item["review_storage"].items() if key == storage_key), "")
        if not slot_name:
            return jsonify({"error": "asset not found"}), 404
        asset = item["review_assets"].get(slot_name)
        if asset is None:
            return jsonify({"error": "asset not found"}), 404
        return Response(asset, content_type="image/svg+xml")
