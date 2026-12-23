#!/usr/bin/env python3
"""
Read-only Bzzoiro audit for Serie A fixtures and fixture-change history.

IMPORTANT API LIMIT:
  /api/v2/fixtures/changes/ accepts `since` only up to 7 days back.
  Its change log started when that endpoint shipped. It cannot reconstruct 2023-24,
  2024-25 or 2025-26 changes retrospectively. This script therefore:
    1) archives the current event rows for each supplied season_id;
    2) queries the change feed for the most recent <=7 days only;
    3) preserves raw API responses and writes normalized CSV/JSONL outputs.
No odds endpoints, database writes, training, or changes to existing archives.

Python 3.9+, standard library only.
Token: BZZOIRO_API_KEY environment variable.
Example:
  export BZZOIRO_API_KEY='...'
  python scripts/audits/bzzoiro_serie_a_fixture_changes.py \
    --league-id 85 \
    --season-id 2023-24=SEASON_ID_1 \
    --season-id 2024-25=SEASON_ID_2 \
    --season-id 2025-26=SEASON_ID_3

The league and season IDs must be verified from Bzzoiro; the script deliberately
does not guess them. API v2 timestamps are retained as returned (UTC ISO-8601).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

BASE_URL = "https://sports.bzzoiro.com/api/v2"
EXPECTED_SEASONS = ("2023-24", "2024-25", "2025-26")
USER_AGENT = "Kenny-Bzzoiro-Fixture-Audit/1.0"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include a timezone: " + value)
    return parsed.astimezone(timezone.utc)


def request_json(url: str, token: str, retries: int = 4) -> Dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "sports.bzzoiro.com":
        raise ValueError("Refusing non-Bzzoiro URL: " + url)

    headers = {
        "Authorization": "Token " + token,
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    for attempt in range(retries):
        req = Request(url, headers=headers, method="GET")
        try:
            with urlopen(req, timeout=45) as response:
                payload = response.read().decode("utf-8")
                data = json.loads(payload)
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object from " + url)
                return data
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:1000]
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                retry_after = exc.headers.get("Retry-After")
                delay = int(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                print("HTTP", exc.code, "- retry in", delay, "seconds", file=sys.stderr)
                time.sleep(delay)
                continue
            raise RuntimeError("HTTP %s for %s: %s" % (exc.code, url, body)) from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt >= retries - 1:
                raise RuntimeError("Request failed for %s: %s" % (url, exc)) from exc
            time.sleep(2 ** attempt)
    raise RuntimeError("Request failed after retries: " + url)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def paginated_events(
    token: str, league_id: int, season_id: int, season_label: str,
    raw_dir: Path, page_size: int, pause: float,
) -> List[Dict[str, Any]]:
    offset = 0
    page_no = 0
    collected: List[Dict[str, Any]] = []
    while True:
        query = urlencode({
            "league_id": league_id,
            "season_id": season_id,
            "limit": page_size,
            "offset": offset,
        })
        url = BASE_URL + "/events/?" + query
        data = request_json(url, token)
        save_json(raw_dir / "events" / season_label / ("page_%04d.json" % page_no), data)

        rows = data.get("results")
        if rows is None:
            # Defensive fallback for APIs returning a bare list under another key.
            rows = data.get("events", [])
        if not isinstance(rows, list):
            raise RuntimeError("Unexpected events response shape for " + season_label)

        for row in rows:
            if isinstance(row, dict):
                item = dict(row)
                item["_kenny_season"] = season_label
                item["_kenny_season_id"] = season_id
                collected.append(item)

        print("%s: page %d -> %d rows (total collected %d)" %
              (season_label, page_no + 1, len(rows), len(collected)))
        next_url = data.get("next")
        if next_url:
            # We construct offset pagination ourselves; next is only used as a
            # stop/continue signal to avoid following an untrusted URL.
            offset += len(rows)
            page_no += 1
            time.sleep(pause)
            continue
        if len(rows) == page_size:
            offset += len(rows)
            page_no += 1
            time.sleep(pause)
            continue
        break
    return collected


def event_record(row: Dict[str, Any]) -> Dict[str, Any]:
    home = row.get("home_team")
    away = row.get("away_team")
    if isinstance(home, dict):
        home = home.get("name") or home.get("title")
    if isinstance(away, dict):
        away = away.get("name") or away.get("title")
    return {
        "season": row.get("_kenny_season"),
        "season_id": row.get("_kenny_season_id"),
        "event_id": row.get("id") or row.get("event_id"),
        "round_number": row.get("round_number"),
        "stage": row.get("stage"),
        "home_team": home or row.get("home"),
        "away_team": away or row.get("away"),
        "event_date": row.get("event_date") or row.get("date"),
        "status": row.get("status"),
        "replaced_by": row.get("replaced_by"),
        "source_updated_at": row.get("updated_at"),
    }


def write_csv(path: Path, rows: Iterable[Dict[str, Any]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def fetch_changes(
    token: str, league_id: int, since: datetime, until: datetime,
    raw_dir: Path, page_limit: int, pause: float,
) -> List[Dict[str, Any]]:
    changes: List[Dict[str, Any]] = []
    cursor = since
    page_no = 0
    while cursor < until:
        query = urlencode({
            "league_id": league_id,
            "change": "kickoff,status",
            "since": iso_z(cursor),
            "limit": page_limit,
        })
        url = BASE_URL + "/fixtures/changes/?" + query
        data = request_json(url, token)
        save_json(raw_dir / "changes" / ("page_%04d.json" % page_no), data)

        batch = data.get("changes", [])
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected fixture changes response shape")
        changes.extend(item for item in batch if isinstance(item, dict))

        response_until = data.get("until")
        truncated = bool(data.get("truncated"))
        if truncated:
            if not batch:
                raise RuntimeError("API says truncated but returned no changes; refusing to skip data")
            last_changed = max(
                (parse_iso(str(item["changed_at"])) for item in batch if item.get("changed_at")),
                default=None,
            )
            if last_changed is None or last_changed <= cursor:
                raise RuntimeError("Cannot safely advance truncated change-feed cursor")
            cursor = last_changed
        elif response_until:
            next_cursor = parse_iso(str(response_until))
            if next_cursor <= cursor:
                break
            cursor = next_cursor
        else:
            break

        page_no += 1
        time.sleep(pause)
        if page_no > 100:
            raise RuntimeError("Safety stop: more than 100 change-feed pages")
    return changes


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive Bzzoiro Serie A fixtures and recent schedule changes.")
    parser.add_argument("--league-id", type=int, help="Verified Bzzoiro Serie A league ID; otherwise discovered from Bzzoiro.")
    parser.add_argument("--season-id", action="append", default=[], metavar="LABEL=ID",
                        help="Optional verified season ID override; repeat for target seasons.")
    parser.add_argument("--out", default="data/training/italy/bzzoiro_fixture_changes",
                        help="Output root; defaults to the isolated Bzzoiro audit folder.")
    parser.add_argument("--changes-since", help="ISO timestamp; must be within the last 7 days.")
    parser.add_argument("--page-size", type=int, default=200)
    parser.add_argument("--change-page-limit", type=int, default=500)
    parser.add_argument("--pause", type=float, default=0.35)
    args = parser.parse_args()

    token = os.environ.get("BZZOIRO_API_KEY")
    if not token:
        parser.error("Set BZZOIRO_API_KEY in the environment; never put the token in this script.")

    season_map: Dict[str, int] = {}
    for raw in args.season_id:
        if "=" not in raw:
            parser.error("--season-id must use LABEL=ID")
        label, raw_id = raw.split("=", 1)
        if label not in EXPECTED_SEASONS:
            parser.error("Unexpected season label: " + label)
        if label in season_map:
            parser.error("Duplicate season label: " + label)
        try:
            season_map[label] = int(raw_id)
        except ValueError:
            parser.error("Season ID must be an integer: " + raw_id)
    league_id = args.league_id
    if league_id is None or set(season_map) != set(EXPECTED_SEASONS):
        leagues_data = request_json(BASE_URL + "/leagues/?" + urlencode({"country": "Italy", "limit": 200, "offset": 0}), token)
        league_rows = leagues_data.get("results", leagues_data.get("leagues", []))
        matches = [x for x in league_rows if isinstance(x, dict)
                   and str(x.get("name", "")).strip().casefold() == "serie a"
                   and str(x.get("country", "")).strip().casefold() in ("italy", "italia", "it")]
        if league_id is None:
            if len(matches) != 1:
                raise RuntimeError("Could not uniquely resolve Italy Serie A: " + json.dumps(matches, ensure_ascii=False))
            league_id = int(matches[0]["id"])
        # The seasons subresource returns the complete season list and accepts
        # no query parameters (unlike /leagues/ and /events/).
        seasons_data = request_json(BASE_URL + "/leagues/%d/seasons/" % league_id, token)
        season_rows = seasons_data.get("results", seasons_data.get("seasons", []))
        for row in season_rows:
            if not isinstance(row, dict):
                continue
            year = str(row.get("year", ""))
            label = next((s for s in EXPECTED_SEASONS if year == s[:4]), None)
            if label is None:
                name = str(row.get("name", ""))
                label = next((s for s in EXPECTED_SEASONS if s in name or s.replace("-", "/") in name), None)
            if label and label not in season_map and row.get("id") is not None:
                season_map[label] = int(row["id"])
    if set(season_map) != set(EXPECTED_SEASONS):
        raise RuntimeError("Could not resolve all target season IDs: " + json.dumps(season_map, sort_keys=True))

    if not (1 <= args.page_size <= 200):
        parser.error("--page-size must be between 1 and 200")
    if not (1 <= args.change_page_limit <= 500):
        parser.error("--change-page-limit must be between 1 and 500")

    end = utc_now()
    start = parse_iso(args.changes_since) if args.changes_since else end - timedelta(days=7)
    if start > end:
        parser.error("--changes-since cannot be in the future")
    if end - start > timedelta(days=7):
        parser.error("Bzzoiro caps fixture-change history at 7 days; choose a more recent --changes-since")

    out = Path(args.out)
    raw_dir = out / "raw_api"
    out.mkdir(parents=True, exist_ok=True)

    run_meta = {
        "run_started_at": iso_z(end),
        "api_base": BASE_URL,
        "league_id": league_id,
        "season_ids": season_map,
        "changes_since": iso_z(start),
        "changes_until_requested": iso_z(end),
        "read_only": True,
        "odds_endpoints_called": False,
        "database_writes": False,
        "training_started": False,
        "historical_change_feed_limit_days": 7,
    }
    save_json(out / "run_manifest.json", run_meta)

    all_events: List[Dict[str, Any]] = []
    for season in EXPECTED_SEASONS:
        rows = paginated_events(
            token, league_id, season_map[season], season,
            raw_dir, args.page_size, args.pause,
        )
        all_events.extend(event_record(row) for row in rows)

    event_fields = [
        "season", "season_id", "event_id", "round_number", "stage",
        "home_team", "away_team", "event_date", "status", "replaced_by",
        "source_updated_at",
    ]
    write_csv(out / "bzzoiro_events_current.csv", all_events, event_fields)

    changes = fetch_changes(
        token, league_id, start, end, raw_dir,
        args.change_page_limit, args.pause,
    )
    change_fields = [
        "change", "changed_at", "event_id", "league_id", "home_team",
        "away_team", "event_date", "old_value", "new_value",
    ]
    write_csv(out / "bzzoiro_fixture_changes_recent.csv", changes, change_fields)
    with (out / "bzzoiro_fixture_changes_recent.jsonl").open("w", encoding="utf-8") as handle:
        for item in changes:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

    by_season: Dict[str, int] = {season: 0 for season in EXPECTED_SEASONS}
    for row in all_events:
        if row["season"] in by_season:
            by_season[row["season"]] += 1

    report = {
        **run_meta,
        "events_returned_total": len(all_events),
        "events_by_season": by_season,
        "fixture_change_rows_in_recent_window": len(changes),
        "historical_change_coverage": "NOT_AVAILABLE_FROM_THIS_ENDPOINT_BEFORE_ITS_LAUNCH",
        "first_official_schedule_certified": False,
        "notes": [
            "Current event_date is a current API snapshot, not proof of the first official schedule.",
            "The change feed is limited to the last 7 days and only records changes since the endpoint launched.",
            "replaced_by links postponed rows to replacement fixtures; retain both rows.",
            "No historical schedule changes are inferred when absent from the feed.",
            "Compare event IDs and team identities with the independent 1,140-row archive before reconciliation.",
        ],
    }
    save_json(out / "audit_report.json", report)

    print("\nAUDIT COMPLETE")
    print("Events:", len(all_events), by_season)
    print("Recent change rows:", len(changes))
    print("Output:", out)
    print("Historical changes for the three past seasons: NOT RETRIEVABLE from this feed.")
    print("No training, Neon write, odds request, or source archive modification.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        raise SystemExit(1)
