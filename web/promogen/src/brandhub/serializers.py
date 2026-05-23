def public_brand_view(data: dict) -> dict:
    return {
        "slug": data["slug"],
        "title": data["title"],
        "description": data["description"],
        "campaigns": data["campaigns"],
    }


def public_campaign_view(data: dict) -> dict:
    return {
        "slug": data["slug"],
        "brand_slug": data["brand_slug"],
        "title": data["title"],
        "status": data["status"],
        "slots": data["slots"],
        "stages": data["stages"],
        "has_review": bool(data["review_assets"]),
        "published_assets": {
            slot: f"/brandhub/api/assets/{data['slug']}/{slot}.svg?stage=published"
            for slot in data["published_assets"]
        },
    }
