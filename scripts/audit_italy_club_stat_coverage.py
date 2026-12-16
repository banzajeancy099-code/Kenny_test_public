#!/usr/bin/env python3
"""Detailed match-by-match coverage audit of Serie A team statistics.
Read-only against the archived Bzzoiro collection. No API calls, no training,
no Neon writes. Distinguishes value, explicit null, and absent statistic key.
"""
from __future__ import annotations
import argparse, csv, json, re
from collections import Counter, defaultdict
from pathlib import Path

SEASONS = ("2023_24", "2024_25", "2025_26")
EXPECTED_MATCHES = 380
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")

def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if any(x in re.sub(r"[^a-z0-9_]", "", key.lower()) for x in FORBIDDEN):
                continue
            if isinstance(v, dict):
                out.update(flatten(v, key))
            elif v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)):
                out[key] = v
    return out

def team(detail, side):
    name = detail.get(f"{side}_team")
    tid = detail.get(f"{side}_team_id")
    if isinstance(name, dict):
        tid = tid or name.get("id")
        name = name.get("name") or name.get("short_name")
    if tid is None:
        raise ValueError(f"missing {side}_team_id")
    return int(tid), str(name or tid)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    ap.add_argument("--out", type=Path, default=Path("artifacts/italy_club_stat_coverage"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    match_rows, coverage_rows, season_summaries = [], [], []
    errors = []
    for season in SEASONS:
        event_dir = args.root / season / "events"
        files = sorted(event_dir.glob("*.json"))
        seen = set()
        teams = {}
        all_metrics = set()
        raw_records = []
        forbidden_hits = set()
        for path in files:
            try:
                env = json.loads(path.read_text(encoding="utf-8"))
                detail = env.get("event_detail") or {}
                event_id = int(env.get("event_id") or detail.get("id") or path.stem)
                if event_id in seen:
                    errors.append({"season": season, "file": path.name, "error": "duplicate_event_id"})
                    continue
                seen.add(event_id)
                if not isinstance(detail, dict) or not detail:
                    raise ValueError("missing event_detail")
                stats_obj = env.get("team_match_stats")
                if not isinstance(stats_obj, dict):
                    stats_obj = {}
                stats = stats_obj.get("stats") if isinstance(stats_obj.get("stats"), dict) else {}
                home_id, home_name = team(detail, "home")
                away_id, away_name = team(detail, "away")
                for side, tid, tname, opp_id, opp_name in (
                    ("home", home_id, home_name, away_id, away_name),
                    ("away", away_id, away_name, home_id, home_name),
                ):
                    raw_side = stats.get(side) if isinstance(stats, dict) else None
                    flat = flatten(raw_side) if isinstance(raw_side, dict) else {}
                    all_metrics.update(flat.keys())
                    teams[tid] = tname
                    raw_records.append({
                        "event_id": event_id, "team_id": tid, "team_name": tname,
                        "opponent_team_id": opp_id, "opponent_team_name": opp_name,
                        "venue": side, "event_date": detail.get("event_date"),
                        "status": detail.get("status"), "metrics": flat,
                        "stats_object_present": isinstance(raw_side, dict),
                    })
                match_rows.append({
                    "season": season, "event_id": event_id,
                    "event_date": detail.get("event_date"),
                    "home_team_id": home_id, "home_team": home_name,
                    "away_team_id": away_id, "away_team": away_name,
                    "status": detail.get("status"),
                    "team_stats_object_present": isinstance(stats_obj, dict) and isinstance(stats_obj.get("stats"), dict),
                    "home_stats_present": isinstance(stats.get("home"), dict) if isinstance(stats, dict) else False,
                    "away_stats_present": isinstance(stats.get("away"), dict) if isinstance(stats, dict) else False,
                })
            except Exception as exc:
                errors.append({"season": season, "file": path.name, "error": str(exc)})
        metric_counts = Counter()
        team_match_count = Counter()
        for rec in raw_records:
            team_match_count[rec["team_id"]] += 1
            for metric in all_metrics:
                if metric not in rec["metrics"]:
                    state = "MISSING_KEY"
                elif rec["metrics"][metric] is None:
                    state = "EXPLICIT_NULL"
                else:
                    state = "VALUE"
                metric_counts[(metric, state)] += 1
                coverage_rows.append({
                    "season": season, "event_id": rec["event_id"],
                    "event_date": rec["event_date"], "team_id": rec["team_id"],
                    "team_name": rec["team_name"], "opponent_team_id": rec["opponent_team_id"],
                    "opponent_team_name": rec["opponent_team_name"], "venue": rec["venue"],
                    "metric": metric, "state": state,
                    "value": rec["metrics"].get(metric) if state == "VALUE" else "",
                })
        n = len(raw_records)
        for metric in sorted(all_metrics):
            values = metric_counts[(metric, "VALUE")]
            nulls = metric_counts[(metric, "EXPLICIT_NULL")]
            missing = metric_counts[(metric, "MISSING_KEY")]
            coverage_rows_summary = {
                "season": season, "metric": metric, "team_match_observations": n,
                "value_count": values, "explicit_null_count": nulls,
                "missing_key_count": missing,
                "value_coverage_pct": round(values * 100 / n, 3) if n else 0,
            }
            season_summaries.append(coverage_rows_summary)
        for tid, name in sorted(teams.items()):
            count = team_match_count[tid]
            if count != 38:
                errors.append({"season": season, "team_id": tid, "team_name": name,
                               "error": f"expected_38_team_matches_found_{count}"})
    def write_csv(name, rows):
        if not rows: return
        keys = list(rows[0])
        with (args.out / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    write_csv("match_inventory.csv", match_rows)
    write_csv("match_team_stat_coverage.csv", coverage_rows)
    write_csv("season_metric_coverage_summary.csv", season_summaries)
    write_csv("audit_errors.csv", errors)
    report = {
        "status": "READ_ONLY_COVERAGE_AUDIT",
        "seasons": {
            s: {
                "event_files": len(list((args.root/s/"events").glob("*.json"))),
                "unique_matches": len({r["event_id"] for r in match_rows if r["season"] == s}),
                "clubs": len({r["home_team_id"] for r in match_rows if r["season"] == s} |
                             {r["away_team_id"] for r in match_rows if r["season"] == s}),
                "team_match_rows": sum(1 for r in match_rows if r["season"] == s) * 2,
                "match_count_expected": EXPECTED_MATCHES,
            } for s in SEASONS
        },
        "metric_definitions": {
            "VALUE": "numeric source value observed",
            "EXPLICIT_NULL": "source explicitly returned null",
            "MISSING_KEY": "statistic key absent from that match/team payload",
        },
        "errors": errors,
        "temporal_certification": "NOT_ESTABLISHED; retrospective final-match statistics",
        "api_calls": 0, "training": False, "neon_writes": False, "deployment": False,
        "next_step": "Review missing-key and explicit-null rates before any narrowly scoped API recovery."
    }
    (args.out/"coverage_audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
