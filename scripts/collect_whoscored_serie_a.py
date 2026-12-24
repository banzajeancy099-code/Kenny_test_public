#!/usr/bin/env python3
"""Permission-gated WhoScored Serie A collector.

Captures the full matchCentreData object exposed by soccerdata's documented
reader.get() path, rather than only the event list returned by read_events().
No CAPTCHA solving, access-control bypass, proxy rotation, or rate-limit evasion
is performed. A CAPTCHA/access block stops the run.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import soccerdata as sd

BLOCKED = re.compile(r"(h2h|head.?to.?head|odds|cote)", re.I)
BLOCK_MARKERS = ("captcha", "verify you are human", "checking your browser", "cloudflare")


def sanitize(value):
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items() if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(sanitize(value), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def as_records(value):
    if value is None:
        return None
    if isinstance(value, pd.DataFrame):
        return json.loads(value.to_json(orient="records", date_format="iso"))
    raise TypeError(f"Unexpected schedule type: {type(value).__name__}")


def team_formation_count(match_data):
    count = 0
    for side in ("home", "away"):
        team = match_data.get(side) or {}
        formations = team.get("formations") or []
        if isinstance(formations, list):
            count += len(formations)
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", required=True, choices=["2023-24", "2024-25", "2025-26", "2026-27"])
    parser.add_argument("--permission-confirmed", action="store_true")
    parser.add_argument("--output", default="whoscored_serie_a")
    parser.add_argument("--limit", type=int, default=0, help="Optional fixture limit for a small pilot; 0 means all.")
    args = parser.parse_args()

    if not args.permission_confirmed:
        print("STOP: confirm authorized access and retention before collecting.", file=sys.stderr)
        return 2
    if args.limit < 0:
        parser.error("--limit must be zero or greater")

    out = Path(args.output) / args.season
    report = {
        "source": "WhoScored via soccerdata",
        "league": "ITA-Serie A",
        "season": args.season,
        "authorization_confirmed_by_operator": True,
        "reader_mode": "headless; interactive CAPTCHA solver unavailable",
        "capture_unit": "full matchCentreData JSON per fixture",
        "schedule_rows": 0,
        "fixtures_attempted": 0,
        "fixtures_saved": 0,
        "event_count": 0,
        "formation_entries": 0,
        "event_type_counts": {},
        "schedule_file": None,
        "match_data_dir": None,
        "match_errors": [],
        "neon_writes": False,
        "database_writes": False,
        "training": False,
        "deployment": False,
        "odds_used": False,
        "h2h_used": False,
    }

    try:
        reader = sd.WhoScored(
            leagues="ITA-Serie A",
            seasons=args.season,
            no_cache=False,
            no_store=False,
            headless=True,
        )
        schedule = as_records(reader.read_schedule())
        if schedule is None or len(schedule) == 0:
            raise RuntimeError("BLOCKED_OR_EMPTY: schedule returned no fixtures")
        if not all(isinstance(row, dict) and row.get("game_id") is not None for row in schedule):
            raise RuntimeError("INVALID_SCHEDULE: missing game_id in one or more schedule rows")

        if args.limit:
            schedule = schedule[:args.limit]
        report["schedule_rows"] = len(schedule)
        write_json(out / "schedule.json", schedule)
        report["schedule_file"] = "schedule.json"
        report["match_data_dir"] = "match_centre"

        event_types = Counter()
        for row in schedule:
            match_id = row["game_id"]
            report["fixtures_attempted"] += 1
            url = f"https://www.whoscored.com/Matches/{match_id}/Live"
            cache_path = out / "match_centre" / f"{match_id}.json"
            try:
                # Same public matchCentreData variable used internally by
                # soccerdata.read_events(), but preserve home/away/formations too.
                stream = reader.get(
                    url,
                    cache_path,
                    var="require.config.params['args'].matchCentreData",
                )
                match_data = json.load(stream)
                if not isinstance(match_data, dict):
                    raise RuntimeError("INVALID_MATCH_DATA: matchCentreData was not a JSON object")
                events = match_data.get("events") or []
                if not isinstance(events, list):
                    raise RuntimeError("INVALID_EVENTS: events was not a list")
                report["event_count"] += len(events)
                report["formation_entries"] += team_formation_count(match_data)
                for event in events:
                    if isinstance(event, dict):
                        event_type = event.get("type")
                        if isinstance(event_type, dict):
                            event_type = event_type.get("displayName")
                        if event_type:
                            event_types[str(event_type)] += 1
                write_json(cache_path, match_data)
                report["fixtures_saved"] += 1
            except Exception as exc:
                message = str(exc)
                report["match_errors"].append({
                    "game_id": match_id,
                    "error_type": type(exc).__name__,
                    "error": message[:500],
                })
                if any(marker in message.lower() for marker in BLOCK_MARKERS):
                    report["status"] = "failed_or_blocked"
                    report["stop_reason"] = (
                        "CAPTCHA/access block detected. Stopped immediately; no solving, "
                        "proxy rotation, or access-control bypass."
                    )
                    break

        report["event_type_counts"] = dict(event_types)
        if report.get("status") != "failed_or_blocked":
            if report["fixtures_saved"] == len(schedule):
                report["status"] = "completed"
            elif report["fixtures_saved"] > 0:
                report["status"] = "partial"
            else:
                report["status"] = "failed_or_blocked"
                report["stop_reason"] = "No matchCentreData objects were saved."
    except Exception as exc:
        message = str(exc)
        report["status"] = "failed_or_blocked"
        report["error_type"] = type(exc).__name__
        report["error"] = message[:1000]
        report["captcha_or_access_block_detected"] = any(
            marker in message.lower() for marker in BLOCK_MARKERS
        )
        report["stop_reason"] = (
            "No CAPTCHA solving, access-control bypass, proxy rotation, or rate-limit evasion."
        )

    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
