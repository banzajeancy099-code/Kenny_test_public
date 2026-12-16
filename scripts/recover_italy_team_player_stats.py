#!/usr/bin/env python3
"""Recover missing Italy Serie A team player-season aggregates from Bzzoiro.

Reads the already-collected match envelopes to identify clubs, then calls:
  /teams/{team_id}/player-stats/?league_id=4&season_id=<id>

Important API contract: this endpoint accepts ONLY league_id and season_id.
Do not add limit/offset. A 429 stops the run immediately; no key fallback and
no retry loop. Existing files are preserved and skipped.

This is exploratory retrospective data only: no Neon writes, no training,
no odds, no H2H, no imputation.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = "https://sports.bzzoiro.com/api/v2"
LEAGUE_ID = 4
SEASONS = {
    "2024_25": {"label": "2024/25", "season_id": 357},
    "2025_26": {"label": "2025/26", "season_id": 358},
}
REQUEST_PAUSE = 0.20


def clean_payload(value: Any) -> Any:
    """Remove odds/H2H keys recursively; preserve all other source values."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            token = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if "odds" in token or "cote" in token or token in {
                "h2h", "headtohead", "head_to_head"
            }:
                continue
            out[key] = clean_payload(item)
        return out
    if isinstance(value, list):
        return [clean_payload(item) for item in value]
    return value


def collect_team_ids(payload: Any) -> set[int]:
    """Extract IDs only from explicit team fields/objects."""
    found: set[int] = set()
    object_keys = {
        "home_team", "away_team", "home", "away", "team",
        "hometeam", "awayteam", "teams",
    }
    id_keys = {"home_team_id", "away_team_id", "team_id"}

    def walk(node: Any, parent_key: str = "") -> None:
        if isinstance(node, dict):
            if parent_key.lower() in object_keys and node.get("id") is not None:
                try:
                    found.add(int(node["id"]))
                except (TypeError, ValueError):
                    pass
            for key, value in node.items():
                if key.lower() in id_keys and value is not None:
                    try:
                        found.add(int(value))
                    except (TypeError, ValueError):
                        pass
                walk(value, key)
        elif isinstance(node, list):
            for value in node:
                walk(value, parent_key)

    walk(payload)
    return found


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


