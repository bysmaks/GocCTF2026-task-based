import ipaddress
from urllib.parse import urlparse

from common.http_client import SERVICE_PATH_PREFIXES

from .config import BLOCKED_HOSTS


def is_blocked_hostname(hostname: str) -> bool:
    value = (hostname or "").strip().lower()
    if not value:
        return True
    if value in BLOCKED_HOSTS:
        return True
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local


def validate_user_url(raw: str, current_host: str = "") -> str:
    parsed = urlparse((raw or "").strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("only http/https URLs are allowed")
    if not parsed.hostname:
        raise ValueError("URL hostname is required")
    current_hostname = urlparse(f"http://{current_host}").hostname or ""
    if parsed.hostname.strip().lower() == current_hostname.strip().lower():
        raise ValueError("that URL is not allowed")
    for prefix in SERVICE_PATH_PREFIXES:
        if parsed.path.startswith(prefix):
            raise ValueError("that URL is not allowed")
    if is_blocked_hostname(parsed.hostname):
        raise ValueError("that host is not allowed")
    return parsed.geturl()
