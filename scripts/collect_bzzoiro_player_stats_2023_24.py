#!/usr/bin/env python3
"""Collecte read-only des statistiques joueur/saison/club via Bzzoiro."""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
OUT = Path("artifacts")
KEY = os.environ.get("BZZOIRO_API_KEY_5", "").strip()

TARGETS = [
    {"country": "Greece", "league": "Stoiximan Super League", "league_id": 24,
     "season": "2023/24", "season_id": 362, "expected_teams": 14},
    {"country": "Italy", "league": "Serie A", "league_id": 4,
     "season": "2023/24", "season_id": 356, "expected_teams": 20},
    {"country": "Turkey", "league": "Trendyol 1. Lig", "league_id": 107,
     "season": "2023/24", "season_id": 2204, "expected_teams": 18},
]

IDENTITY_KEYS = {
    "id", "player_id", "name", "player_name", "full_name", "position",
    "specific_position", "positions_detailed", "nationality", "nationalities",
    "team_id", "team_name", "shirt_number", "age", "date_of_birth",
}
STAT_KEYS = {
    "matches", "appearances", "starts", "started", "minutes", "avg_rating",
    "rating", "goals", "assists", "shots", "shots_on_target", "key_passes",
    "passes", "total_passes", "accurate_passes", "successful_passes",
    "tackles", "tackles_won", "duels", "duels_won", "xg", "xa",
    "created_chances", "big_chances_created", "dribbles", "dribbles_success",
    "interceptions", "blocks", "clearances", "fouls", "offsides",
    "yellow_cards", "red_cards", "saves", "clean_sheets", "goals_conceded",
    "penalty_won", "penalty_miss", "penalty_conceded", "penalty_save",
    "penalty_faced",
}
FORBIDDEN = re.compile(r"odds|bookmaker|market|fee|transfer|h2h|prediction|polymarket", re.I)


