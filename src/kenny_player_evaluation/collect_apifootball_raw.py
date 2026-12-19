from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://v3.football.api-sports.io"
LEAGUE_ID = 135  # API-Football Serie A
SEASON = 2023
TEAM_NAME = "Genoa"
OUT = Path("data/player_evaluation/external/apifootball_genoa_2023_24")


_LAST_API_REQUEST_AT = 0.0
MIN_REQUEST_INTERVAL_SECONDS = 6.5


def api_get(path: str, params: dict[str, object]) -> dict:
    global _LAST_API_REQUEST_AT
    elapsed = time.monotonic() - _LAST_API_REQUEST_AT
    if _LAST_API_REQUEST_AT and elapsed < MIN_REQUEST_INTERVAL_SECONDS:
        time.sleep(MIN_REQUEST_INTERVAL_SECONDS - elapsed)
    _LAST_API_REQUEST_AT = time.monotonic()

    key = os.environ.get("NOM_DU_SECRET", "").strip()
    if not key:
        raise RuntimeError("Missing NOM_DU_SECRET secret")
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{BASE}/{path}?{query}",
        headers={"x-apisports-key": key, "Accept": "application/json",
                 "User-Agent": "Kenny-KPE-independent-source-audit/1.0"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("errors"):
        raise RuntimeError(f"API-Football API error: {payload['errors']}")
    return payload


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    observed_at = datetime.now(timezone.utc).isoformat()
    audit = {
        "provider": "API-Football",
        "team": TEAM_NAME,
        "league_id": LEAGUE_ID,
        "season": SEASON,
        "observed_at": observed_at,
        "expected_league_matches_for_team": 38,
        "team_id": None,
        "fixtures_found": 0,
        "fixtures_downloaded": 0,
        "player_rows": 0,
        "coverage": None,
        "failures": [],
        "status": "IN_PROGRESS",
        "scope": "Raw independent-source capture only. No Bzzoiro overwrite, no training, no database writes. No odds or H2H endpoints requested.",
    }

    league = api_get("leagues", {"id": LEAGUE_ID, "season": SEASON})
    write_json(OUT / "league_coverage_raw.json", league)
    league_rows = league.get("response") or []
    if not league_rows:
        raise RuntimeError("API returned no Serie A league-season record")
    coverage = league_rows[0].get("seasons", [{}])[0].get("coverage", {})
    audit["coverage"] = coverage
    players_coverage = coverage.get("fixtures", {}).get("statistics_players")
    if players_coverage is not True:
        audit["status"] = "BLOCKED_PLAYER_STATS_COVERAGE_NOT_CONFIRMED"
        write_json(OUT / "collection_audit.json", audit)
        raise RuntimeError(f"Player-stat coverage is not confirmed: {players_coverage!r}")

    teams = api_get("teams", {"league": LEAGUE_ID, "season": SEASON})
    write_json(OUT / "teams_raw.json", teams)
    matches = []
    for row in teams.get("response") or []:
        team = row.get("team") or {}
        if team.get("name", "").casefold() == TEAM_NAME.casefold():
            matches.append(team)
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one Genoa team record, got {len(matches)}")
    team_id = matches[0]["id"]
    audit["team_id"] = team_id

    fixtures_payload = api_get("fixtures", {
        "league": LEAGUE_ID, "season": SEASON, "team": team_id,
        "from": "2023-08-01", "to": "2024-06-30",
    })
    write_json(OUT / "fixtures_raw.json", fixtures_payload)
    fixtures = []
    for row in fixtures_payload.get("response") or []:
        fixture = row.get("fixture") or {}
        teams_obj = row.get("teams") or {}
        home = teams_obj.get("home") or {}
        away = teams_obj.get("away") or {}
        if TEAM_NAME.casefold() not in (
            str(home.get("name", "")).casefold(),
            str(away.get("name", "")).casefold(),
        ):
            continue
        fixtures.append({
            "fixture_id": fixture.get("id"),
            "date": fixture.get("date"),
            "timestamp": fixture.get("timestamp"),
            "status": (fixture.get("status") or {}).get("short"),
            "home_team": home.get("name"),
            "home_team_id": home.get("id"),
            "away_team": away.get("name"),
            "away_team_id": away.get("id"),
            "league_id": (row.get("league") or {}).get("id"),
            "league_name": (row.get("league") or {}).get("name"),
            "season": (row.get("league") or {}).get("season"),
        })
    fixtures.sort(key=lambda x: (x.get("date") or "", x.get("fixture_id") or 0))
    audit["fixtures_found"] = len(fixtures)
    write_json(OUT / "fixtures_genoa.json", fixtures)

    raw_player_payloads = []
    player_rows = []
    for index, fixture in enumerate(fixtures, start=1):
        fixture_id = fixture.get("fixture_id")
        if not fixture_id:
            audit["failures"].append({"fixture": fixture, "error": "Missing fixture ID"})
            continue
        try:
            payload = api_get("fixtures/players", {"fixture": fixture_id})
            raw_player_payloads.append({
                "fixture_id": fixture_id,
                "fixture_date": fixture.get("date"),
                "payload": payload,
            })
            for team_block in payload.get("response") or []:
                team_block_data = team_block.get("team") or {}
                for player_block in team_block.get("players") or []:
                    player = player_block.get("player") or {}
                    stats = player_block.get("statistics") or []
                    player_rows.append({
                        "provider": "API-Football",
                        "source_fixture_id": fixture_id,
                        "fixture_date": fixture.get("date"),
                        "home_team": fixture.get("home_team"),
                        "away_team": fixture.get("away_team"),
                        "source_team_id": team_block_data.get("id"),
                        "source_team_name": team_block_data.get("name"),
                        "source_player_id": player.get("id"),
                        "player_name": player.get("name"),
                        "player_photo": player.get("photo"),
                        "statistics": stats,
                        "source_url": f"{BASE}/fixtures/players?fixture={fixture_id}",
                        "observed_at": observed_at,
                    })
            audit["fixtures_downloaded"] += 1
        except Exception as exc:
            audit["failures"].append({
                "fixture_id": fixture_id,
                "date": fixture.get("date"),
                "error": str(exc)[:500],
            })
            # Do not keep spending calls if the provider rejects the request.
            if "HTTP Error 403" in str(exc) or "HTTP Error 429" in str(exc):
                break
    audit["player_rows"] = len(player_rows)
    write_json(OUT / "fixtures_player_stats_raw.json", raw_player_payloads)
    write_json(OUT / "player_match_stats_raw.json", player_rows)

    audit["status"] = (
        "RAW_CAPTURE_COMPLETE_REQUIRES_IDENTITY_AND_METRIC_AUDIT"
        if len(fixtures) == 38 and audit["fixtures_downloaded"] == 38 and player_rows
        else "PARTIAL_CAPTURE_REQUIRES_REVIEW"
    )
    write_json(OUT / "collection_audit.json", audit)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    if audit["status"] != "RAW_CAPTURE_COMPLETE_REQUIRES_IDENTITY_AND_METRIC_AUDIT":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
