#!/usr/bin/env python3
"""Read-only Football Charts Italy audit.

Downloads the published results/goal-timing CSV into memory, selects only
allowlisted match fields, and writes audit summaries. It never stores the
source CSV or any unapproved columns.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.request
from collections import Counter, defaultdict

SOURCE_URL = (
    "https://huggingface.co/datasets/Damir81/"
    "football-charts-results-goal-timing/resolve/main/"
    "football_charts_matches.csv"
)
SEASONS = {
    "2023-24": (dt.date(2023, 6, 1), dt.date(2024, 6, 30)),
    "2024-25": (dt.date(2024, 6, 1), dt.date(2025, 6, 30)),
    "2025-26": (dt.date(2025, 6, 1), dt.date(2026, 6, 30)),
}
ALIASES = {
    "competition": ("league", "league_name", "competition", "competition_name", "league_code", "tournament"),
    "country": ("country", "country_name", "nation"),
    "kickoff": ("kickoff_utc", "utc_kickoff", "kickoff", "datetime", "date", "match_date", "time"),
    "match_id": ("match_id", "fixture_id", "id", "event_id"),
    "home": ("home_team", "home", "hometeam", "team_home"),
    "away": ("away_team", "away", "awayteam", "team_away"),
    "home_ft": ("home_score", "home_goals", "ft_home", "score_home", "home_ft"),
    "away_ft": ("away_score", "away_goals", "ft_away", "score_away", "away_ft"),
    "home_ht": ("home_ht", "ht_home", "home_half_time", "halftime_home"),
    "away_ht": ("away_ht", "ht_away", "away_half_time", "halftime_away"),
    "goal_times": ("goal_times", "goals", "scorers", "goal_minutes"),
    "published_at": ("published_at", "created_at", "first_seen_at", "observed_at", "updated_at"),
}
SAFE_STATS = (
    "xg", "shots", "shots_on_target", "shots_off_target", "blocked_shots",
    "possession", "passes", "passes_accurate", "corners", "offsides",
    "fouls", "yellow_cards", "red_cards", "saves",
)
NULLS = {"", "null", "none", "nan", "na", "n/a", "-"}

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (s or "").strip().lower()).strip("_")

def find_col(headers, aliases):
    by_norm = {norm(h): h for h in headers}
    for alias in aliases:
        if norm(alias) in by_norm:
            return by_norm[norm(alias)]
    return None

def parse_date(value):
    if not value:
        return None
    value = value.strip()
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(value[:10], fmt).date()
        except ValueError:
            continue
    return None

def is_null(value):
    return value is None or str(value).strip().lower() in NULLS

def main():
    req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Kenny-KTE-read-only-audit/1.0"})
    with urllib.request.urlopen(req, timeout=90) as response:
        raw = response.read()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    if not headers:
        raise SystemExit("SOURCE_SCHEMA_ERROR: CSV has no header")

    cols = {key: find_col(headers, aliases) for key, aliases in ALIASES.items()}
    stat_cols = {h: h for h in headers if norm(h) in {norm(x) for x in SAFE_STATS}
                 or any(norm(h).endswith("_" + norm(x)) for x in SAFE_STATS)}
    # Only keep rows positively identified as Italy Serie A.
    if not cols["competition"]:
        result = {
            "status": "SCHEMA_REVIEW_REQUIRED",
            "reason": "No recognizable competition/league column; no country inferred.",
            "source_url": SOURCE_URL,
            "headers": headers,
            "season_counts": {},
            "temporal_certification": "NOT_CERTIFIED",
        }
        os.makedirs("artifacts/football_charts_italy", exist_ok=True)
        with open("artifacts/football_charts_italy/audit.json", "w") as f:
            json.dump(result, f, indent=2)
        print(json.dumps(result, indent=2))
        return 0

    season_rows = defaultdict(list)
    competition_values = Counter()
    selected_total = 0
    for row in reader:
        comp = (row.get(cols["competition"]) or "").strip()
        c = norm(comp)
        country_col = cols.get("country")
        country = norm(row.get(country_col) or "") if country_col else ""
        is_italy_code = c == "italy1"
        is_serie_a_name = c in {"serie_a", "seriea", "italy_serie_a"}
        if not (is_italy_code or is_serie_a_name):
            continue
        if country_col and country and country not in {"italy", "italia"} and not is_italy_code:
            continue
        competition_values[comp] += 1
        d = parse_date(row.get(cols["kickoff"])) if cols["kickoff"] else None
        if d is None:
            continue
        for season, (start, end) in SEASONS.items():
            if start <= d <= end:
                # Retain only explicitly allowlisted match fields and known safe statistics.
                item = {k: row.get(v) if v else None for k, v in cols.items()}
                item["stats"] = {k: row.get(v) for k, v in stat_cols.items()}
                season_rows[season].append(item)
                selected_total += 1
                break

    report = {
        "source": "Football Charts public results/goal-timing CSV",
        "source_url": SOURCE_URL,
        "source_sha256": __import__("hashlib").sha256(raw).hexdigest(),
        "source_bytes": len(raw),
        "competition_values_matched": dict(competition_values),
        "schema_mapping": cols,
        "stat_columns_detected": sorted(stat_cols),
        "season_counts": {},
        "temporal_certification": "NOT_CERTIFIED",
        "temporal_reason": (
            "A retrospective results CSV is not a versioned pre-match snapshot. "
            "No per-feature publication timestamp evidence is established by this file."
        ),
        "training_or_database_writes": False,
    }
    for season in SEASONS:
        rows = season_rows[season]
        ids = [r["match_id"] for r in rows if not is_null(r["match_id"])]
        keys = []
        for r in rows:
            keys.append("|".join(str(r.get(k) or "") for k in ("kickoff", "home", "away")))
        duplicate_ids = len(ids) - len(set(ids))
        duplicate_keys = len(keys) - len(set(keys))
        stats_missing = {}
        for field in sorted(stat_cols):
            vals = [r["stats"].get(field) for r in rows]
            stats_missing[field] = {
                "present": sum(not is_null(v) for v in vals),
                "null": sum(is_null(v) for v in vals),
                "null_rate": round(sum(is_null(v) for v in vals) / len(vals), 6) if vals else None,
            }
        report["season_counts"][season] = {
            "matches": len(rows),
            "unique_match_ids": len(set(ids)),
            "duplicate_match_ids": duplicate_ids,
            "duplicate_kickoff_home_away_keys": duplicate_keys,
            "missing_match_id": sum(is_null(r["match_id"]) for r in rows),
            "missing_kickoff": sum(is_null(r["kickoff"]) for r in rows),
            "missing_home": sum(is_null(r["home"]) for r in rows),
            "missing_away": sum(is_null(r["away"]) for r in rows),
            "missing_home_ft": sum(is_null(r["home_ft"]) for r in rows),
            "missing_away_ft": sum(is_null(r["away_ft"]) for r in rows),
            "missing_home_ht": sum(is_null(r["home_ht"]) for r in rows),
            "missing_away_ht": sum(is_null(r["away_ht"]) for r in rows),
            "missing_goal_times": sum(is_null(r["goal_times"]) for r in rows),
            "stats_nulls": stats_missing,
            "expected_serie_a_matches_reference": 380,
            "count_vs_reference": len(rows) - 380,
        }
    report["status"] = "AUDIT_COMPLETED_WITH_TEMPORAL_CERTIFICATION_BLOCKED"
    os.makedirs("artifacts/football_charts_italy", exist_ok=True)
    with open("artifacts/football_charts_italy/audit.json", "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