def request_json(path, params=None):
    if not KEY:
        raise RuntimeError("Secret BZZOIRO_API_KEY_5 absent.")
    query = urllib.parse.urlencode(params or {})
    url = BASE + path + (("?" + query) if query else "")
    req = urllib.request.Request(
        url,
        headers={"Authorization": "Token " + KEY, "Accept": "application/json",
                 "User-Agent": "Kenny-KTE-PlayerStats-2023-24/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:600]
        except Exception:
            pass
        if exc.code == 429:
            raise RuntimeError("Bzzoiro a répondu HTTP 429 : quota/limite atteint. Arrêt immédiat, aucun basculement de clé ni nouvelle tentative.") from exc
        if exc.code in (401, 403):
            raise RuntimeError(f"Authentification Bzzoiro refusée (HTTP {exc.code}).") from exc
        raise RuntimeError(f"Erreur Bzzoiro HTTP {exc.code}: {detail}") from exc


def unpack_page(payload):
    if isinstance(payload, list):
        return payload, None
    if not isinstance(payload, dict):
        raise RuntimeError("Format de réponse inattendu.")
    rows = payload.get("results")
    if rows is None and isinstance(payload.get("data"), list):
        rows = payload["data"]
    if rows is None and isinstance(payload.get("players"), list):
        rows = payload["players"]
    if not isinstance(rows, list):
        raise RuntimeError("La réponse Bzzoiro ne contient pas de liste de résultats.")
    return rows, payload.get("next")


def get_all(path, params):
    # Teams list supports limit/offset; player-stats season endpoint accepts
    # only season_id and league_id and returns the complete squad aggregate.
    if "/player-stats/" in path:
        payload = request_json(path, params)
        rows, _ = unpack_page(payload)
        return rows

    rows = []
    offset = 0
    while True:
        page_params = dict(params)
        page_params.update({"limit": 200, "offset": offset})
        payload = request_json(path, page_params)
        page_rows, next_url = unpack_page(payload)
        rows.extend(page_rows)
        if not next_url and len(page_rows) < 200:
            break
        if not page_rows:
            break
        offset += len(page_rows)
        time.sleep(0.15)
    return rows


def safe_player(row):
    if not isinstance(row, dict):
        return None
    result = {}
    for key, value in row.items():
        k = str(key).lower()
        if FORBIDDEN.search(k):
            continue
        if k in IDENTITY_KEYS or k in STAT_KEYS:
            result[k] = value
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "RUNNING",
        "source": "Bzzoiro API v2",
        "target_season": "2023/24",
        "mode": "read_only_player_season_team_totals",
        "database_writes": False,
        "training": False,
        "odds_requested": False,
        "transfer_dates_requested": False,
        "transfer_fees_requested": False,
        "h2h_requested": False,
        "competitions": [],
        "api_calls_completed": 0,
        "player_rows": 0,
        "errors": [],
    }
    all_rows = []
    all_teams = []

    for target in TARGETS:
        teams = get_all("/teams/", {
            "league_id": target["league_id"],
            "season_id": target["season_id"],
        })
        report["api_calls_completed"] += 1
        teams = [t for t in teams if isinstance(t, dict) and t.get("id") is not None]
        unique = {str(t["id"]): t for t in teams}
        teams = list(unique.values())
        expected = target["expected_teams"]
        if len(teams) != expected:
            raise RuntimeError(
                f"{target['league']} : {len(teams)} clubs Bzzoiro reçus, {expected} attendus. "
                "Arrêt avant collecte des statistiques."
            )

        competition_report = {
            "country": target["country"], "league": target["league"],
            "league_id": target["league_id"], "season": target["season"],
            "season_id": target["season_id"], "teams_expected": expected,
            "teams_received": len(teams), "teams_with_stats": 0,
            "player_rows": 0, "teams": [],
        }

        for team in sorted(teams, key=lambda x: str(x.get("name", ""))):
            team_id = int(team["id"])
            team_name = team.get("name") or team.get("team_name") or str(team_id)
            stats = get_all(f"/teams/{team_id}/player-stats/", {
                "season_id": target["season_id"],
                "league_id": target["league_id"],
            })
            report["api_calls_completed"] += 1
            clean_rows = []
            for item in stats:
                clean = safe_player(item)
                if not clean:
                    continue
                clean.update({
                    "country": target["country"],
                    "league": target["league"],
                    "league_id": target["league_id"],
                    "season": target["season"],
                    "season_id": target["season_id"],
                    "team_id": team_id,
                    "team_name": team_name,
                    "source": "Bzzoiro",
                    "scope": "full_season_team_league_totals",
                    "training_eligible_pre_match": False,
                })
                clean_rows.append(clean)
                all_rows.append(clean)
            if clean_rows:
                competition_report["teams_with_stats"] += 1
            competition_report["player_rows"] += len(clean_rows)
            competition_report["teams"].append({
                "team_id": team_id, "team_name": team_name,
                "player_rows": len(clean_rows),
            })
            all_teams.append({
                "country": target["country"], "league": target["league"],
                "league_id": target["league_id"], "season": target["season"],
                "season_id": target["season_id"], "team_id": team_id,
                "team_name": team_name,
            })
            time.sleep(0.15)

        report["competitions"].append(competition_report)

    report["player_rows"] = len(all_rows)
    report["teams_received_total"] = len(all_teams)
    report["status"] = "COLLECTED_EXPLORATORY_NOT_CERTIFIED"

    (OUT / "bzzoiro_player_stats_2023_24.json").write_text(
        json.dumps({"report": report, "teams": all_teams, "players": all_rows},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    fields = sorted({key for row in all_rows for key in row})
    with (OUT / "bzzoiro_player_stats_2023_24.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)

    (OUT / "bzzoiro_player_stats_2023_24_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "status": report["status"],
        "api_calls_completed": report["api_calls_completed"],
        "teams_received_total": report["teams_received_total"],
        "player_rows": report["player_rows"],
        "by_league": [
            {"league": x["league"], "teams": x["teams_received"],
             "teams_with_stats": x["teams_with_stats"], "players": x["player_rows"]}
            for x in report["competitions"]
        ],
        "training": False, "database_writes": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        OUT.mkdir(parents=True, exist_ok=True)
        failure = {
            "status": "FAILED_OR_QUOTA_BLOCKED",
            "error": str(exc),
            "database_writes": False, "training": False,
            "odds_requested": False, "h2h_requested": False,
        }
        (OUT / "bzzoiro_player_stats_2023_24_failure.json").write_text(
            json.dumps(failure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(failure, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
