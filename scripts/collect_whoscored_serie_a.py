#!/usr/bin/env python3
"""Permission-gated WhoScored Serie A collector with fail-closed diagnostics.

This adapter does not bypass CAPTCHAs, access controls, blocks, or rate limits.
The Selenium reader runs headless so no interactive CAPTCHA solver can be used.
A blocked/empty response is recorded as a failure, never as an empty season.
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


def sanitize(value):
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items() if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def to_records(value):
    """Convert supported soccerdata values without iterating over None."""
    if value is None:
        return None
    if isinstance(value, pd.DataFrame):
        return json.loads(value.to_json(orient="records", date_format="iso"))
    if hasattr(value, "to_dict") and not isinstance(value, (dict, list)):
        try:
            return value.to_dict(orient="records")
        except TypeError:
            return value.to_dict()
    return value


def count_events(payload):
    if payload is None:
        return 0, 0
    if isinstance(payload, dict):
        game_count = 0
        event_count = 0
        for events in payload.values():
            if isinstance(events, list):
                game_count += 1
                event_count += len(events)
        return game_count, event_count
    if isinstance(payload, list):
        return 1, len(payload)
    return 0, 0


def event_schema(payload):
    keys = Counter()
    if isinstance(payload, dict):
        values = payload.values()
    elif isinstance(payload, list):
        values = [payload]
    else:
        values = []
    for group in values:
        if isinstance(group, list):
            for event in group:
                if isinstance(event, dict):
                    keys.update(event.keys())
        elif isinstance(group, dict):
            keys.update(group.keys())
    return sorted(keys)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(sanitize(value), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", required=True, choices=["2023-24", "2024-25", "2025-26", "2026-27"])
    parser.add_argument("--permission-confirmed", action="store_true")
    parser.add_argument("--output", default="whoscored_serie_a")
    args = parser.parse_args()

    if not args.permission_confirmed:
        print("STOP: confirm authorized access and retention before collecting.", file=sys.stderr)
        return 2

    out = Path(args.output) / args.season
    report = {
        "source": "WhoScored via soccerdata",
        "league": "ITA-Serie A",
        "season": args.season,
        "authorization_confirmed_by_operator": True,
        "headless_no_interactive_captcha_solver": True,
        "schedule_rows": 0,
        "event_games": 0,
        "event_count": 0,
        "event_schema_keys": [],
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
        reader = sd.WhoScored(
            leagues="ITA-Serie A",
            seasons=args.season,
            no_cache=False,
            no_store=False,
            headless=True,
        )

        schedule = to_records(reader.read_schedule())
        if schedule is None:
            raise RuntimeError("BLOCKED_OR_EMPTY: read_schedule returned None")
        if isinstance(schedule, list) and len(schedule) == 0:
            raise RuntimeError("BLOCKED_OR_EMPTY: schedule contained zero rows")
        if not isinstance(schedule, list):
            raise TypeError(f"Unexpected schedule type: {type(schedule).__name__}")

        report["schedule_rows"] = len(schedule)
        write_json(out / "schedule.json", schedule)
        report["schedule_file"] = "schedule.json"

        events = reader.read_events(output_fmt="raw", on_error="raise")
        if events is None:
            raise RuntimeError("BLOCKED_OR_EMPTY: read_events returned None")
        game_count, event_count = count_events(events)
        if game_count == 0 or event_count == 0:
            raise RuntimeError("BLOCKED_OR_EMPTY: no event records returned")

        report["event_games"] = game_count
        report["event_count"] = event_count
        report["event_schema_keys"] = event_schema(events)
        write_json(out / "events_raw.json", events)
        report["events_file"] = "events_raw.json"
        report["status"] = "completed"
    except Exception as exc:
        message = str(exc)
        captcha_markers = ("captcha", "verify you are human", "checking your browser", "cloudflare")
        report["status"] = "failed_or_blocked"
        report["failure_class"] = type(exc).__name__
        report["error"] = message[:1000]
        report["captcha_or_access_block_detected"] = any(
            marker in message.lower() for marker in captcha_markers
        )
        report["stop_reason"] = (
            "No CAPTCHA solving, access-control bypass, proxy rotation, or rate-limit evasion is attempted."
        )

    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
