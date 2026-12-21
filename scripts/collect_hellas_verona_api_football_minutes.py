#!/usr/bin/env python3
"""Collect API-Football player minutes for six Hellas Verona 2023/24 fixtures.

This is an exploratory source collector only. It never edits the certified master,
never converts missing minutes to zero, and never certifies or trains a model.
Expected daily quota reserve before collection: at least 77 requests remaining.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://v3.football.api-sports.io"
API_KEY_ENV = "API_FOOTBALL_KEY"
MIN_REMAINING_QUOTA = 77
LEAGUE_ID = 135  # Italian Serie A
SEASON = 2023
TEAM_NAME = "Hellas Verona"
TARGETS = {
    14: {"date": "2023-12-03", "opponent": "Udinese"},
    15: {"date": "2023-12-09", "opponent": "Lazio"},
    17: {"date": "2023-12-23", "opponent": "Cagliari"},
    18: {"date": "2023-12-30", "opponent": "Salernitana"},
    20: {"date": "2024-01-13", "opponent": "Empoli"},
    38: {"date": "2024-05-26", "opponent": "Inter"},
}
OUT_DIR = Path("artifacts/hellas_verona_api_football_2023_24")
CSV_PATH = OUT_DIR / "hellas_verona_md14_15_17_18_20_38_api_football_player_minutes.csv"
AUDIT_PATH = OUT_DIR / "collection_audit.json"

STAT_FIELDS = [
    ("games", "minutes"), ("games", "number"), ("games", "position"),
    ("games", "rating"), ("games", "captain"), ("games", "substitute"),
    ("offsides", None), ("shots", "total"), ("shots", "on"),
    ("shots", "total"), ("passes", "total"), ("passes", "key"),
    ("passes", "accuracy"), ("tackles", "total"), ("tackles", "blocks"),
    ("tackles", "interceptions"), ("duels", "total"), ("duels", "won"),
    ("dribbles", "attempts"), ("dribbles", "success"), ("dribbles", "past"),
    ("fouls", "drawn"), ("fouls", "committed"), ("cards", "yellow"),
    ("cards", "red"), ("penalty", "won"), ("penalty", "commited"),
    ("penalty", "scored"), ("penalty", "missed"), ("penalty", "saved"),
]
CSV_COLUMNS = [
    "matchday", "date", "fixture_id", "fixture", "team", "player_id",
    "player", "minutes", "number", "position", "rating", "captain",
    "substitute", "offsides", "shots_total", "shots_on", "passes_total",
    "passes_key", "passes_accuracy", "tackles_total", "tackles_blocks",
    "tackles_interceptions", "duels_total", "duels_won", "dribbles_attempts",
    "dribbles_success", "dribbles_past", "fouls_drawn", "fouls_committed",
    "cards_yellow", "cards_red", "penalty_won", "penalty_committed",
    "penalty_scored", "penalty_missed", "penalty_saved", "source",
    "source_endpoint", "retrieved_at_utc",
]


class CollectionError(RuntimeError):
    pass


def api_get(endpoint: str, params: dict[str, Any], key: str) -> tuple[dict, dict]:
    query = urllib.parse.urlencode(params)
    url = f"{BASE_URL}/{endpoint}?{query}" if query else f"{BASE_URL}/{endpoint}"
    request = urllib.request.Request(url, headers={"x-apisports-key": key})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:1000]
        raise CollectionError(f"{endpoint} HTTP {exc.code}: {body}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise CollectionError(f"{endpoint} request failed: {exc}") from exc


def response_items(payload: dict) -> list:
    errors = payload.get("errors")
    if errors:
        raise CollectionError(f"API returned errors: {errors}")
    response = payload.get("response")
    if not isinstance(response, list):
        raise CollectionError(f"Unexpected API response shape: {type(response).__name__}")
    return response


def check_quota(key: str) -> dict:
    payload, headers = api_get("status", {}, key)
    if payload.get("errors"):
        raise CollectionError(f"API status errors: {payload['errors']}")
    account = payload.get("response", {})
    requests = account.get("requests", {})
    try:
        current = int(requests["current"])
        limit = int(requests["limit_day"])
    except (KeyError, TypeError, ValueError) as exc:
        raise CollectionError("Cannot read requests.current / requests.limit_day from /status") from exc
    remaining = max(0, limit - current)
    summary = {
        "plan": account.get("subscription", {}).get("plan"),
        "requests_used": current,
        "daily_limit": limit,
        "requests_remaining": remaining,
        "required_reserve": MIN_REMAINING_QUOTA,
        "status_call_counts_toward_quota": False,
    }
    if remaining < MIN_REMAINING_QUOTA:
        raise CollectionError(
            f"Quota gate blocked collection: {remaining} remaining; "
            f"at least {MIN_REMAINING_QUOTA} required."
        )
    return summary


def fixture_key(item: dict) -> tuple[str, str, str]:
    fixture = item.get("fixture", {})
    teams = item.get("teams", {})
    home = teams.get("home", {}).get("name", "")
    away = teams.get("away", {}).get("name", "")
    return (
        str(fixture.get("date", ""))[:10],
        home,
        away,
    )


def locate_target_fixtures(items: list) -> dict[int, dict]:
    found: dict[int, dict] = {}
    for md, target in TARGETS.items():
        matches = []
        for item in items:
            date, home, away = fixture_key(item)
            if date != target["date"]:
                continue
            if TEAM_NAME not in (home, away):
                continue
            if target["opponent"] not in (home, away):
                continue
            matches.append(item)
        if len(matches) != 1:
            raise CollectionError(
                f"MD{md}: expected exactly one {TEAM_NAME} vs {target['opponent']} "
                f"fixture on {target['date']}; found {len(matches)}."
            )
        found[md] = matches[0]
    return found


def get_nested(obj: dict, group: str, field: str | None) -> Any:
    value = obj.get(group)
    if field is None:
        return value
    return value.get(field) if isinstance(value, dict) else None


def flatten_player(team: dict, player_entry: dict, md: int, fixture: dict, retrieved: str) -> dict:
    player = player_entry.get("player") or {}
    stats_list = player_entry.get("statistics") or []
    stats = stats_list[0] if stats_list else {}
    games = stats.get("games") or {}
    row = {
        "matchday": md,
        "date": TARGETS[md]["date"],
        "fixture_id": fixture.get("id"),
        "fixture": f"{fixture.get('home')} vs {fixture.get('away')}",
        "team": team.get("name"),
        "player_id": player.get("id"),
        "player": player.get("name"),
        "minutes": games.get("minutes"),  # Keep missing values blank; never coerce to 0.
        "number": games.get("number"),
        "position": games.get("position"),
        "rating": games.get("rating"),
        "captain": games.get("captain"),
        "substitute": games.get("substitute"),
        "offsides": stats.get("offsides"),
        "shots_total": (stats.get("shots") or {}).get("total"),
        "shots_on": (stats.get("shots") or {}).get("on"),
        "passes_total": (stats.get("passes") or {}).get("total"),
        "passes_key": (stats.get("passes") or {}).get("key"),
        "passes_accuracy": (stats.get("passes") or {}).get("accuracy"),
        "tackles_total": (stats.get("tackles") or {}).get("total"),
        "tackles_blocks": (stats.get("tackles") or {}).get("blocks"),
        "tackles_interceptions": (stats.get("tackles") or {}).get("interceptions"),
        "duels_total": (stats.get("duels") or {}).get("total"),
        "duels_won": (stats.get("duels") or {}).get("won"),
        "dribbles_attempts": (stats.get("dribbles") or {}).get("attempts"),
        "dribbles_success": (stats.get("dribbles") or {}).get("success"),
        "dribbles_past": (stats.get("dribbles") or {}).get("past"),
        "fouls_drawn": (stats.get("fouls") or {}).get("drawn"),
        "fouls_committed": (stats.get("fouls") or {}).get("committed"),
        "cards_yellow": (stats.get("cards") or {}).get("yellow"),
        "cards_red": (stats.get("cards") or {}).get("red"),
        "penalty_won": (stats.get("penalty") or {}).get("won"),
        "penalty_committed": (stats.get("penalty") or {}).get("commited"),
        "penalty_scored": (stats.get("penalty") or {}).get("scored"),
        "penalty_missed": (stats.get("penalty") or {}).get("missed"),
        "penalty_saved": (stats.get("penalty") or {}).get("saved"),
        "source": "API_FOOTBALL",
        "source_endpoint": "GET /fixtures/players",
        "retrieved_at_utc": retrieved,
    }
    return row


def main() -> int:
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key:
        raise CollectionError(f"Missing environment variable {API_KEY_ENV}; never put the key in source code.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit: dict[str, Any] = {
        "dataset": "Hellas Verona Serie A 2023/24 — MD14, MD15, MD17, MD18, MD20, MD38",
        "source": "API-Football",
        "season": SEASON,
        "league_id": LEAGUE_ID,
        "team": TEAM_NAME,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "quota_gate": None,
        "expected_data_calls": 7,
        "fixture_discovery_calls": 1,
        "player_detail_calls": 6,
        "matchdays": {},
        "certification": "NOT_CERTIFIED",
        "training_started": False,
        "database_written": False,
    }

    quota = check_quota(key)
    audit["quota_gate"] = quota
    print(f"Quota gate passed: {quota['requests_remaining']} requests remaining.")

    # One season-wide fixture lookup, followed by six per-fixture player-stat calls.
    fixture_payload, _ = api_get(
        "fixtures", {"league": LEAGUE_ID, "season": SEASON}, key
    )
    season_fixtures = response_items(fixture_payload)
    targets = locate_target_fixtures(season_fixtures)
    print(f"Located all six target fixtures in {len(season_fixtures)} Serie A fixtures.")

    rows: list[dict] = []
    retrieved = datetime.now(timezone.utc).isoformat()
    for md in TARGETS:
        item = targets[md]
        fixture = item.get("fixture") or {}
        fixture_id = fixture.get("id")
        if not fixture_id:
            raise CollectionError(f"MD{md}: fixture has no API-Football ID.")

        payload, _ = api_get("fixtures/players", {"fixture": fixture_id}, key)
        team_blocks = response_items(payload)
        md_rows = []
        for team_block in team_blocks:
            team = team_block.get("team") or {}
            if team.get("name") != TEAM_NAME:
                continue
            for player_entry in team_block.get("players") or []:
                md_rows.append(flatten_player(team, player_entry, md, {
                    "id": fixture_id,
                    "home": (item.get("teams") or {}).get("home", {}).get("name"),
                    "away": (item.get("teams") or {}).get("away", {}).get("name"),
                }, retrieved))
        if not md_rows:
            audit["matchdays"][str(md)] = {
                "fixture_id": fixture_id,
                "fixture": f"{(item.get('teams') or {}).get('home', {}).get('name')} vs "
                           f"{(item.get('teams') or {}).get('away', {}).get('name')}",
                "status": "NO_PLAYER_ROWS_RETURNED",
                "rows": 0,
            }
        else:
            audit["matchdays"][str(md)] = {
                "fixture_id": fixture_id,
                "fixture": md_rows[0]["fixture"],
                "status": "DATA_RETURNED",
                "rows": len(md_rows),
                "missing_minutes": sum(r["minutes"] in (None, "") for r in md_rows),
                "minutes_sum": sum(int(r["minutes"]) for r in md_rows if str(r["minutes"]).isdigit()),
            }
        rows.extend(md_rows)
        print(f"MD{md}: fixture {fixture_id}, {len(md_rows)} Hellas Verona player rows.")
        time.sleep(0.25)

    with CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    # Store only sanitized quota fields, never /status account name or email.
    audit["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    audit["total_player_rows"] = len(rows)
    audit["matchdays_with_rows"] = sum(
        1 for v in audit["matchdays"].values() if v["rows"] > 0
    )
    audit["raw_api_responses_saved"] = False
    audit["notes"] = [
        "API-Football records are secondary/exploratory and are not Lega-certified.",
        "No missing minutes were converted to zero.",
        "No KPE master was changed; no training or database write was performed.",
        "Players absent from the endpoint response are not assumed to have played zero minutes.",
    ]
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(rows)} rows to {CSV_PATH}")
    print(f"Audit: {AUDIT_PATH}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except CollectionError as exc:
        print(f"COLLECTION_BLOCKED: {exc}", file=sys.stderr)
        raise SystemExit(2)
