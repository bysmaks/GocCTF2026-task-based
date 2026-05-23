from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from .jwt_tokens import mint_service_token


SERVICE_PATH_PREFIXES = {
    "/brandhub/": "brandhub",
    "/renderer/": "renderer",
    "/promogen/": "promogen",
}

KNOWN_SERVICE_HOSTS = {"brandhub", "renderer", "promogen"}


def detect_target_service(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").strip().lower()
    if host in KNOWN_SERVICE_HOSTS:
        return host
    for prefix, service_name in SERVICE_PATH_PREFIXES.items():
        if parsed.path.startswith(prefix):
            return service_name
    return None


@dataclass
class ServiceHttpClient:
    issuer: str
    secret: str

    def _headers(self, url: str, headers: dict[str, str] | None) -> dict[str, str]:
        merged = dict(headers or {})
        target_service = detect_target_service(url)
        if target_service is not None:
            merged["Authorization"] = (
                f"Bearer {mint_service_token(self.issuer, target_service, self.secret)}"
            )
        merged.setdefault("User-Agent", f"{self.issuer}/1.0")
        return merged

    def get(self, url: str, **kwargs):
        headers = self._headers(url, kwargs.pop("headers", None))
        return requests.get(url, headers=headers, **kwargs)

    def post(self, url: str, **kwargs):
        headers = self._headers(url, kwargs.pop("headers", None))
        return requests.post(url, headers=headers, **kwargs)
