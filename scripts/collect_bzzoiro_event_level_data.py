#!/usr/bin/env python3
"""Collect Bzzoiro match incidents, commentary and spatial heatmaps.

This collector is read-only: no Neon, no training, no odds and no H2H.
It deliberately does NOT label heatmap touches as passes or ball recoveries.
Bzzoiro documents incidents/commentary/heatmaps as historical REST resources;
individual pass/recovery action coordinates are only advertised for matches
with websocket_plus coverage, so those are recorded as a separate limitation.

Environment: BZZOIRO_API_KEY_5 (preferred) or BZZOIRO_API_KEY.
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

BASE = "https://sports.bzzoiro.com/api/v2"
LEAGUE_COUNTRY = "Italy"
LEAGUE_ALIASES = {"serie a"}
SEASONS = ((2023, "2023-24"), (2024, "2024-25"), (2025, "2025-26"))
PAGE_SIZE = 200
PAUSE = 0.15


class APIError(RuntimeError):
    pass


PROHIBITED_KEY = re.compile(r"(head.?to.?head|odds|cote)", re.I)


def sanitize(value: Any) -> Any:
    """Remove prohibited H2H/odds keys recursively before any archive write."""
    if isinstance(value, dict):
        return {
            key: sanitize(item)
            for key, item in value.items()
            if not PROHIBITED_KEY.search(str(key))
        }
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    return value


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean_value = sanitize(value)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(clean_value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


class Client:
    def __init__(self, token: str):
        self.token = token
        self.calls = 0

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
        url = f"{BASE}/{path.lstrip('/')}" + (f"?{query}" if query else "")
        req = urllib.request.Request(url, headers={
            "Authorization": f"Token {self.token}",
            "Accept": "application/json",
            "User-Agent": "Kenny-event-level-collector/1.0",
        })
        try:
            with urllib.request.urlopen(req, timeout=45) as res:
                result = json.loads(res.read().decode("utf-8"))
                self.calls += 1
                time.sleep(PAUSE)
                return result
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:600]
            if exc.code == 429:
                raise APIError(f"HTTP_429 retry_after={exc.headers.get('Retry-After')} path={path}") from None
            if exc.code in (403, 404, 405):
                raise APIError(f"ROUTE_UNAVAILABLE HTTP_{exc.code} path={path} body={body}") from None
            raise APIError(f"HTTP_{exc.code} path={path} body={body}") from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise APIError(f"REQUEST_FAILED path={path} type={type(exc).__name__}") from None

    def pages(self, path: str, params: dict[str, Any] | None = None):
        offset = 0
        while True:
            p = dict(params or {})
            p.update(limit=PAGE_SIZE, offset=offset)
            data = self.get(path, p)
            rows = data if isinstance(data, list) else data.get("results", []) if isinstance(data, dict) else []
            if not isinstance(rows, list):
                raise APIError(f"INVALID_PAGINATION_SHAPE path={path}")
            yield from rows
            nxt = data.get("next") if isinstance(data, dict) else None
            if nxt:
                q = urllib.parse.parse_qs(urllib.parse.urlparse(nxt).query)
                new_offset = int(q.get("offset", [offset + PAGE_SIZE])[0])
                if new_offset <= offset:
                    raise APIError(f"PAGINATION_STALLED path={path}")
                offset = new_offset
            elif len(rows) == PAGE_SIZE:
                offset += PAGE_SIZE
            else:
                break


def discover_competition(client: Client) -> tuple[int, str, dict[int, dict]]:
    matches = []
    for row in client.pages("/leagues/", {"country": LEAGUE_COUNTRY}):
        name = str(row.get("name") or row.get("short_name") or "").strip().lower()
        if name in LEAGUE_ALIASES:
            matches.append(row)
    if len(matches) != 1:
        raise APIError(f"SERIE_A_LEAGUE_AMBIGUOUS matches={[(x.get('id'), x.get('name')) for x in matches]}")
    league = matches[0]
    league_id = int(league["id"])
    raw = client.get(f"/leagues/{league_id}/seasons/")
    rows = raw.get("results", raw.get("seasons", [])) if isinstance(raw, dict) else raw
    by_year = {}
    for row in rows or []:
        try:
            by_year[int(row["year"])] = row
        except (KeyError, TypeError, ValueError):
            continue
    return league_id, str(league.get("name", "Serie A")), by_year


def unwrap_list(payload: Any, keys: tuple[str, ...]) -> list:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in keys:
            if isinstance(payload.get(key), list):
                return payload[key]
        if isinstance(payload.get("results"), list):
            return payload["results"]
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", default="data/raw/bzzoiro_event_level/italy_serie_a")
    ap.add_argument("--max-events", type=int, default=None, help="Maximum NEW matches in each selected season.")
    ap.add_argument("--seasons", nargs="+", choices=[label for _, label in SEASONS], default=[label for _, label in SEASONS], help="Season(s) to collect; defaults to all configured seasons.")
    ap.add_argument("--dry-run", action="store_true", help="Resolve fixtures only; no event subresource calls.")
    ap.add_argument("--force", action="store_true", help="Re-fetch already saved match payloads.")
    args = ap.parse_args()

    token = os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
    if not token:
        print("Missing BZZOIRO_API_KEY_5 or BZZOIRO_API_KEY; no request made.", file=sys.stderr)
        return 2

    client = Client(token)
    root = Path(args.output)
    summary = {
        "status": "running", "provider": "Bzzoiro Football API v2",
        "scope": "Italy Serie A " + ",".join(args.seasons),
        "read_only": True, "neon_writes": False, "training": False,
        "odds_requested": False, "h2h_requested": False,
        "coordinate_semantics": {
            "heatmaps": "player touch locations, NOT pass or recovery event coordinates",
            "pass_recovery_actions": "not available through the documented historical REST subresources; websocket_plus is only a coverage flag",
        },
        "seasons": [], "api_calls": 0,
    }
    try:
        league_id, league_name, seasons = discover_competition(client)
        summary["league_id"] = league_id
        summary["league_name"] = league_name

        for year, label in SEASONS:
            if label not in args.seasons:
                continue
            season = seasons.get(year)
            if not season:
                summary["seasons"].append({"season": label, "status": "season_not_found"})
                continue
            season_id = int(season["id"])
            season_dir = root / label
            events = list(client.pages("/events/", {
                "league_id": league_id, "season_id": season_id, "status": "finished",
            }))
            events = [e for e in events if str(e.get("status", "")).lower() == "finished"]
            events.sort(key=lambda x: int(x.get("id", x.get("event_id", 0))))
            season_result = {
                "season": label, "season_id": season_id, "fixtures_found": len(events),
                "saved": 0, "already_saved": 0, "route_unavailable": {},
                "incidents_records": 0, "commentary_records": 0,
                "heatmap_players": 0, "websocket_plus_matches": 0,
                "pass_recovery_action_coordinates": "NOT_COLLECTED_VIA_HISTORICAL_REST",
            }
            if args.dry_run:
                season_result["status"] = "dry_run"
                summary["seasons"].append(season_result)
                continue

            new_count = 0
            for fixture in events:
                event_id = int(fixture.get("id", fixture.get("event_id")))
                target = season_dir / f"{event_id}.json"
                if target.exists() and not args.force:
                    season_result["already_saved"] += 1
                    continue
                if args.max_events is not None and new_count >= args.max_events:
                    season_result["status"] = "paused_max_events"
                    break

                record = {
                    "collection_status": "experimental_raw_capture",
                    "source": "Bzzoiro Football API v2",
                    "event_id": event_id, "season": label,
                    "collected_at_utc": datetime.now(timezone.utc).isoformat(),
                    "fixture": fixture,
                    "incidents": None, "commentary": None, "heatmaps": None,
                    "availability": None, "route_status": {},
                }
                try:
                    detail = client.get(f"/events/{event_id}/")
                    record["event_detail"] = detail
                    record["websocket_plus"] = detail.get("websocket_plus", fixture.get("websocket_plus"))
                    record["live_websocket"] = detail.get("live_websocket", fixture.get("live_websocket"))
                    if record["websocket_plus"] is True:
                        season_result["websocket_plus_matches"] += 1
                except APIError as exc:
                    record["route_status"]["event_detail"] = str(exc)

                for name, endpoint, keys in (
                    ("incidents", "incidents", ("incidents",)),
                    ("commentary", "commentary", ("commentary",)),
                    ("heatmaps", "heatmaps", ("heatmaps", "players")),
                    ("availability", "availability", ("availability",)),
                ):
                    try:
                        payload = client.get(f"/events/{event_id}/{endpoint}/")
                        record[name] = payload
                        record["route_status"][name] = "http_ok"
                        if name == "incidents":
                            season_result["incidents_records"] += len(unwrap_list(payload, keys))
                        elif name == "commentary":
                            season_result["commentary_records"] += len(unwrap_list(payload, keys))
                        elif name == "heatmaps":
                            season_result["heatmap_players"] += len(unwrap_list(payload, keys))
                    except APIError as exc:
                        record["route_status"][name] = str(exc)
                        if "ROUTE_UNAVAILABLE" in str(exc):
                            season_result["route_unavailable"][name] = season_result["route_unavailable"].get(name, 0) + 1
                        elif "HTTP_429" in str(exc):
                            dump(target, record)
                            raise

                record["data_quality_note"] = (
                    "Incidents/commentary are event timelines. Heatmaps are player touch coordinates only. "
                    "They must not be interpreted as pass or ball-recovery action coordinates."
                )
                dump(target, record)
                season_result["saved"] += 1
                new_count += 1

            season_result.setdefault("status", "completed")
            dump(season_dir / "season_report.json", season_result)
            summary["seasons"].append(season_result)

        summary["status"] = "dry_run_completed" if args.dry_run else "collection_completed"
    except APIError as exc:
        summary["status"] = "interrupted"
        summary["error"] = str(exc)
        dump(root / "collection_report_partial.json", summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 1
    finally:
        summary["api_calls"] = client.calls

    dump(root / "collection_report.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
