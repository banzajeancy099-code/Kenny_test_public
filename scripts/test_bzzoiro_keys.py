#!/usr/bin/env python3
"""Test each configured Bzzoiro credential independently with one lightweight request.

Never prints credentials or response bodies. One GET per key; no retries.
"""
import json
import os
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://sports.bzzoiro.com/api/v2/events/"
PARAMS = {"league_id": "1", "season_id": "337", "limit": "1", "page": "1"}
KEYS = (
    ("BZZOIRO_API_KEY_5", os.getenv("BZZOIRO_API_KEY_5")),
    ("BZZOIRO_API_KEY", os.getenv("BZZOIRO_API_KEY")),
)

def test_key(name, secret):
    result = {
        "key_name": name,
        "configured": bool(secret),
        "http_status": None,
        "retry_after": None,
        "result": None,
        "error_type": None,
    }
    if not secret:
        result["result"] = "MISSING_SECRET"
        return result

    url = BASE_URL + "?" + urlencode(PARAMS)
    request = Request(
        url,
        headers={
            "Authorization": "Token " + secret,
            "Accept": "application/json",
            "User-Agent": "Kenny-Bzzoiro-Key-Check/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=25) as response:
            result["http_status"] = response.status
            result["retry_after"] = response.headers.get("Retry-After")
            response.read(1024)  # consume only a small part; never log provider data
            result["result"] = "OK" if response.status == 200 else "HTTP_ERROR"
    except HTTPError as exc:
        result["http_status"] = exc.code
        result["retry_after"] = exc.headers.get("Retry-After")
        result["result"] = {
            401: "AUTH_REJECTED",
            403: "FORBIDDEN",
            429: "RATE_LIMITED",
        }.get(exc.code, "HTTP_ERROR")
        exc.close()
    except (URLError, TimeoutError, OSError) as exc:
        result["result"] = "NETWORK_ERROR"
        result["error_type"] = type(exc).__name__
    return result

def main():
    report = {
        "tested_at_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": BASE_URL,
        "request_parameters": PARAMS,
        "requests_sent_max": 2,
        "results": [test_key(name, secret) for name, secret in KEYS],
    }
    os.makedirs("artifacts", exist_ok=True)
    with open("artifacts/bzzoiro_key_test.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    for item in report["results"]:
        print(
            f'{item["key_name"]}: {item["result"]}'
            f' | HTTP={item["http_status"]}'
            f' | Retry-After={item["retry_after"]}'
        )
    print("Rapport: artifacts/bzzoiro_key_test.json")
    if any(item["result"] != "OK" for item in report["results"]):
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
