#!/usr/bin/env python3
"""Collect missing historical KTE data from Bzzoiro into resumable JSONL/JSON files.

Read-only API collector. It never writes to Neon, never trains a model, never
requests odds or H2H, and removes odds/H2H keys from every saved API payload.
Raw API responses are retained otherwise. A per-event checkpoint makes reruns
idempotent and allows collection to resume after quota/rate-limit interruptions.

Environment:
  BZZOIRO_API_KEY_5 (preferred) or BZZOIRO_API_KEY (fallback)

Examples:
  python scripts/collect_bzzoiro_historical_coverage.py --output data/raw/bzzoiro_historical --dry-run
  # Default: Italy Serie A only. Other leagues require explicit --targets.
  python scripts/collect_bzzoiro_historical_coverage.py --output data/raw/bzzoiro_historical --max-events 5
  python scripts/collect_bzzoiro_historical_coverage.py --output data/raw/bzzoiro_historical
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
from datetime import date
from pathlib import Path
from typing import Any

BASE_URL = "https://sports.bzzoiro.com/api/v2"
PAGE_SIZE = 200
REQUEST_PAUSE = 0.20
TARGETS = (
    {"key": "greece_super_league_1", "country": "Greece", "aliases": ("super league 1",), "calendar": "europe"},
    {"key": "italy_serie_a", "country": "Italy", "aliases": ("serie a",), "calendar": "europe"},
    {"key": "japan_j1", "country": "Japan", "aliases": ("j1 league",), "calendar": "japan"},
    {"key": "turkey_1_lig", "country": "Turkey", "aliases": ("1.lig", "1. lig", "trendyol 1. lig"), "calendar": "europe"},
)
EUROPE_SEASONS = (
    ("2023/24", 2023, "2023-07-01", "2024-06-30"),
    ("2024/25", 2024, "2024-07-01", "2025-06-30"),
    ("2025/26", 2025, "2025-07-01", "2026-06-30"),
)
JAPAN_SEASONS = tuple((str(y), y, f"{y}-01-01", f"{y}-12-31") for y in (2023, 2024, 2025))


def safe_slug(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_") or "unknown"


def clean_payload(value: Any) -> Any:
    """Drop odds and H2H recursively; keep other original source fields untouched."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            token = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if "odds" in token or "cote" in token or token in {"h2h", "headtohead", "head_to_head"}:
                continue
            out[key] = clean_payload(item)
        return out
    if isinstance(value, list):
        return [clean_payload(item) for item in value]
    return value


