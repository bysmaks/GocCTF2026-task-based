from common.fetching import fetch_following_redirects as shared_fetch_following_redirects
from common.http_client import ServiceHttpClient

from .config import FETCH_TIMEOUT, JWT_SECRET, SERVICE_NAME


client = ServiceHttpClient(issuer=SERVICE_NAME, secret=JWT_SECRET)


def fetch_following_redirects(url: str, limit: int = 5) -> tuple[bytes, str]:
    return shared_fetch_following_redirects(client, url, timeout=FETCH_TIMEOUT, limit=limit)
