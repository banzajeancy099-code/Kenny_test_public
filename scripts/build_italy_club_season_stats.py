#!/usr/bin/env python3
"""Build complete retrospective club-season statistics for Italy Serie A.

Bzzoiro has no dedicated club-season aggregate endpoint: this script rebuilds
club season totals from finished league matches and /events/{id}/stats/.
It can optionally recover missing match envelopes/stat payloads from Bzzoiro.

No odds/H2H, friendlies/cups, Neon writes, training, or deployment.
Null source values stay null and each statistic keeps its own denominator.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

BASE = "https://sports.bzzoiro.com/api/v2"
LEAGUE_ID = 4
SEASONS = {
    "2023_24": {"label": "2023/24", "id": 356, "expected_matches": 380},
    "2024_25": {"label": "2024/25", "id": 357, "expected_matches": 380},
    "2025_26": {"label": "2025/26", "id": 358, "expected_matches": 380},
}
PAUSE = 0.25
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")


def clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()
                if not any(x in re.sub(r"[^a-z0-9_]", "", str(k).lower())
                           for x in FORBIDDEN)}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def request_json(token: str, path: str, params: dict[str, Any] | None = None) -> Any:
    query = urllib.parse.urlencode(params or {})
    url = BASE + path + (("?" + query) if query else "")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Token {token}", "Accept": "application/json",
        "User-Agent": "Kenny-KTE-Club-Season-Stats/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:1000]
        if exc.code == 429:
            raise RuntimeError(
                f"BZZOIRO_429 code/quota or burst limit; Retry-After="
                f"{exc.headers.get('Retry-After', 'unknown')}. Stop; resume later."
            ) from exc
        raise RuntimeError(f"BZZOIRO_HTTP_{exc.code} {path}: {body}") from exc


def pages(token: str, path: str, params: dict[str, Any]):
    offset = 0
    while True:
        data = request_json(token, path, {**params, "limit": 200, "offset": offset})
        if isinstance(data, list):
            rows, next_url = data, None
        else:
            rows = data.get("results", []) if isinstance(data, dict) else []
            next_url = data.get("next") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise RuntimeError(f"Unexpected pagination response at {path}")
        yield from rows
        if next_url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(next_url).query)
            new_offset = int(q.get("offset", [offset + len(rows)])[0])
            if new_offset <= offset:
                raise RuntimeError(f"Pagination did not advance at {path}")
            offset = new_offset
        elif len(rows) == 200:
            offset += 200
        else:
            break
        time.sleep(PAUSE)


def team_side(detail: dict[str, Any], side: str) -> tuple[int, str]:
    # Bzzoiro event_detail uses *_team_id for the numeric ID and *_team
    # as a plain string name (e.g. "Frosinone"), not always a nested object.
    obj = detail.get(f"{side}_team")
    if isinstance(obj, dict):
        name = obj.get("name") or obj.get("short_name")
        obj_id = obj.get("id")
    else:
        name = obj if isinstance(obj, str) else None
        obj_id = None
    team_id = detail.get(f"{side}_team_id", detail.get(f"{side}_id", obj_id))
    if team_id is None:
        raise ValueError(f"Cannot identify {side} team ID in event_detail")
    if not name:
        name = detail.get(f"{side}_team_name") or str(team_id)
    return int(team_id), str(name)


def score(detail: dict[str, Any], side: str):
    for key in (f"{side}_score", f"{side}_goals"):
        value = detail.get(key)
        if value is not None:
            try:
                return int(value)
            except (TypeError, ValueError):
                pass
    result = detail.get("result")
    if isinstance(result, dict) and result.get(side) is not None:
        return int(result[side])
    return None


def numeric_leaves(obj: Any, prefix: str = "") -> dict[str, float | int | None]:
    out = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)):
                out[name] = value
            elif value is None:
                out[name] = None
            elif isinstance(value, dict):
                out.update(numeric_leaves(value, name))
    return out


def side_stats(payload: Any, side: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    stats = payload.get("stats", payload)
    if isinstance(stats, dict) and isinstance(stats.get(side), dict):
        return stats[side]
    return {}


def write_json(path: Path, data: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def recover_events(token: str, season_dir: Path, season_id: int) -> dict[str, int]:
    events_dir = season_dir / "events"
    events_dir.mkdir(parents=True, exist_ok=True)
    api_events = list(pages(token, "/events/", {
        "league_id": LEAGUE_ID, "season_id": season_id, "status": "finished"
    }))
    api_ids = sorted({int(e.get("id") or e.get("event_id")) for e in api_events
                      if e.get("id") or e.get("event_id")})
    saved = existing = failed = 0
    for index, event_id in enumerate(api_ids, 1):
        path = events_dir / f"{event_id}.json"
        if path.exists():
            try:
                envelope = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                envelope = {}
            stats_ok = (
                bool(side_stats(envelope.get("team_match_stats"), "home"))
                and bool(side_stats(envelope.get("team_match_stats"), "away"))
            )
            if stats_ok and envelope.get("event_detail"):
                existing += 1
                continue
        try:
            detail = request_json(token, f"/events/{event_id}/")
            stats = request_json(token, f"/events/{event_id}/stats/")
            envelope = {
                "collection_status": "experimental_raw_capture",
                "source": "Bzzoiro Football API v2",
                "league_key": "italy_serie_a", "league_id": LEAGUE_ID,
                "season_id": season_id, "event_id": event_id,
                "collected_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "event_detail": clean(detail), "team_match_stats": clean(stats),
                "excluded_from_capture": ["odds", "H2H"],
            }
            write_json(path, envelope)
            saved += 1
            print(f"[RECOVERED] event={event_id} ({index}/{len(api_ids)})")
            time.sleep(PAUSE)
        except Exception as exc:
            failed += 1
            print(f"[ERROR] event={event_id}: {exc}", file=sys.stderr)
            if "BZZOIRO_429" in str(exc):
                raise
    return {"api_finished_events": len(api_ids), "recovered": saved,
            "already_complete": existing, "failed": failed}


def aggregate_season(season_dir: Path, season_key: str, out_root: Path) -> dict[str, Any]:
    events_dir = season_dir / "events"
    files = sorted(events_dir.glob("*.json"))
    teams: dict[int, dict[str, Any]] = {}
    errors = []
    seen_events = set()
    forbidden_found = set()

    for path in files:
        try:
            env = json.loads(path.read_text(encoding="utf-8"))
            event_id = int(env.get("event_id") or path.stem)
            if event_id in seen_events:
                errors.append({"file": path.name, "error": "duplicate_event_id"})
                continue
            seen_events.add(event_id)
            detail = env.get("event_detail")
            stats_payload = env.get("team_match_stats")
            if not isinstance(detail, dict):
                errors.append({"event_id": event_id, "error": "missing_event_detail"})
                continue
            if not isinstance(stats_payload, dict):
                errors.append({"event_id": event_id, "error": "missing_team_match_stats"})
                continue
            home_id, home_name = team_side(detail, "home")
            away_id, away_name = team_side(detail, "away")
            for side, team_id, name, opponent_id, opponent, gf, ga in (
                ("home", home_id, home_name, away_id, away_name, score(detail, "home"), score(detail, "away")),
                ("away", away_id, away_name, home_id, home_name, score(detail, "away"), score(detail, "home")),
            ):
                rec = teams.setdefault(team_id, {
                    "team_id": team_id, "team_name": name, "matches": 0,
                    "wins": 0, "draws": 0, "losses": 0, "points": 0,
                    "goals_for": 0, "goals_against": 0, "goal_difference": 0,
                    "clean_sheets": 0, "stat_sums": defaultdict(float),
                    "stat_counts": defaultdict(int), "stat_nulls": defaultdict(int),
                    "match_records": [],
                })
                rec["matches"] += 1
                if gf is not None and ga is not None:
                    rec["goals_for"] += gf
                    rec["goals_against"] += ga
                    rec["goal_difference"] += gf - ga
                    rec["clean_sheets"] += int(ga == 0)
                    if gf > ga:
                        rec["wins"] += 1; rec["points"] += 3
                    elif gf == ga:
                        rec["draws"] += 1; rec["points"] += 1
                    else:
                        rec["losses"] += 1
                raw = side_stats(stats_payload, side)
                for key in raw:
                    if any(x in re.sub(r"[^a-z0-9_]", "", key.lower()) for x in FORBIDDEN):
                        forbidden_found.add(key)
                flat = numeric_leaves(raw)
                for key, value in flat.items():
                    if value is None:
                        rec["stat_nulls"][key] += 1
                    else:
                        rec["stat_sums"][key] += value
                        rec["stat_counts"][key] += 1
                rec["match_records"].append({
                    "event_id": event_id, "opponent_team_id": opponent_id,
                    "venue": side, "goals_for": gf, "goals_against": ga,
                    "stats": clean(raw),
                })
        except Exception as exc:
            errors.append({"file": path.name, "error": str(exc)})

    out_dir = out_root / season_key
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries = []
    for team_id, rec in sorted(teams.items()):
        sums = dict(rec.pop("stat_sums"))
        counts = dict(rec.pop("stat_counts"))
        nulls = dict(rec.pop("stat_nulls"))
        averages = {k: (sums[k] / counts[k] if counts[k] else None) for k in sums}
        rec["team_stats"] = {
            "sum": sums, "average": averages, "reported_matches": counts,
            "null_matches": nulls,
        }
        rec["points_per_match"] = rec["points"] / rec["matches"] if rec["matches"] else None
        rec["goals_for_per_match"] = rec["goals_for"] / rec["matches"] if rec["matches"] else None
        rec["goals_against_per_match"] = rec["goals_against"] / rec["matches"] if rec["matches"] else None
        write_json(out_dir / f"{team_id}_club_season_stats.json", {
            "status": "RETROSPECTIVE_DESCRIPTIVE_NOT_TRAINING",
            "league_key": "italy_serie_a", "league_id": LEAGUE_ID,
            "season": SEASONS[season_key]["label"], **rec,
        })
        summaries.append({
            "team_id": team_id, "team_name": rec["team_name"], "matches": rec["matches"],
            "points": rec["points"], "goals_for": rec["goals_for"],
            "goals_against": rec["goals_against"], "goal_difference": rec["goal_difference"],
        })

    report = {
        "status": "RETROSPECTIVE_DESCRIPTIVE_NOT_TRAINING",
        "season": SEASONS[season_key]["label"],
        "event_files": len(files), "unique_event_ids": len(seen_events),
        "clubs_found": len(teams), "expected_clubs": 20,
        "expected_matches": SEASONS[season_key]["expected_matches"],
        "team_match_rows": sum(x["matches"] for x in summaries),
        "club_season_files": len(summaries),
        "forbidden_keys_found": sorted(forbidden_found),
        "errors": errors, "clubs": summaries,
        "null_policy": "Preserve null; averages use per-stat non-null denominator.",
        "temporal_certification": "NOT_ESTABLISHED; final match stats are retrospective",
        "training": False, "neon_writes": False, "deployment": False,
    }
    write_json(out_dir / "club_season_stats_report.json", report)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    ap.add_argument("--out", type=Path, default=Path("artifacts/italy_club_season_stats"))
    ap.add_argument("--fetch-missing", action="store_true",
                    help="Use Bzzoiro to recover missing finished-match envelopes/stats.")
    ap.add_argument("--seasons", nargs="+", choices=sorted(SEASONS), default=sorted(SEASONS))
    args = ap.parse_args()
    token = os.environ.get("BZZOIRO_API_KEY_5", "").strip() or os.environ.get("BZZOIRO_API_KEY", "").strip()
    if args.fetch_missing and not token:
        print("Missing BZZOIRO_API_KEY_5 / BZZOIRO_API_KEY", file=sys.stderr)
        return 2
    reports = []
    try:
        for key in args.seasons:
            season_dir = args.root / key
            if args.fetch_missing:
                recovery = recover_events(token, season_dir, SEASONS[key]["id"])
                print(f"[RECOVERY {key}] {json.dumps(recovery)}")
            report = aggregate_season(season_dir, key, args.out)
            reports.append(report)
            print(f"[AUDIT {key}] clubs={report['clubs_found']} "
                  f"match_rows={report['team_match_rows']} errors={len(report['errors'])}")
    except Exception as exc:
        print(f"STOPPED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "FINISHED_RETROSPECTIVE_ONLY", "seasons": reports},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
