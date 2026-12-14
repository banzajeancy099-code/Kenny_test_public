#!/usr/bin/env python3
"""Read-only check of configured Bzzoiro keys; never prints or stores key material."""
import os, json, requests
from datetime import datetime, timezone

URL = "https://sports.bzzoiro.com/api/v2/leagues/?limit=1"
KEYS = [("BZZOIRO_API_KEY_5", os.getenv("BZZOIRO_API_KEY_5")),
        ("BZZOIRO_API_KEY", os.getenv("BZZOIRO_API_KEY"))]
out = []
for name, key in KEYS:
    if not key:
        out.append({"secret_name": name, "status": "NOT_CONFIGURED"})
        continue
    try:
        r = requests.get(URL, headers={"Authorization": f"Token {key}", "Accept": "application/json"}, timeout=25)
        try:
            body = r.json()
        except ValueError:
            body = {}
        code = body.get("code") if isinstance(body, dict) else None
        # Only retain safe quota/diagnostic headers; never log Authorization or response body.
        headers = {h: r.headers.get(h) for h in
                   ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset",
                    "RateLimit-Limit", "RateLimit-Remaining", "RateLimit-Reset", "Retry-After")
                   if r.headers.get(h) is not None}
        if r.status_code == 200:
            status = "VALID_AND_REQUEST_ACCEPTED"
        elif r.status_code == 401:
            status = "INVALID_OR_REVOKED"
        elif r.status_code == 429 and code == "taster_exhausted":
            status = "VALID_BUT_DAILY_QUOTA_EXHAUSTED"
        elif r.status_code == 429:
            status = "VALID_OR_AUTHENTICATED_BUT_RATE_LIMITED"
        else:
            status = f"HTTP_{r.status_code}"
        out.append({"secret_name": name, "status": status, "http_status": r.status_code,
                    "api_error_code": code, "quota_headers": headers})
    except requests.RequestException as e:
        out.append({"secret_name": name, "status": "NETWORK_ERROR", "error_type": type(e).__name__})
report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(),
          "endpoint": "GET /api/v2/leagues/?limit=1", "read_only": True,
          "key_values_exposed": False, "results": out}
print(json.dumps(report, indent=2))
