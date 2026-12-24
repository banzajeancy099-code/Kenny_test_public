#!/usr/bin/env python3
"""Permission-gated WhoScored Serie A season collector.

This collector uses the public soccerdata WhoScored adapter. Run only where
automated access and retention are authorized by the data owner. It does not
circumvent CAPTCHAs, access controls, blocks, or rate limits.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import soccerdata as sd

BLOCKED = re.compile(r"(h2h|head.?to.?head|odds|cote)", re.I)

def sanitize(value):
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items() if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value

def dump_payload(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(value, "to_json"):
        # Preserve event columns/records while ensuring excluded fields are removed.
        records = json.loads(value.to_json(orient="records", date_format="iso"))
    elif hasattr(value, "to_dict"):
        records = value.to_dict(orient="records")
    else:
        records = value
    path.write_text(json.dumps(sanitize(records), ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return len(records) if isinstance(records, list) else 1

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--season", required=True, choices=["2023-24", "2024-25", "2025-26", "2026-27"])
    p.add_argument("--permission-confirmed", action="store_true")
    p.add_argument("--output", default="whoscored_serie_a")
    args = p.parse_args()
    if not args.permission_confirmed:
        print("STOP: confirm authorized access and retention before collecting.", file=sys.stderr)
        return 2

    season = args.season
    year = int(season[:4])
    out = Path(args.output) / season
    report = {
        "source": "WhoScored via soccerdata",
        "league": "ITA-Serie A",
        "season": season,
        "authorization_confirmed_by_operator": True,
        "schedule_rows": 0,
        "event_rows_or_items": 0,
        "schedule_file": None,
        "events_file": None,
        "neon_writes": False,
        "database_writes": False,
        "training": False,
        "deployment": False,
        "odds_used": False,
        "h2h_used": False,
    }
    try:
        reader = sd.WhoScored(leagues="ITA-Serie A", seasons=year, no_cache=False, no_store=False)
        schedule = reader.read_schedule()
        report["schedule_rows"] = len(schedule)
        report["schedule_file"] = "schedule.json"
        dump_payload(out / "schedule.json", schedule)

        # Fetch raw provider event payloads for all fixtures in the selected season.
        events = reader.read_events(output_fmt="raw", on_error="raise")
        report["event_rows_or_items"] = dump_payload(out / "events_raw.json", events)
        report["events_file"] = "events_raw.json"
        report["status"] = "completed"
    except Exception as exc:
        report["status"] = "failed_or_blocked"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["stop_reason"] = "No bypass or proxy rotation is attempted."
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "completed" else 1

if __name__ == "__main__":
    raise SystemExit(main())