class BzzoiroClient:
    def __init__(self, token: str):
        self.token = token
        self.calls = 0

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        req = urllib.request.Request(url, headers={
            "Authorization": f"Token {self.token}",
            "Accept": "application/json",
            "User-Agent": "Kenny-KTE-historical-collector/1.0",
        })
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
                self.calls += 1
                time.sleep(REQUEST_PAUSE)
                return payload
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:1500]
            retry_after = exc.headers.get("Retry-After")
            if exc.code == 429:
                raise RuntimeError(
                    f"BZZOIRO_429 retry_after={retry_after or 'unknown'} "
                    f"response={body}. Stop and resume later; do not loop on exhausted quota."
                ) from exc
            raise RuntimeError(f"BZZOIRO_HTTP_{exc.code} {path}: {body}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"BZZOIRO_REQUEST_FAILED {path}: {exc}") from exc

    def pages(self, path: str, params: dict[str, Any] | None = None):
        offset = 0
        while True:
            page_params = dict(params or {})
            page_params.update({"limit": PAGE_SIZE, "offset": offset})
            data = self.get(path, page_params)
            if isinstance(data, list):
                rows, next_url = data, None
            elif isinstance(data, dict):
                rows = data.get("results")
                if rows is None:
                    rows = (data.get("transfers") or data.get("events") or data.get("leagues")
                            or data.get("seasons") or data.get("stats") or data.get("player_stats")
                            or data.get("players") or data.get("team_stats") or data.get("statistics") or [])
                next_url = data.get("next")
            else:
                raise RuntimeError(f"Unexpected paginated response for {path}: {type(data).__name__}")
            if not isinstance(rows, list):
                raise RuntimeError(f"Missing result list for {path}")
            for row in rows:
                yield row
            if next_url:
                # API's documented offset pagination; derive next offset safely.
                parsed = urllib.parse.urlparse(next_url)
                q = urllib.parse.parse_qs(parsed.query)
                next_offset = int(q.get("offset", [offset + PAGE_SIZE])[0])
                if next_offset <= offset:
                    raise RuntimeError(f"Pagination did not advance for {path}")
                offset = next_offset
            elif len(rows) >= PAGE_SIZE:
                offset += PAGE_SIZE
            else:
                break


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_json(path: Path, default: Any):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default



def collect_player_ids(payload: Any) -> set[int]:
    """Find player identifiers only in player-specific fields/objects."""
    found: set[int] = set()
    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key in ("player_id", "participant_id"):
                value = node.get(key)
                if value is not None:
                    try:
                        found.add(int(value))
                    except (TypeError, ValueError):
                        pass
            player = node.get("player")
            if isinstance(player, dict) and player.get("id") is not None:
                try:
                    found.add(int(player["id"]))
                except (TypeError, ValueError):
                    pass
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(payload)
    return found


def collect_team_ids(payload: Any) -> set[int]:
    """Find team identifiers from explicit team fields, not arbitrary object IDs."""
    found: set[int] = set()
    team_object_keys = {"home_team", "away_team", "home", "away", "team", "hometeam", "awayteam", "teams"}
    team_id_keys = {"home_team_id", "away_team_id", "team_id"}
    def walk(node: Any, parent_key: str = "") -> None:
        if isinstance(node, dict):
            if parent_key.lower() in team_object_keys:
                value = node.get("id")
                if value is not None:
                    try:
                        found.add(int(value))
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

def discover_league(client: BzzoiroClient, target: dict[str, Any]) -> dict[str, Any]:
    matches = []
    for league in client.pages("/leagues/", {"country": target["country"]}):
        name = str(league.get("name") or league.get("short_name") or "").strip().lower()
        if name in target["aliases"]:
            matches.append(league)
    if len(matches) != 1:
        choices = [{"id": x.get("id"), "name": x.get("name")} for x in matches]
        raise RuntimeError(
            f"Expected exactly one league for {target['key']} ({target['country']}); "
            f"found {len(matches)}: {choices}. Add explicit disambiguation; do not guess."
        )
    return matches[0]


def discover_seasons(client: BzzoiroClient, league_id: int) -> dict[int, dict[str, Any]]:
    data = client.get(f"/leagues/{league_id}/seasons/")
    if isinstance(data, dict):
        rows = data.get("results") or data.get("seasons") or []
    elif isinstance(data, list):
        rows = data
    else:
        rows = []
    result = {}
    for row in rows:
        try:
            year = int(row.get("year"))
        except (TypeError, ValueError):
            continue
        result[year] = row
    return result


def season_specs(target: dict[str, Any]):
    return JAPAN_SEASONS if target["calendar"] == "japan" else EUROPE_SEASONS


def collect_target(client: BzzoiroClient, target: dict[str, Any], root: Path,
                   max_events: int | None, dry_run: bool) -> dict[str, Any]:
    league = discover_league(client, target)
    league_id = int(league["id"])
    seasons = discover_seasons(client, league_id)
    report: dict[str, Any] = {
        "target": target["key"], "league_id": league_id,
        "league_name": league.get("name"), "seasons": [],
    }
    print(f"[LEAGUE] {target['key']} id={league_id} name={league.get('name')}")
    for label, year, date_from, date_to in season_specs(target):
        season = seasons.get(year)
        if not season:
            report["seasons"].append({"label": label, "year": year, "status": "season_not_found"})
            print(f"  [MISSING SEASON] {label} year={year}")
            continue
        season_id = int(season["id"])
        season_dir = root / target["key"] / safe_slug(label)
        events_dir = season_dir / "events"
        events = list(client.pages("/events/", {
            "league_id": league_id, "season_id": season_id, "status": "finished",
        }))
        # Only finished league matches are collected for historical results and longitudinal records.
        events = [e for e in events if str(e.get("status", "")).lower() == "finished"]
        event_ids = []
        for event in events:
            event_id = event.get("id") or event.get("event_id")
            if event_id is not None:
                event_ids.append(int(event_id))
        event_ids = sorted(set(event_ids))
        season_dir.mkdir(parents=True, exist_ok=True)
        season_report = {
            "label": label, "year": year, "season_id": season_id,
            "api_event_count": len(event_ids), "saved": 0, "already_saved": 0,
            "failed": 0, "date_from": date_from, "date_to": date_to,
        }
        write_json(season_dir / "season_collection_report.json", season_report)
        print(f"  [SEASON] {label} season_id={season_id} events={len(event_ids)}")
        if dry_run:
            season_report["status"] = "dry_run_only"
            report["seasons"].append(season_report)
            continue
        player_ids: set[int] = set()
        team_ids: set[int] = set()
        for event_id in event_ids:
            event_path = events_dir / f"{event_id}.json"
            if event_path.exists():
                season_report["already_saved"] += 1
                envelope = load_json(event_path, {})
                player_ids.update(collect_player_ids(envelope.get("player_match_stats")))
                team_ids.update(collect_team_ids(envelope.get("event_list_item")))
                team_ids.update(collect_team_ids(envelope.get("event_detail")))
                continue
            if max_events is not None and season_report["saved"] >= max_events:
                season_report["status"] = "paused_max_events"
                break
            try:
                detail = client.get(f"/events/{event_id}/")
                match_stats = client.get(f"/events/{event_id}/stats/")
                player_stats = client.get(f"/events/{event_id}/player-stats/")
                envelope = {
                    "collection_status": "experimental_raw_capture",
                    "source": "Bzzoiro Football API v2",
                    "league_key": target["key"],
                    "league_id": league_id,
                    "league_name": league.get("name"),
                    "season_label": label,
                    "season_year": year,
                    "season_id": season_id,
                    "event_id": event_id,
                    "collected_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "event_list_item": clean_payload(event),
                    "event_detail": clean_payload(detail),
                    "team_match_stats": clean_payload(match_stats),
                    "player_match_stats": clean_payload(player_stats),
                    "excluded_from_capture": ["odds", "H2H"],
                }
                write_json(event_path, envelope)
                player_ids.update(collect_player_ids(player_stats))
                team_ids.update(collect_team_ids(event))
                team_ids.update(collect_team_ids(detail))
                season_report["saved"] += 1
                write_json(season_dir / "season_collection_report.json", season_report)
            except Exception as exc:
                season_report["failed"] += 1
                error_path = season_dir / "collection_errors.jsonl"
                error_path.parent.mkdir(parents=True, exist_ok=True)
                with error_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"event_id": event_id, "error": str(exc)}, ensure_ascii=False) + "\n")
                write_json(season_dir / "season_collection_report.json", season_report)
                if "BZZOIRO_429" in str(exc):
                    season_report["status"] = "paused_rate_or_quota_limit"
                    write_json(season_dir / "season_collection_report.json", season_report)
                    raise

        # Enrich match-level player rows with per-player season match logs and
        # collect team-scoped player season totals. Smoke tests skip these stages.
        if max_events is None:
            player_dir = season_dir / "players"
            team_dir = season_dir / "teams"
            player_dir.mkdir(parents=True, exist_ok=True)
            team_dir.mkdir(parents=True, exist_ok=True)
            player_saved = player_existing = player_failed = 0
            for player_id in sorted(player_ids):
                player_path = player_dir / f"{player_id}_match_log.json"
                if player_path.exists():
                    player_existing += 1
                    continue
                try:
                    rows = list(client.pages(f"/players/{player_id}/stats/", {"season_id": season_id}))
                    write_json(player_path, {
                        "collection_status": "experimental_raw_capture",
                        "source": "Bzzoiro Football API v2",
                        "league_key": target["key"], "league_id": league_id,
                        "season_label": label, "season_id": season_id,
                        "player_id": player_id, "count": len(rows),
                        "match_log": clean_payload(rows),
                        "excluded_from_capture": ["odds", "H2H"],
                    })
                    player_saved += 1
                except Exception as exc:
                    player_failed += 1
                    error_path = season_dir / "collection_errors.jsonl"
                    with error_path.open("a", encoding="utf-8") as stream:
                        stream.write(json.dumps({"player_id": player_id, "error": str(exc)}, ensure_ascii=False) + "\n")
                    if "BZZOIRO_429" in str(exc):
                        season_report["status"] = "paused_rate_or_quota_limit"
                        raise
            team_saved = team_existing = team_failed = 0
            # Italy 2023/24 team-level player season totals were already collected
            # from Bzzoiro (20 clubs; included in the 2023/24 player-impact audit).
            # Do not spend quota fetching the same season aggregate endpoint again.
            reuse_existing_team_stats = (
                target["key"] == "italy_serie_a" and year == 2023
            )
            if reuse_existing_team_stats:
                team_existing = len(team_ids)
                print(
                    f"  [REUSE EXTERNAL COVERAGE] team player season stats "
                    f"already collected for Italy 2023/24; skipping "
                    f"{len(team_ids)} team endpoint requests"
                )
            else:
                for team_id in sorted(team_ids):
                    team_path = team_dir / f"{team_id}_player_season_stats.json"
                    if team_path.exists():
                        team_existing += 1
                        continue
                    try:
                        rows = list(client.pages(f"/teams/{team_id}/player-stats/", {"season_id": season_id}))
                        write_json(team_path, {
                            "collection_status": "experimental_raw_capture",
                            "source": "Bzzoiro Football API v2",
                            "league_key": target["key"], "league_id": league_id,
                            "season_label": label, "season_id": season_id,
                            "team_id": team_id, "count": len(rows),
                            "player_season_stats": clean_payload(rows),
                            "excluded_from_capture": ["odds", "H2H"],
                        })
                        team_saved += 1
                    except Exception as exc:
                        team_failed += 1
                        error_path = season_dir / "collection_errors.jsonl"
                        with error_path.open("a", encoding="utf-8") as stream:
                            stream.write(json.dumps({"team_id": team_id, "error": str(exc)}, ensure_ascii=False) + "\\n")
                        if "BZZOIRO_429" in str(exc):
                            season_report["status"] = "paused_rate_or_quota_limit"
                            raise
                team_path = team_dir / f"{team_id}_player_season_stats.json"
                if team_path.exists():
                    team_existing += 1
                    continue
                try:
                    rows = list(client.pages(f"/teams/{team_id}/player-stats/", {"season_id": season_id}))
                    write_json(team_path, {
                        "collection_status": "experimental_raw_capture",
                        "source": "Bzzoiro Football API v2",
                        "league_key": target["key"], "league_id": league_id,
                        "season_label": label, "season_id": season_id,
                        "team_id": team_id, "count": len(rows),
                        "player_season_stats": clean_payload(rows),
                        "excluded_from_capture": ["odds", "H2H"],
                    })
                    team_saved += 1
                except Exception as exc:
                    team_failed += 1
                    error_path = season_dir / "collection_errors.jsonl"
                    with error_path.open("a", encoding="utf-8") as stream:
                        stream.write(json.dumps({"team_id": team_id, "error": str(exc)}, ensure_ascii=False) + "\n")
                    if "BZZOIRO_429" in str(exc):
                        season_report["status"] = "paused_rate_or_quota_limit"
                        raise
            season_report.update({
                "unique_player_ids_from_match_stats": len(player_ids),
                "player_match_logs_saved": player_saved,
                "player_match_logs_already_saved": player_existing,
                "player_match_logs_failed": player_failed,
                "team_ids_from_matches": len(team_ids),
                "team_player_season_stats_saved": team_saved,
                "team_player_season_stats_already_saved": team_existing,
                "team_player_season_stats_failed": team_failed,
            })
            write_json(season_dir / "season_collection_report.json", season_report)
        # transfers are independent and checkpointed once per competition-season
        transfer_path = season_dir / "transfers.json"
        if not transfer_path.exists():
            transfer_rows = list(client.pages("/transfers/", {
                "league_id": league_id, "date_from": date_from, "date_to": date_to,
            }))
            write_json(transfer_path, {
                "collection_status": "experimental_raw_capture",
                "source": "Bzzoiro Football API v2",
                "league_key": target["key"], "league_id": league_id,
                "season_label": label, "date_from": date_from, "date_to": date_to,
                "count": len(transfer_rows),
                "transfers": clean_payload(transfer_rows),
                "excluded_from_capture": ["odds", "H2H"],
            })
            season_report["transfers"] = len(transfer_rows)
        else:
            season_report["transfers"] = "already_saved"
        season_report.setdefault("status", "completed")
        write_json(season_dir / "season_collection_report.json", season_report)
        report["seasons"].append(season_report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/raw/bzzoiro_historical")
    parser.add_argument("--max-events", type=int, default=None,
                        help="Maximum NEW events per league-season; useful for a smoke test.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Resolve league/season IDs and count events without downloading details.")
    parser.add_argument("--targets", nargs="*", choices=[x["key"] for x in TARGETS],
                        default=["italy_serie_a"])
    args = parser.parse_args()
    token = os.environ.get("BZZOIRO_API_KEY_5") or os.environ.get("BZZOIRO_API_KEY")
    if not token:
        print("Missing BZZOIRO_API_KEY_5 or BZZOIRO_API_KEY; no request made.", file=sys.stderr)
        return 2
    root = Path(args.output)
    root.mkdir(parents=True, exist_ok=True)
    client = BzzoiroClient(token)
    reports = []
    try:
        for target in TARGETS:
            if target["key"] not in args.targets:
                continue
            reports.append(collect_target(client, target, root, args.max_events, args.dry_run))
    except Exception as exc:
        write_json(root / "collection_report_partial.json", {
            "status": "interrupted", "api_calls": client.calls,
            "reports": reports, "error": str(exc),
        })
        print(f"[STOP] {exc}", file=sys.stderr)
        return 1
    has_errors = any(
        season.get("failed", 0) or season.get("player_match_logs_failed", 0) or season.get("team_player_season_stats_failed", 0)
        for league_report in reports for season in league_report.get("seasons", [])
    )
    write_json(root / "collection_report.json", {
        "status": "dry_run" if args.dry_run else ("completed_with_errors" if has_errors else "collection_completed"),
        "api_calls": client.calls, "reports": reports,
        "notes": [
            "No Neon writes; no training; no odds/H2H requested or stored.",
            "Files are resumable; existing event files are skipped.",
            "A 429 stops collection. Resume later; do not retry exhausted daily quota.",
            "Default target is Italy Serie A only; use --targets to select other leagues explicitly.",
            "Full mode also collects per-player season match logs and team-scoped player season totals.",
            "Player/team enrichment is skipped when --max-events is set for a smoke test.",
            "Japan uses calendar seasons; Greece, Italy and Turkey use July-June seasons.",
            "This is an experimental collection, not a certification or production dataset.",
        ],
    })
    print(f"[DONE] api_calls={client.calls} report={root / 'collection_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
