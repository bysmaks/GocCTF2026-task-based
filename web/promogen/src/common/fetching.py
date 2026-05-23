from __future__ import annotations

from urllib.parse import urljoin

from .http_client import ServiceHttpClient


def fetch_following_redirects(
    client: ServiceHttpClient,
    url: str,
    timeout: float,
    limit: int = 5,
) -> tuple[bytes, str]:
    current = url
    for _ in range(limit):
        resp = client.get(current, allow_redirects=False, timeout=timeout)
        if 300 <= resp.status_code < 400 and resp.headers.get("Location"):
            current = urljoin(current, resp.headers["Location"])
            continue
        content_type = resp.headers.get("Content-Type", "")
        if resp.status_code != 200:
            raise ValueError(f"upstream returned status {resp.status_code}")
        return resp.content, content_type
    raise ValueError("too many redirects")
