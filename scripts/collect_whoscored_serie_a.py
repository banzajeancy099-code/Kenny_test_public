#!/usr/bin/env python3
"""Permission-gated WhoScored pilot collector.

Preserves full matchCentreData using soccerdata's public reader path.
A single-attempt adapter prevents soccerdata's internal CAPTCHA retries:
blocked pages stop immediately. No CAPTCHA solving, proxy rotation, stealth,
or access-control bypass is implemented.
"""
import argparse
import io
import json
import re
import sys
import time
from collections import Counter
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import pandas as pd
import soccerdata as sd

BLOCKED = re.compile(r"(h2h|head.?to.?head|odds|cote)", re.I)
BLOCK_MARKERS = ("captcha", "verify you are human", "checking your browser",
                 "cloudflare", "just a moment", "cf-challenge", "ray id:",
                 "please stand by")


class SingleAttemptWhoScored(sd.WhoScored):
    """Use soccerdata's normal page/JS extraction, but never retry a blocked request."""

    @classmethod
    def _all_leagues(cls):
        # BaseReader filters LEAGUE_DICT by cls.__name__; this subclass must
        # retain the parent WhoScored source key rather than its own class name.
        return sd.WhoScored._all_leagues()

    def _blocked_page(self):
        try:
            source = self._driver.page_source.lower()
        except Exception:
            return False
        return any(marker in source for marker in BLOCK_MARKERS)

    def _download_and_save(self, url, filepath=None, var=None):
        self._driver.get(url)
        time.sleep(max(0, int(getattr(self, "rate_limit", 5))))

        if self._blocked_page() or self._is_captcha_present():
            raise ConnectionError("CAPTCHA/access block detected; stopped after one attempt.")

        page_source = self._validate_page(url)
        if self._blocked_page() or self._is_captcha_present():
            raise ConnectionError("CAPTCHA/access block detected after page validation.")

        if var is None:
            payload = page_source.encode("utf-8")
        else:
            if not isinstance(var, str):
                raise NotImplementedError("Only one JavaScript variable is supported.")
            payload = json.dumps(
                self._driver.execute_script("return " + var)
            ).encode("utf-8")

        if not self.no_store and filepath is not None:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            filepath.write_bytes(payload)
        return io.BytesIO(payload)


def sanitize(value):
    if isinstance(value, dict):
        return {str(k): sanitize(v) for k, v in value.items()
                if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sanitize(value), ensure_ascii=False,
                               indent=2, default=str) + "\n", encoding="utf-8")


def as_records(value):
    if value is None:
        return None
    if isinstance(value, pd.DataFrame):
        return json.loads(value.to_json(orient="records", date_format="iso"))
    raise TypeError("Unexpected schedule type: " + type(value).__name__)


def formation_audit(match_data):
    result = {"home": 0, "away": 0, "with_positions": 0}
    for side in ("home", "away"):
        formations = ((match_data.get(side) or {}).get("formations") or [])
        if isinstance(formations, list):
            result[side] = len(formations)
            result["with_positions"] += sum(
                isinstance(item, dict) and bool(item.get("formationPositions"))
                for item in formations
            )
    return result


