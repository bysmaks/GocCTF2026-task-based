from common.http_client import ServiceHttpClient

from .config import JWT_SECRET, SERVICE_NAME


client = ServiceHttpClient(issuer=SERVICE_NAME, secret=JWT_SECRET)


def render_banner(payload: dict):
    from .config import RENDERER_URL

    return client.post(f"{RENDERER_URL}/api/render", json=payload, timeout=6.0)
