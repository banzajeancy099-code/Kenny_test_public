#!/usr/bin/env python3
"""Offline comparison of openplay and archived Bzzoiro Genoa 2023/24 minutes.

No API-Football/Bzzoiro requests, no database writes, no certification or training.
"""
from __future__ import annotations
import json, re, unicodedata
from pathlib import Path
import pandas as pd
import openplay as op

ROOT = Path(".")
SRC = ROOT / "bzzoiro-source"
OUT = ROOT / "artifacts/openplay_genoa_2023_24"
OUT.mkdir(parents=True, exist_ok=True)
TEAM = "genoa"
SEASON = "2324"

def norm(value):
    s = unicodedata.normalize("NFKD", str(value or "")).casefold()
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())

def find_col(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    raise RuntimeError(f"Missing required columns {candidates}; available={list(df.columns)}")

def main():
    metrics_path = SRC / "player_match_metrics.csv"
    lineups_path = SRC / "bzzoiro_lineups_raw.json"
    if not metrics_path.exists() or not lineups_path.exists():
        raise FileNotFoundError("Bzzoiro artifact not downloaded or expected files missing")

    bzz = pd.read_csv(metrics_path)
    raw_lineups = json.loads(lineups_path.read_text(encoding="utf-8"))
    id_to_name = {}
    lineup_events = {}
    for item in raw_lineups:
        event_id = str(item.get("event_id"))
        payload = item.get("payload") or {}
        lineups = payload.get("lineups") or {}
        for side in ("home", "away"):
            team = lineups.get(side) or {}
            for group in ("players", "substitutes"):
                for p in team.get(group) or []:
                    if p.get("id") is not None and p.get("name"):
                        id_to_name[(event_id, str(p["id"]))] = p["name"]
        lineup_events[event_id] = item

    bzz["player_name"] = [
        id_to_name.get((str(r.event_id), str(r.player_id))) for r in bzz.itertuples()
    ]
    bzz["player_key"] = bzz["player_name"].map(norm)
    bzz["date_key"] = pd.to_datetime(bzz["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    bzz["team_key"] = bzz["team_id"].astype(str).map(lambda x: TEAM if x == "59" else norm(x))
    bzz["opponent_key"] = [
        norm(r.away_team if str(r.team_id) == str(r.home_team_id) else r.home_team)
        for r in bzz.itertuples()
    ]

    comps = op.competitions()
    comp_col = find_col(comps, ["name", "competition", "comp_name", "league"])
    code_col = find_col(comps, ["comp", "code"])
    candidates = comps[comps[comp_col].astype(str).str.contains(r"serie\s*a", case=False, regex=True)]
    if candidates.empty:
        raise RuntimeError(f"Serie A not found in openplay competitions table: {comps.to_dict('records')}")
    # Prefer the Italian men's top-flight competition if multiple names match.
    comp_code = str(candidates.iloc[0][code_col])
    coverage = op.coverage_report(comp_code, SEASON, warn=False)
    matches = op.matches(comp_code, SEASON)
    lineups = op.lineups(comp_code, SEASON)

    team_col = find_col(lineups, ["team"])
    player_col = find_col(lineups, ["player"])
    date_col = find_col(lineups, ["date"])
    mins_col = find_col(lineups, ["minutes_played", "minutes"])
    opp_col = find_col(lineups, ["opponent"])
    open_genoa = lineups[lineups[team_col].map(norm).eq(TEAM)].copy()
    open_genoa["player_key"] = open_genoa[player_col].map(norm)
    open_genoa["date_key"] = pd.to_datetime(open_genoa[date_col], errors="coerce").dt.strftime("%Y-%m-%d")
    open_genoa["team_key"] = TEAM
    open_genoa["opponent_key"] = open_genoa[opp_col].map(norm)
    open_genoa["openplay_minutes"] = pd.to_numeric(open_genoa[mins_col], errors="coerce")
    open_genoa["openplay_player"] = open_genoa[player_col].astype(str)

    # Use fixture identity + normalized player name; never compare provider player IDs directly.
    keys = ["date_key", "team_key", "opponent_key", "player_key"]
    bzz["bzzoiro_minutes"] = pd.to_numeric(bzz["minutes"], errors="coerce")
    bzz["bzzoiro_player"] = bzz["player_name"]
    merged = bzz.merge(
        open_genoa[keys + ["openplay_player", "openplay_minutes"]].drop_duplicates(keys),
        on=keys, how="outer", indicator=True
    )
    merged["minutes_delta_openplay_minus_bzzoiro"] = merged["openplay_minutes"] - merged["bzzoiro_minutes"]
    merged["minutes_equal"] = (
        merged["_merge"].eq("both")
        & merged["openplay_minutes"].notna()
        & merged["bzzoiro_minutes"].notna()
        & (merged["openplay_minutes"] - merged["bzzoiro_minutes"]).abs().lt(0.01)
    )

    bzz_fixtures = bzz[["date_key", "opponent_key"]].drop_duplicates()
    open_fixtures = open_genoa[["date_key", "opponent_key"]].drop_duplicates()
    fixture_join = bzz_fixtures.merge(open_fixtures, on=["date_key", "opponent_key"], how="outer", indicator=True)
    merged.to_csv(OUT / "openplay_vs_bzzoiro_player_minutes.csv", index=False)
    open_genoa.to_csv(OUT / "openplay_genoa_lineups.csv", index=False)
    fixture_join.to_csv(OUT / "fixture_coverage.csv", index=False)

    both = merged[merged["_merge"].eq("both")].copy()
    summary = {
        "status": "COMPARISON_ONLY_NOT_CERTIFIED",
        "source": "openplay",
        "competition_code": comp_code,
        "season": SEASON,
        "team": "Genoa",
        "openplay_release_scope": "snapshot; no 2026/27 live data",
        "bzzoiro_source_artifact_run": 50518176111,
        "bzzoiro_csv_rows": int(len(bzz)),
        "bzzoiro_rows_with_player_name_recovered_from_lineups": int(bzz["player_name"].notna().sum()),
        "bzzoiro_distinct_fixtures": int(len(bzz_fixtures)),
        "openplay_genoa_lineup_rows": int(len(open_genoa)),
        "openplay_distinct_fixtures": int(len(open_fixtures)),
        "openplay_distinct_players": int(open_genoa["player_key"].nunique()),
        "fixture_join_counts": {str(k): int(v) for k,v in fixture_join["_merge"].value_counts().items()},
        "player_row_join_counts": {str(k): int(v) for k,v in merged["_merge"].value_counts().items()},
        "matched_player_rows": int(len(both)),
        "exact_minutes_matches": int(both["minutes_equal"].sum()),
        "minutes_differences": int((both["minutes_delta_openplay_minus_bzzoiro"].abs() >= 0.01).sum()),
        "mean_absolute_minutes_difference": (
            float(both["minutes_delta_openplay_minus_bzzoiro"].abs().mean()) if len(both) else None
        ),
        "coverage_report": coverage.to_dict("records"),
        "warnings": [
            "openplay uses expanded minutes including stoppage time; Bzzoiro may use a different convention.",
            "Comparison is name/fixture matched; provider player IDs are not assumed equivalent.",
            "No certification, model training, or database writes were performed."
        ],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))

if __name__ == "__main__":
    main()
