#!/usr/bin/env python3
"""StrikerAPI exploratory collector for six Hellas Verona 2023/24 fixtures.

No odds endpoint is called or stored. Responses are reduced to player-match
fields only. All output remains secondary evidence; no master, training or DB
writes are performed.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://mcp.strikerapi.com/v1"
LEAGUE = "seriea"
SEASON = 2023
TEAM = "Hellas Verona"
TARGETS = {
    "2023-12-03": "Udinese",
    "2023-12-09": "Lazio",
    "2023-12-23": "Cagliari",
    "2023-12-30": "Salernitana",
    "2024-01-13": "Empoli",
    "2024-05-26": "Inter",
}
OUT = Path("artifacts/hellas_verona_strikerapi_2023_24")
API_KEY = os.environ.get("STRIKERAPI_API_KEY", "").strip()
MAX_CALLS = int(os.environ.get("STRIKERAPI_MAX_CALLS", "80"))
CALLS = 0


class StrikerAPIError(RuntimeError):
    pass


def api(tool: str, params: dict) -> dict:
    global CALLS
    if not API_KEY:
        raise StrikerAPIError("STRIKERAPI_API_KEY is not configured")
    if CALLS >= MAX_CALLS:
        raise StrikerAPIError(f"Safety cap reached: {MAX_CALLS} API calls")
    payload = dict(params)
    payload["league"] = LEAGUE
    req = urllib.request.Request(
        f"{BASE}/{tool}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-api-key": API_KEY, "Content-Type": "application/json",
                 "User-Agent": "Kenny-secondary-collector/1.0"},
        method="POST",
    )
    CALLS += 1
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise StrikerAPIError(f"{tool} HTTP {exc.code}: {detail}") from None
    except Exception as exc:
        raise StrikerAPIError(f"{tool} request failed: {type(exc).__name__}: {exc}") from None
    if isinstance(body, dict) and body.get("error"):
        raise StrikerAPIError(f"{tool}: {body.get('error')} - {body.get('message', '')}")
    data = body.get("data", body) if isinstance(body, dict) else body
    if not isinstance(data, dict):
        raise StrikerAPIError(f"{tool}: unexpected response type {type(data).__name__}")
    return data


def norm(value):
    return "".join(ch.lower() for ch in str(value) if ch.isalnum())


def paged_games():
    all_games = []
    offset = 0
    while True:
        data = api("list_games", {
            "season": SEASON, "team": TEAM, "from": min(TARGETS),
            "to": max(TARGETS), "limit": 100, "offset": offset,
        })
        page = data.get("games") or []
        all_games.extend(page)
        next_offset = data.get("next_offset")
        if next_offset is None or not page:
            break
        offset = int(next_offset)
    return all_games


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    audit = {
        "source": "STRIKERAPI",
        "league": LEAGUE,
        "season_start_year": SEASON,
        "team": TEAM,
        "targets": {},
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "api_calls": 0,
        "max_api_calls": MAX_CALLS,
        "certification": "SECONDARY_NOT_LEGA_CERTIFIED",
        "training_started": False,
        "database_written": False,
        "certified_master_modified": False,
        "odds_requested": False,
        "odds_stored": False,
    }
    if not API_KEY:
        audit["status"] = "SKIPPED_MISSING_SECRET"
        audit["required_github_secret"] = "STRIKERAPI_API_KEY"
        (OUT / "collection_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        print(json.dumps(audit, indent=2))
        return 0

    try:
        games = paged_games()
        selected = {}
        for game in games:
            date = str(game.get("date", ""))[:10]
            if date not in TARGETS:
                continue
            home = str((game.get("home") or {}).get("name", ""))
            away = str((game.get("away") or {}).get("name", ""))
            opponent = TARGETS[date]
            fixture_ok = (
                (norm(home).find("hellasverona") >= 0 and norm(away).find(norm(opponent)) >= 0)
                or (norm(away).find("hellasverona") >= 0 and norm(home).find(norm(opponent)) >= 0)
            )
            if fixture_ok:
                selected[date] = game

        for date, opponent in TARGETS.items():
            if date not in selected:
                audit["targets"][date] = {"status": "FIXTURE_NOT_FOUND"}
        if len(selected) != len(TARGETS):
            audit["selected_fixtures"] = len(selected)
            audit["status"] = "INCOMPLETE_FIXTURE_LOOKUP"
            raise StrikerAPIError("Not all six exact fixtures were found; refusing to guess fixture IDs")

        player_cache = {}
        rows = []
        for date, opponent in TARGETS.items():
            game = selected[date]
            game_id = str(game.get("game_id", ""))
            lineup_data = api("get_lineups", {"game_id": game_id})
            line_game = lineup_data.get("game") or {}
            home = line_game.get("home") or game.get("home") or {}
            away = line_game.get("away") or game.get("away") or {}
            verona = home if norm(home.get("name", "")).find("hellasverona") >= 0 else away
            verona_id = str(verona.get("team_id", ""))
            team_lineup = next(
                (item for item in lineup_data.get("lineups", [])
                 if str(item.get("team_id", "")) == verona_id),
                None,
            )
            if not team_lineup:
                audit["targets"][date] = {"status": "VERONA_LINEUP_NOT_FOUND", "game_id": game_id}
                continue

            squad = []
            for group in ("starting_xi", "substitutes_used", "unused_substitutes"):
                squad.extend(team_lineup.get(group) or [])
            unique = {}
            for person in squad:
                pid = str(person.get("player_id") or "")
                if pid:
                    unique[pid] = person

            match_rows = []
            for pid, person in unique.items():
                if pid not in player_cache:
                    pdata = api("get_player_games", {
                        "player_id": pid, "season": SEASON, "limit": 100, "offset": 0,
                    })
                    player_cache[pid] = pdata.get("games") or []
                    time.sleep(0.15)
                player_game = next(
                    (item for item in player_cache[pid]
                     if str(item.get("game_id", "")) == game_id),
                    None,
                )
                if player_game is None:
                    minutes = None
                    status = "NO_PLAYER_MATCH_ROW"
                    log_date = None
                    starter = None
                    position = person.get("position")
                else:
                    raw_minutes = player_game.get("minutes")
                    minutes = None if raw_minutes is None else float(raw_minutes)
                    status = "SOURCE_MATCH_LOG_VALUE"
                    log_date = player_game.get("game_date")
                    starter = player_game.get("starter")
                    position = player_game.get("position") or person.get("position")
                row = {
                    "date": date, "fixture_opponent": opponent, "match_id": game_id,
                    "player_id": pid, "player": person.get("name"),
                    "minutes_source_value": minutes, "player_log_date": log_date,
                    "starter_source_value": starter, "position_source_value": position,
                    "source": "StrikerAPI", "source_endpoint": "get_player_games",
                    "verification_status": "SECONDARY_NOT_LEGA_CERTIFIED",
                    "row_status": status,
                }
                rows.append(row)
                match_rows.append(row)

            audit["targets"][date] = {
                "status": "COLLECTED" if match_rows else "NO_PLAYER_ROWS",
                "match_id": game_id,
                "opponent": opponent,
                "squad_player_ids": len(unique),
                "player_match_rows": len(match_rows),
                "rows_with_minutes": sum(r["minutes_source_value"] is not None for r in match_rows),
                "rows_without_match_log": sum(r["row_status"] == "NO_PLAYER_MATCH_ROW" for r in match_rows),
            }

        fields = [
            "date", "fixture_opponent", "match_id", "player_id", "player",
            "minutes_source_value", "player_log_date", "starter_source_value",
            "position_source_value", "source", "source_endpoint",
            "verification_status", "row_status",
        ]
        with (OUT / "strikerapi_player_minutes.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

        audit["rows"] = len(rows)
        audit["players_queried"] = len(player_cache)
        audit["api_calls"] = CALLS
        audit["status"] = "EXPLORATORY_OUTPUT" if rows else "NO_DATA"
        (OUT / "collection_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(audit, indent=2, ensure_ascii=False))
        return 0 if rows else 2
    except Exception as exc:
        audit["api_calls"] = CALLS
        audit["status"] = audit.get("status", "COLLECTION_ERROR")
        audit["error"] = str(exc)
        (OUT / "collection_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"STRIKERAPI_COLLECTION_ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