class BzzoiroClient:
    def __init__(self, token: str):
        self.token = token
        self.calls = 0

    def get_team_player_stats(self, team_id: int, season_id: int) -> list[Any]:
        # This route rejects pagination parameters. Keep exactly these two.
        params = urllib.parse.urlencode({
            "league_id": LEAGUE_ID,
            "season_id": season_id,
        })
        path = f"/teams/{team_id}/player-stats/"
        request = urllib.request.Request(
            f"{BASE_URL}{path}?{params}",
            headers={
                "Authorization": f"Token {self.token}",
                "Accept": "application/json",
                "User-Agent": "Kenny-KTE-Italy-Team-Player-Stats-Recovery/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
                self.calls += 1
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:1200]
            if exc.code == 429:
                retry_after = exc.headers.get("Retry-After", "unknown")
                raise RuntimeError(
                    f"BZZOIRO_429 team_id={team_id} season_id={season_id} "
                    f"retry_after={retry_after}; arrêt immédiat, aucun retry."
                ) from exc
            raise RuntimeError(
                f"BZZOIRO_HTTP_{exc.code} {path}: {body}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                f"BZZOIRO_REQUEST_FAILED {path}: {exc}"
            ) from exc

        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("results", "player_stats", "players", "stats", "data"):
                rows = payload.get(key)
                if isinstance(rows, list):
                    return rows
        raise RuntimeError(
            f"Unexpected response shape for {path}: "
            f"{type(payload).__name__}"
        )


def discover_teams(events_dir: Path) -> set[int]:
    team_ids: set[int] = set()
    files = sorted(events_dir.glob("*.json"))
    if not files:
        raise RuntimeError(f"No event JSON files found in {events_dir}")
    for path in files:
        try:
            envelope = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Invalid event envelope {path}: {exc}") from exc
        # event_detail is used intentionally: the previous collector had a
        # stale event_list_item reference bug.
        detail = envelope.get("event_detail")
        if not isinstance(detail, (dict, list)):
            raise RuntimeError(f"Missing event_detail in {path}")
        team_ids.update(collect_team_ids(detail))
    return team_ids


def recover_season(client: BzzoiroClient, root: Path, season_key: str) -> dict[str, Any]:
    spec = SEASONS[season_key]
    season_dir = root / season_key
    events_dir = season_dir / "events"
    teams_dir = season_dir / "teams"
    teams_dir.mkdir(parents=True, exist_ok=True)

    team_ids = discover_teams(events_dir)
    if len(team_ids) != 20:
        raise RuntimeError(
            f"{spec['label']}: {len(team_ids)} unique team IDs found; "
            "expected 20. Refusing to collect an incomplete/ambiguous season."
        )

    saved = skipped = failed = 0
    errors: list[dict[str, Any]] = []
    for index, team_id in enumerate(sorted(team_ids), start=1):
        output = teams_dir / f"{team_id}_player_season_stats.json"
        if output.exists():
            skipped += 1
            print(f"[SKIP] {spec['label']} team={team_id}: file already exists")
            continue
        try:
            rows = client.get_team_player_stats(team_id, spec["season_id"])
            write_json(output, {
                "collection_status": "experimental_raw_capture",
                "source": "Bzzoiro Football API v2",
                "league_key": "italy_serie_a",
                "league_id": LEAGUE_ID,
                "season_label": spec["label"],
                "season_id": spec["season_id"],
                "team_id": team_id,
                "count": len(rows),
                "player_season_stats": clean_payload(rows),
                "excluded_from_capture": ["odds", "H2H"],
                "training_eligible_pre_match": False,
            })
            saved += 1
            print(
                f"[SAVED] {spec['label']} team={team_id} "
                f"player_rows={len(rows)} ({index}/20)"
            )
            time.sleep(REQUEST_PAUSE)
        except Exception as exc:
            failed += 1
            errors.append({"team_id": team_id, "error": str(exc)})
            write_json(season_dir / "team_player_stats_recovery_errors.json", errors)
            if "BZZOIRO_429" in str(exc):
                raise
            print(f"[ERROR] {spec['label']} team={team_id}: {exc}", file=sys.stderr)

    report = {
        "status": "COLLECTED_EXPLORATORY_NOT_CERTIFIED" if failed == 0 else "COMPLETED_WITH_ERRORS",
        "league_key": "italy_serie_a",
        "league_id": LEAGUE_ID,
        "season_label": spec["label"],
        "season_id": spec["season_id"],
        "unique_teams_from_event_details": len(team_ids),
        "saved": saved,
        "already_present": skipped,
        "failed": failed,
        "api_calls_completed_total": client.calls,
        "database_writes": False,
        "training": False,
        "odds_requested": False,
        "h2h_requested": False,
        "temporal_certification": "not_established_retrospective_aggregate",
    }
    write_json(season_dir / "team_player_stats_recovery_report.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path,
        default=Path("data/raw/bzzoiro_historical/italy_serie_a"),
        help="Italy collection root containing 2024_25/ and 2025_26/ folders",
    )
    parser.add_argument(
        "--seasons", nargs="+", choices=sorted(SEASONS),
        default=["2024_25", "2025_26"],
    )
    args = parser.parse_args()

    token = os.environ.get("BZZOIRO_API_KEY_5", "").strip()
    if not token:
        token = os.environ.get("BZZOIRO_API_KEY", "").strip()
    if not token:
        print("Missing BZZOIRO_API_KEY_5 (or BZZOIRO_API_KEY).", file=sys.stderr)
        return 2

    client = BzzoiroClient(token)
    reports = []
    try:
        for season_key in args.seasons:
            reports.append(recover_season(client, args.root, season_key))
    except Exception as exc:
        failure = {
            "status": "STOPPED",
            "error": str(exc),
            "api_calls_completed_total": client.calls,
            "database_writes": False,
            "training": False,
            "odds_requested": False,
            "h2h_requested": False,
        }
        write_json(args.root / "team_player_stats_recovery_failure.json", failure)
        print(json.dumps(failure, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    print(json.dumps({
        "status": "FINISHED",
        "api_calls_completed_total": client.calls,
        "seasons": reports,
        "database_writes": False,
        "training": False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
