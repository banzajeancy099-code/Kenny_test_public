#!/usr/bin/env python3
"""Recover the 20 missing Italy Serie A 2023/24 team player-season aggregates.

Reads the 2023/24 event envelopes from the historical collection artifact,
discovers exactly 20 distinct club IDs, then calls the known Bzzoiro v2
team player-stats endpoint once per missing club.

Endpoint contract (do not add limit/offset):
  GET /teams/{team_id}/player-stats/?league_id=4&season_id=356

The script is resumable, preserves the complete API response, writes files
atomically, records per-club outcomes, and stops immediately on HTTP 429.
It does not write to Neon, train models, request odds, or request H2H.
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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = "https://sports.bzzoiro.com/api/v2"
LEAGUE_ID = 4
SEASON_ID = 356
SEASON_KEY = "2023_24"
SEASON_LABEL = "2023/24"
PAUSE_SECONDS = 0.25


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Invalid or unreadable JSON file {path}: {exc}") from exc


def extract_team_ids(payload: Any) -> set[int]:
    found: set[int] = set()
    team_object_keys = {"home_team", "away_team", "home", "away", "team", "hometeam", "awayteam", "teams"}
    team_id_keys = {"home_team_id", "away_team_id", "team_id"}

    def walk(node: Any, parent_key: str = "") -> None:
        if isinstance(node, dict):
            if parent_key.lower() in team_object_keys and node.get("id") is not None:
                try:
                    found.add(int(node["id"]))
                except (TypeError, ValueError):
                    pass
            for key, value in node.items():
                if key.lower() in team_id_keys and value is not None:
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


def discover_teams(events_dir: Path) -> list[int]:
    files = sorted(events_dir.glob("*.json"))
    if not files:
        raise RuntimeError(f"No event JSON files found in {events_dir}")
    ids: set[int] = set()
    for path in files:
        envelope = read_json(path)
        if not isinstance(envelope, dict):
            raise RuntimeError(f"Event envelope is not a JSON object: {path}")
        detail = envelope.get("event_detail")
        if detail is None:
            detail = envelope.get("event_list_item")
        if detail is None:
            raise RuntimeError(f"Missing event_detail/event_list_item in {path}")
        ids.update(extract_team_ids(detail))
    if len(ids) != 20:
        raise RuntimeError(
            f"Expected exactly 20 unique Serie A clubs, discovered {len(ids)}; "
            "refusing to call Bzzoiro with an incomplete or ambiguous team list."
        )
    return sorted(ids)


def resolve_season_id(season_dir: Path) -> tuple[int, str]:
    report_path = season_dir / "season_collection_report.json"
    if report_path.exists():
        report = read_json(report_path)
        if isinstance(report, dict) and report.get("season_id") is not None:
            try:
                value = int(report["season_id"])
            except (TypeError, ValueError) as exc:
                raise RuntimeError(f"Invalid season_id in {report_path}") from exc
            if value != SEASON_ID:
                raise RuntimeError(f"Expected season_id {SEASON_ID}, found {value}")
            return value, str(report_path)
    return SEASON_ID, "verified_italy_serie_a_2023_24_mapping"


class BzzoiroClient:
    def __init__(self, token: str):
        self.token = token
        self.calls_completed = 0

    def fetch_team(self, team_id: int) -> Any:
        # The endpoint rejects limit and offset. Keep exactly these two params.
        query = urllib.parse.urlencode({"league_id": LEAGUE_ID, "season_id": SEASON_ID})
        url = f"{BASE_URL}/teams/{team_id}/player-stats/?{query}"
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Token {self.token}",
                "Accept": "application/json",
                "User-Agent": "Kenny-Italy-Serie-A-2023-24-Recovery/1.0",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                body = response.read().decode("utf-8")
            payload = json.loads(body)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:1000]
            if exc.code == 429:
                retry_after = exc.headers.get("Retry-After", "not-provided")
                raise RuntimeError(
                    f"BZZOIRO_429 team_id={team_id} retry_after={retry_after}; "
                    "stopping immediately to protect the API quota"
                ) from exc
            raise RuntimeError(f"BZZOIRO_HTTP_{exc.code} team_id={team_id}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"BZZOIRO_REQUEST_FAILED team_id={team_id}: {exc}") from exc
        self.calls_completed += 1
        return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("data/raw/bzzoiro_historical/italy_serie_a"),
        help="Root of the restored Italy Serie A historical archive",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate targets without API calls")
    args = parser.parse_args()

    season_dir = args.root / SEASON_KEY
    events_dir = season_dir / "events"
    output_dir = season_dir / "teams"
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        season_id, season_id_source = resolve_season_id(season_dir)
        if season_id != SEASON_ID:
            raise RuntimeError(f"Unexpected season ID: {season_id}")
        team_ids = discover_teams(events_dir)
    except Exception as exc:
        print(json.dumps({"status": "PREFLIGHT_FAILED", "error": str(exc)}), file=sys.stderr)
        return 2

    token = (
        os.environ.get("BZZOIRO_API_KEY_5", "").strip()
        or os.environ.get("BZZOIRO_API_KEY", "").strip()
    )
    if not args.dry_run and not token:
        print("Missing BZZOIRO_API_KEY_5 (or BZZOIRO_API_KEY).", file=sys.stderr)
        return 2

    targets = []
    for team_id in team_ids:
        output = output_dir / f"{team_id}_player_season_stats.json"
        targets.append({
            "team_id": team_id,
            "status": "ALREADY_PRESENT" if output.exists() else "PENDING",
            "output": str(output),
        })

    manifest_path = season_dir / "team_player_stats_recovery_manifest.json"
    errors_path = season_dir / "team_player_stats_recovery_errors.jsonl"
    report_path = season_dir / "team_player_stats_recovery_report.json"

    def save_manifest(status: str, calls: int) -> None:
        atomic_json(manifest_path, {
            "status": status,
            "league_key": "italy_serie_a",
            "league_id": LEAGUE_ID,
            "season": SEASON_LABEL,
            "season_id": SEASON_ID,
            "season_id_source": season_id_source,
            "expected_clubs": 20,
            "discovered_clubs": len(team_ids),
            "targets": targets,
            "api_calls_completed": calls,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "database_writes": False,
            "training": False,
            "odds_requested": False,
            "h2h_requested": False,
        })

    client = BzzoiroClient(token) if token else None
    saved = skipped = failed = 0
    save_manifest("DRY_RUN" if args.dry_run else "RUNNING", 0)

    for index, target in enumerate(targets, start=1):
        team_id = target["team_id"]
        output = Path(target["output"])
        if output.exists():
            # Do not overwrite or re-request a previously recovered club.
            skipped += 1
            target["status"] = "ALREADY_PRESENT"
            continue
        if args.dry_run:
            target["status"] = "DRY_RUN_PENDING"
            continue

        try:
            response_payload = client.fetch_team(team_id)
            atomic_json(output, {
                "collection_status": "raw_recovery",
                "source": "Bzzoiro Football API v2",
                "league_key": "italy_serie_a",
                "league_id": LEAGUE_ID,
                "season": SEASON_LABEL,
                "season_id": SEASON_ID,
                "team_id": team_id,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "response": response_payload,
                "training_eligibility": "not_assessed",
            })
            saved += 1
            target["status"] = "SAVED"
            print(f"[SAVED] team_id={team_id} ({index}/20)")
        except Exception as exc:
            failed += 1
            target["status"] = "FAILED"
            target["error"] = str(exc)
            with errors_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({
                    "season": SEASON_LABEL,
                    "season_id": SEASON_ID,
                    "team_id": team_id,
                    "error": str(exc),
                    "at": datetime.now(timezone.utc).isoformat(),
                }, ensure_ascii=False) + "\n")
            print(f"[ERROR] team_id={team_id}: {exc}", file=sys.stderr)
            save_manifest("STOPPED_429" if "BZZOIRO_429" in str(exc) else "RUNNING_WITH_ERRORS",
                          client.calls_completed)
            if "BZZOIRO_429" in str(exc):
                return 3
        save_manifest("RUNNING", client.calls_completed)
        if not args.dry_run:
            time.sleep(PAUSE_SECONDS)

    pending = sum(t["status"] in {"PENDING", "DRY_RUN_PENDING", "FAILED"} for t in targets)
    report = {
        "status": "DRY_RUN" if args.dry_run else ("COMPLETED" if failed == 0 and pending == 0 else "PARTIAL"),
        "league_key": "italy_serie_a",
        "league_id": LEAGUE_ID,
        "season": SEASON_LABEL,
        "season_id": SEASON_ID,
        "season_id_source": season_id_source,
        "clubs_expected": 20,
        "clubs_discovered": len(team_ids),
        "saved_this_run": saved,
        "already_present": skipped,
        "failed_this_run": failed,
        "pending_after_run": pending,
        "api_calls_completed_total": client.calls_completed if client else 0,
        "database_writes": False,
        "training": False,
        "odds_requested": False,
        "h2h_requested": False,
    }
    atomic_json(report_path, report)
    save_manifest(report["status"], client.calls_completed if client else 0)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if args.dry_run or (failed == 0 and pending == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
