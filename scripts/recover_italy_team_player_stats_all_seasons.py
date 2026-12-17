#!/usr/bin/env python3
"""Recover Italy Serie A team-scoped player-season aggregates for 2023/24–2025/26.

Scope:
- 2023/24: all 20 clubs (the 20 earlier collection responses whose files were
  absent from the delivered archive).
- 2024/25 and 2025/26: all 40 club-season pairs (42 historical error rows,
  deduplicated to 40 unique pairs).

Input: existing match envelopes under:
  <root>/<season_key>/events/*.json
Optional existing per-season report supplies the authoritative season_id.
Fallback IDs are 356, 357, 358 respectively; the script records which source
was used. It refuses to proceed unless exactly 20 distinct club IDs are found
for each season.

Bzzoiro endpoint contract learned from the previous recovery:
  GET /teams/{team_id}/player-stats/?league_id=4&season_id=<id>
Do NOT add limit/offset: this endpoint rejects those parameters.

Resumable and read-only: existing output files are skipped; each successful
response is atomically saved. HTTP 429 stops immediately. No Neon, training,
odds, H2H, imputation, or production actions.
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
    "2023_24": {"label": "2023/24", "fallback_season_id": 356},
    "2024_25": {"label": "2024/25", "fallback_season_id": 357},
    "2025_26": {"label": "2025/26", "fallback_season_id": 358},
}
PAUSE_SECONDS = 0.25


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read valid JSON from {path}: {exc}") from exc


def strip_excluded(value: Any) -> Any:
    """Remove odds/H2H keys recursively while preserving other source fields."""
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            token = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if "odds" in token or "cote" in token or token in {"h2h", "headtohead"}:
                continue
            result[key] = strip_excluded(item)
        return result
    if isinstance(value, list):
        return [strip_excluded(item) for item in value]
    return value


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


def discover_team_ids(events_dir: Path) -> set[int]:
    files = sorted(events_dir.glob("*.json"))
    if not files:
        raise RuntimeError(f"No match-envelope JSON files found in {events_dir}")
    ids: set[int] = set()
    for path in files:
        envelope = load_json(path, {})
        if not isinstance(envelope, dict):
            raise RuntimeError(f"Invalid event envelope shape: {path}")
        detail = envelope.get("event_detail")
        if detail is None:
            # Older envelopes may carry the teams only in the event list item.
            detail = envelope.get("event_list_item")
        if detail is None:
            raise RuntimeError(f"No event_detail/event_list_item in {path}")
        ids.update(extract_team_ids(detail))
    if len(ids) != 20:
        raise RuntimeError(
            f"{events_dir}: found {len(ids)} unique team IDs, expected exactly 20; "
            "refusing to guess or collect an incomplete season."
        )
    return ids


def resolve_season_id(season_dir: Path, spec: dict[str, Any]) -> tuple[int, str]:
    report_path = season_dir / "season_collection_report.json"
    report = load_json(report_path, {})
    candidate = report.get("season_id") if isinstance(report, dict) else None
    if candidate is not None:
        try:
            return int(candidate), f"season_collection_report:{report_path}"
        except (TypeError, ValueError):
            raise RuntimeError(f"Invalid season_id in {report_path}: {candidate!r}")
    return int(spec["fallback_season_id"]), "script_fallback_mapping"


class BzzoiroClient:
    def __init__(self, token: str):
        self.token = token
        self.calls = 0

    def team_player_stats(self, team_id: int, season_id: int) -> list[Any]:
        # Exact known-good query contract: league_id + season_id ONLY.
        query = urllib.parse.urlencode({"league_id": LEAGUE_ID, "season_id": season_id})
        endpoint = f"{BASE_URL}/teams/{team_id}/player-stats/?{query}"
        request = urllib.request.Request(endpoint, headers={
            "Authorization": f"Token {self.token}",
            "Accept": "application/json",
            "User-Agent": "Kenny-Italy-Player-Season-Recovery/1.0",
        })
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
                    f"retry_after={retry_after}; stopped without retry"
                ) from exc
            raise RuntimeError(f"BZZOIRO_HTTP_{exc.code} team={team_id}: {body}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"BZZOIRO_REQUEST_FAILED team={team_id}: {exc}") from exc

        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("results", "player_stats", "players", "stats", "data"):
                if isinstance(payload.get(key), list):
                    return payload[key]
        raise RuntimeError(
            f"Unexpected response shape for team={team_id}: {type(payload).__name__}"
        )


def recover_one_season(client: BzzoiroClient, root: Path, season_key: str,
                       dry_run: bool) -> dict[str, Any]:
    spec = SEASONS[season_key]
    season_dir = root / season_key
    team_ids = sorted(discover_team_ids(season_dir / "events"))
    season_id, season_id_source = resolve_season_id(season_dir, spec)
    output_dir = season_dir / "teams"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 2024/25 and 2025/26 were already recovered successfully in GitHub
    # Actions run 49889088657 (20 + 20 files, artifact 17039559991).
    # Require that artifact to be restored into --root before permitting any
    # continuation for those seasons, otherwise this script could duplicate
    # 40 API requests merely because the artifact is not present locally.
    existing_team_files = list(output_dir.glob("*_player_season_stats.json"))
    if season_key in {"2024_25", "2025_26"} and not existing_team_files:
        raise RuntimeError(
            f"{spec['label']}: 20 team aggregates were already recovered "
            "successfully in workflow run 49889088657 (artifact 17039559991). "
            f"Restore that artifact under {season_dir} before continuing; "
            "refusing to re-download the season."
        )

    targets = []
    for team_id in team_ids:
        output = output_dir / f"{team_id}_player_season_stats.json"
        targets.append({
            "team_id": team_id,
            "season_id": season_id,
            "status": "ALREADY_PRESENT" if output.exists() else "PENDING",
            "output": str(output),
        })

    manifest_path = season_dir / "team_player_stats_recovery_manifest.json"
    atomic_json(manifest_path, {
        "league_key": "italy_serie_a",
        "league_id": LEAGUE_ID,
        "season": spec["label"],
        "season_id": season_id,
        "season_id_source": season_id_source,
        "expected_unique_clubs": 20,
        "targets": targets,
        "dry_run": dry_run,
        "database_writes": False,
        "training": False,
        "odds_requested": False,
        "h2h_requested": False,
    })

    saved = skipped = failed = 0
    errors_path = season_dir / "team_player_stats_recovery_errors.jsonl"
    for index, target in enumerate(targets, start=1):
        team_id = target["team_id"]
        output = Path(target["output"])
        if output.exists():
            skipped += 1
            target["status"] = "ALREADY_PRESENT"
            continue
        if dry_run:
            target["status"] = "DRY_RUN_PENDING"
            continue
        try:
            rows = client.team_player_stats(team_id, season_id)
            atomic_json(output, {
                "collection_status": "raw_recovery",
                "source": "Bzzoiro Football API v2",
                "league_key": "italy_serie_a",
                "league_id": LEAGUE_ID,
                "season_label": spec["label"],
                "season_id": season_id,
                "team_id": team_id,
                "count": len(rows),
                "player_season_stats": strip_excluded(rows),
                "excluded_from_capture": ["odds", "H2H"],
                "training_eligibility": "not_assessed",
            })
            saved += 1
            target["status"] = "SAVED"
            print(f"[SAVED] {spec['label']} team_id={team_id} rows={len(rows)} ({index}/20)")
            time.sleep(PAUSE_SECONDS)
        except Exception as exc:
            failed += 1
            target["status"] = "FAILED"
            target["error"] = str(exc)
            with errors_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({
                    "season": spec["label"], "season_id": season_id,
                    "team_id": team_id, "error": str(exc),
                }, ensure_ascii=False) + "\n")
            print(f"[ERROR] {spec['label']} team_id={team_id}: {exc}", file=sys.stderr)
            if "BZZOIRO_429" in str(exc):
                atomic_json(manifest_path, {"season": spec["label"], "season_id": season_id,
                    "targets": targets, "status": "STOPPED_429", "api_calls_completed": client.calls})
                raise
        atomic_json(manifest_path, {
            "league_key": "italy_serie_a", "league_id": LEAGUE_ID,
            "season": spec["label"], "season_id": season_id,
            "season_id_source": season_id_source, "expected_unique_clubs": 20,
            "targets": targets, "dry_run": False,
            "api_calls_completed": client.calls,
            "database_writes": False, "training": False,
            "odds_requested": False, "h2h_requested": False,
        })

    report = {
        "status": "DRY_RUN" if dry_run else ("COMPLETED" if failed == 0 else "COMPLETED_WITH_ERRORS"),
        "league_key": "italy_serie_a", "league_id": LEAGUE_ID,
        "season": spec["label"], "season_id": season_id,
        "season_id_source": season_id_source,
        "clubs_expected": 20, "clubs_discovered": len(team_ids),
        "saved_this_run": saved, "already_present": skipped,
        "failed_this_run": failed, "pending_after_run": sum(t["status"] in {"PENDING", "DRY_RUN_PENDING", "FAILED"} for t in targets),
        "api_calls_completed_total": client.calls,
        "database_writes": False, "training": False,
        "odds_requested": False, "h2h_requested": False,
    }
    atomic_json(season_dir / "team_player_stats_recovery_report.json", report)
    atomic_json(manifest_path, {
        "league_key": "italy_serie_a", "league_id": LEAGUE_ID,
        "season": spec["label"], "season_id": season_id,
        "season_id_source": season_id_source, "expected_unique_clubs": 20,
        "targets": targets, "report": report,
    })
    print(json.dumps(report, ensure_ascii=False))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path,
        default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    parser.add_argument("--seasons", nargs="+", choices=sorted(SEASONS),
        default=["2023_24"])
    parser.add_argument("--dry-run", action="store_true",
        help="Build/verify the 60-pair manifest without calling Bzzoiro.")
    args = parser.parse_args()

    token = os.environ.get("BZZOIRO_API_KEY_5", "").strip() or os.environ.get("BZZOIRO_API_KEY", "").strip()
    if not args.dry_run and not token:
        print("Missing BZZOIRO_API_KEY_5 (or BZZOIRO_API_KEY).", file=sys.stderr)
        return 2

    client = BzzoiroClient(token) if token else None
    all_reports = []
    try:
        for season_key in args.seasons:
            all_reports.append(recover_one_season(client, args.root, season_key, args.dry_run))
    except Exception as exc:
        failure = {
            "status": "STOPPED", "error": str(exc),
            "api_calls_completed_total": client.calls if client else 0,
            "database_writes": False, "training": False,
            "odds_requested": False, "h2h_requested": False,
        }
        atomic_json(args.root / "team_player_stats_recovery_failure.json", failure)
        print(json.dumps(failure, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({
        "status": "DRY_RUN_COMPLETE" if args.dry_run else "COLLECTION_COMPLETE",
        "seasons": all_reports,
        "api_calls_completed_total": client.calls if client else 0,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
