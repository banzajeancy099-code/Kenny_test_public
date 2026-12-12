#!/usr/bin/env python3
"""Read-only Bzzoiro player-route smoke test. No database writes or training."""
from __future__ import annotations

import json
import os
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://sports.bzzoiro.com/api/v2"
TIMEOUT = 20
SEARCH_NAME = os.getenv("BZZOIRO_SMOKE_PLAYER_NAME", "Lionel Messi")


class SmokeError(RuntimeError):
    pass


def get_json(path: str, params: dict | None = None) -> dict:
    key = os.getenv("BZZOIRO_API_KEY", "").strip()
    if not key:
        raise SmokeError("missing_bzzoiro_secret")
    url = f"{BASE}/{path.lstrip('/')}"
    if params:
        url += "?" + urlencode(params)
    req = Request(url, headers={
        "Authorization": f"Token {key}",
        "Accept": "application/json",
        "User-Agent": "Kenny-Football-Bzzoiro-Smoke/1.0",
    })
    try:
        with urlopen(req, timeout=TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))
            if not isinstance(payload, dict):
                raise SmokeError(f"unexpected_response_type:{path}")
            return payload
    except HTTPError as exc:
        # Never print request headers or credential material.
        raise SmokeError(f"http_{exc.code}:{path}") from None
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SmokeError(f"request_failed:{path}:{type(exc).__name__}") from None


def rows(payload: dict) -> list[dict]:
    for key in ("results", "players", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
        if isinstance(value, dict):
            nested = value.get("results") or value.get("players")
            if isinstance(nested, list):
                return [x for x in nested if isinstance(x, dict)]
    return []


def main() -> int:
    report = {
        "provider": "Bzzoiro Football API v2",
        "read_only": True,
        "database_writes": False,
        "training": False,
        "odds": False,
        "search_name": SEARCH_NAME,
        "credential_selected": "BZZOIRO_API_KEY (second key only)",
        "routes": {},
    }
    try:
        search = get_json("players/", {"name": SEARCH_NAME})
        candidates = rows(search)
        report["routes"]["player_search"] = {
            "status": "http_ok",
            "top_level_fields": sorted(search.keys()),
            "candidate_count": len(candidates),
        }
        if not candidates:
            raise SmokeError("search_ok_but_no_player_candidate")
        # Deterministic first result. Only the ID is used for subsequent route checks.
        player = candidates[0]
        player_id = player.get("id") or player.get("player_id")
        if player_id is None:
            raise SmokeError("search_candidate_missing_player_id")
        for label, path in (
            ("profile", f"players/{player_id}/"),
            ("transfers", f"players/{player_id}/transfers/"),
            ("stats", f"players/{player_id}/stats/"),
        ):
            payload = get_json(path)
            report["routes"][label] = {
                "status": "http_ok",
                "top_level_fields": sorted(payload.keys()),
                "record_count": len(rows(payload)),
            }
        report["player_id_found"] = True
        report["overall_status"] = "all_four_routes_http_ok"
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except SmokeError as exc:
        report["overall_status"] = "blocked_or_incompatible"
        report["error"] = str(exc)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
