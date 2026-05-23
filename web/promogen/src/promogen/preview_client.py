from common.fetching import fetch_following_redirects
from common.http_client import ServiceHttpClient

from .config import JWT_SECRET, SERVICE_NAME


client = ServiceHttpClient(issuer=SERVICE_NAME, secret=JWT_SECRET)


def preview_remote(url: str, limit: int = 5) -> tuple[bytes, str]:
    return fetch_following_redirects(client, url, timeout=3.0, limit=limit)