def event_audit(events):
    coordinate_rows = 0
    timed_rows = 0
    types = Counter()
    for event in events:
        if not isinstance(event, dict):
            continue
        if event.get("x") is not None and event.get("y") is not None:
            coordinate_rows += 1
        if event.get("expandedMinute") is not None or event.get("expanded_minute") is not None:
            timed_rows += 1
        kind = event.get("type")
        if isinstance(kind, dict):
            kind = kind.get("displayName")
        if kind:
            types[str(kind)] += 1
    return coordinate_rows, timed_rows, types


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", required=True,
                        choices=["2023-24", "2024-25", "2025-26", "2026-27"])
    parser.add_argument("--permission-confirmed", action="store_true")
    parser.add_argument("--output", default="whoscored_serie_a")
    parser.add_argument("--limit", type=int, default=3,
                        help="Pilot fixture limit; 3 by default. Zero means all.")
    args = parser.parse_args()

    if not args.permission_confirmed:
        print("STOP: confirm authorized access and retention before collecting.",
              file=sys.stderr)
        return 2
    if args.limit < 0:
        parser.error("--limit must be zero or greater")

    out = Path(args.output) / args.season
    try:
        try:
            package_version = version("soccerdata")
        except PackageNotFoundError:
            package_version = "unknown"

        report = {
            "source": "WhoScored via soccerdata public page data",
            "league": "ITA-Serie A",
            "season": args.season,
            "soccerdata_version": package_version,
            "authorization_confirmed_by_operator": True,
            "request_policy": "single attempt per page; stop on CAPTCHA/access block",
            "cache_policy": "fresh requests; no cached match payload accepted",
            "schedule_rows": 0,
            "fixtures_attempted": 0,
            "fixtures_saved": 0,
            "event_count": 0,
            "event_rows_with_xy": 0,
            "event_rows_with_expanded_minute": 0,
            "formation_entries": 0,
            "home_formation_entries": 0,
            "away_formation_entries": 0,
            "formations_with_positions": 0,
            "event_type_counts": {},
            "schedule_file": None,
            "match_data_dir": "match_centre",
            "match_errors": [],
            "database_writes": False,
            "neon_writes": False,
            "training": False,
            "deployment": False,
            "odds_used": False,
            "h2h_used": False,
        }

        available_leagues = SingleAttemptWhoScored.available_leagues()
        if "ITA-Serie A" not in available_leagues:
            raise RuntimeError(
                "WHOSCORED_LEAGUE_CONFIG_MISSING: ITA-Serie A unavailable; "
                f"available={available_leagues}"
            )
        reader = SingleAttemptWhoScored(
            leagues="ITA-Serie A", seasons=args.season,
            no_cache=True, no_store=False, headless=True,
        )
        schedule = as_records(reader.read_schedule())
        if not schedule:
            raise RuntimeError("BLOCKED_OR_EMPTY: schedule returned no fixtures")
        if not all(isinstance(row, dict) and row.get("game_id") is not None
                   for row in schedule):
            raise RuntimeError("INVALID_SCHEDULE: game_id missing")

        if args.limit:
            schedule = schedule[:args.limit]
        report["schedule_rows"] = len(schedule)
        write_json(out / "schedule.json", schedule)
        report["schedule_file"] = "schedule.json"

        event_types = Counter()
        for row in schedule:
            match_id = row["game_id"]
            report["fixtures_attempted"] += 1
            cache_path = out / "match_centre" / (str(match_id) + ".json")
            try:
                stream = reader.get(
                    "https://www.whoscored.com/Matches/" + str(match_id) + "/Live",
                    cache_path,
                    var="require.config.params['args'].matchCentreData",
                    no_cache=True,
                )
                match_data = json.load(stream)
                if not isinstance(match_data, dict):
                    raise RuntimeError("INVALID_MATCH_DATA: expected JSON object")
                if not match_data.get("home") or not match_data.get("away"):
                    raise RuntimeError("INVALID_MATCH_DATA: home/away objects missing")
                events = match_data.get("events")
                if not isinstance(events, list) or not events:
                    raise RuntimeError("INVALID_EVENTS: missing, invalid, or empty events")

                xy, timed, types = event_audit(events)
                formations = formation_audit(match_data)
                report["event_count"] += len(events)
                report["event_rows_with_xy"] += xy
                report["event_rows_with_expanded_minute"] += timed
                report["home_formation_entries"] += formations["home"]
                report["away_formation_entries"] += formations["away"]
                report["formation_entries"] += formations["home"] + formations["away"]
                report["formations_with_positions"] += formations["with_positions"]
                event_types.update(types)
                write_json(cache_path, match_data)
                report["fixtures_saved"] += 1
            except Exception as exc:
                message = str(exc)
                report["match_errors"].append({
                    "game_id": match_id,
                    "error_type": type(exc).__name__,
                    "error": message[:500],
                })
                report["status"] = "failed_or_blocked"
                report["captcha_or_access_block_detected"] = any(
                    marker in message.lower() for marker in BLOCK_MARKERS)
                report["stop_reason"] = (
                    "Stopped on first fixture error; no retry, CAPTCHA solving, "
                    "proxy rotation, or access-control bypass."
                )
                break

        report["event_type_counts"] = dict(event_types)
        if report.get("status") != "failed_or_blocked":
            report["status"] = (
                "completed" if report["fixtures_saved"] == len(schedule)
                else "partial" if report["fixtures_saved"] else "failed_or_blocked"
            )
    except Exception as exc:
        message = str(exc)
        report = {
            "source": "WhoScored via soccerdata public page data",
            "season": args.season,
            "status": "failed_or_blocked",
            "error_type": type(exc).__name__,
            "error": message[:1000],
            "captcha_or_access_block_detected": any(
                marker in message.lower() for marker in BLOCK_MARKERS),
            "stop_reason": "Single attempt only; no CAPTCHA solving or access-control bypass.",
            "database_writes": False,
            "neon_writes": False,
            "training": False,
            "deployment": False,
            "odds_used": False,
            "h2h_used": False,
        }

    write_json(out / "report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("status") == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
