import secrets

from .assets import make_hero_svg, make_logo_svg
from .config import FLAG


REVIEW_REVISION = f"rv_{secrets.token_hex(3)}"
REVIEW_STORAGE_KEY = f"hero-premium-{secrets.token_hex(3)}"


BRANDS = {
    "northern-soda": {
        "slug": "northern-soda",
        "title": "Northern Soda Co.",
        "description": "Газированные напитки и лимитированные сезонные линейки для ритейла и вендинга.",
        "campaigns": ["cola-classic-refresh", "velvet-zero-launch"],
    }
}


CAMPAIGNS = {
    "cola-classic-refresh": {
        "slug": "cola-classic-refresh",
        "brand_slug": "northern-soda",
        "title": "Cola Classic Refresh",
        "status": "published",
        "slots": ["hero", "logo"],
        "stages": ["published"],
        "review_revision": "",
        "review_asset_names": {},
        "review_storage": {},
        "published_assets": {
            "hero": make_hero_svg(
                "COLA CLASSIC",
                "Refreshed shelf campaign",
                "#b03d3d",
                "approved public creative",
            ),
            "logo": make_logo_svg("CLASSIC", "#ffd047"),
        },
        "review_assets": {},
    },
    "velvet-zero-launch": {
        "slug": "velvet-zero-launch",
        "brand_slug": "northern-soda",
        "title": "Velvet Zero Launch",
        "status": "scheduled",
        "slots": ["hero", "logo"],
        "stages": ["published", "review"],
        "review_revision": REVIEW_REVISION,
        "review_asset_names": {"hero": "hero-premium"},
        "review_storage": {"hero": REVIEW_STORAGE_KEY},
        "published_assets": {
            "hero": make_hero_svg(
                "VELVET ZERO",
                "Launch teaser approved for affiliates",
                "#294f9b",
                "public teaser build",
            ),
            "logo": make_logo_svg("V0", "#82d7ff"),
        },
        "review_assets": {
            "hero": make_hero_svg(
                "VELVET ZERO",
                "Internal premium launch review",
                "#7051d8",
                f"internal review build: {FLAG}",
            )
        },
    },
}
