#!/usr/bin/env python3
"""Build a quarantined Genoa KPE -> KTE sidecar from an existing GitHub artifact.

No provider calls, no database writes, no model fitting. The sidecar keeps KPE
features separate from existing KTE columns and uses only strictly earlier
calendar dates. Exact H-3 availability is NOT certified because the KPE source
contains match dates but no final-whistle timestamps.
"""
import argparse, csv, json, os, zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

FEATURES = {
    "player_rows": None,
    "player_minutes_played_sum": "minutes",
    "player_goals_sum": "goals",
    "player_goal_assist_sum": None,
    "player_total_shots_sum": "shots",
    "player_shots_on_target_sum": "shots_on_target",
    "player_key_pass_sum": "key_passes",
    "player_total_pass_sum": "passes_total",
    "player_passes_completed_sum": "passes_completed",
    "player_duel_won_sum": "duels_won",
    "player_total_tackle_sum": "tackles",
    "player_tackles_won_sum": "tackles_won",
    "player_interception_sum": "interceptions",
    "player_clearances_sum": "clearances",
    "player_ball_recovery_sum": "ball_recoveries",
    "player_big_chance_created_sum": "big_chances_created",
    "player_big_chance_missed_sum": "big_chances_missed",
    "player_expected_goals_sum": "xg",
    "player_expected_assists_sum": "xa",
}
NUMERIC = set(v for v in FEATURES.values() if v)

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def nval(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--kte", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audit", required=True)
    args = ap.parse_args()

    with zipfile.ZipFile(args.archive) as z:
        member = "normalized/player_match_metrics_corrected.csv"
        if member not in z.namelist():
            raise SystemExit("BLOCKED: expected normalized Genoa KPE CSV missing")
        raw = z.read(member).decode("utf-8-sig").splitlines()
        source = list(csv.DictReader(raw))
    kte = read_csv(args.kte)

    geno_fixtures = [r for r in kte if r["home_team_name"] == "Genoa" or r["away_team_name"] == "Genoa"]
    source_events = {r["event_id"] for r in source}
    kte_events = {r["event_id"] for r in geno_fixtures}
    if len(source_events) != 38 or len(geno_fixtures) != 38 or source_events != kte_events:
        raise SystemExit(f"BLOCKED: event mapping mismatch; source={len(source_events)}, KTE={len(geno_fixtures)}, shared={len(source_events & kte_events)}")

    by_event = defaultdict(list)
    for r in source:
        by_event[r["event_id"]].append(r)
    event_meta = {}
    for r in source:
        event_meta[r["event_id"]] = {
            "date": date.fromisoformat(r["date"][:10]),
            "home_team": r["home_team"], "away_team": r["away_team"],
            "status": r["status"],
        }

    # All 38 source fixtures must describe Genoa and the same opponent as KTE.
    for k in geno_fixtures:
        eid = k["event_id"]
        m = event_meta[eid]
        if m["home_team"] != k["home_team_name"] or m["away_team"] != k["away_team_name"]:
            raise SystemExit(f"BLOCKED: team identity mismatch for event {eid}")

    out_rows = []
    for k in sorted(geno_fixtures, key=lambda x: x["kickoff_utc"]):
        eid = k["event_id"]
        target_date = date.fromisoformat(k["kickoff_utc"][:10])
        prior = [pid for pid, m in event_meta.items()
                 if m["date"] < target_date and m["status"].upper() in ("FT", "FINISHED", "ENDED")]
        prior.sort(key=lambda pid: event_meta[pid]["date"])
        prior = prior[-5:]
        rows = [r for pid in prior for r in by_event[pid]]
        side = "home" if k["home_team_name"] == "Genoa" else "away"
        rec = {
            "season": k["season"], "event_id": eid, "kickoff_utc": k["kickoff_utc"],
            "genoa_side": side, "genoa_team_id": "59",
            "prior_match_count": len(prior),
            "prior_event_ids": ";".join(prior),
            "temporal_cutoff": "source_match_date_strictly_before_target_date",
            "temporal_h3_certified": "false",
            "source": "Bzzoiro-derived KPE archive; existing run 50544970909",
        }
        rec[f"{side}_prior5_kpe_player_rows"] = len(rows)
        for out_name, source_col in FEATURES.items():
            if out_name == "player_rows":
                continue
            values = [nval(r.get(source_col)) for r in rows]
            # Never treat missing player stats as zero; keep the aggregate null.
            rec[f"{side}_prior5_kpe_{out_name}"] = (
                "" if not rows or any(v is None for v in values)
                else round(sum(values), 6)
            )
        out_rows.append(rec)

    fields = list(out_rows[0])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(out_rows)

    audit = {
        "status": "QUARANTINED_BRIDGE_BUILT",
        "source_archive_run_id": 50544970909,
        "source_rows": len(source), "source_columns": len(source[0]),
        "source_distinct_events": len(source_events),
        "kte_italy_rows": len(kte), "kte_genoa_fixtures": len(geno_fixtures),
        "event_id_exact_match": True, "team_identity_match": True,
        "sidecar_rows": len(out_rows),
        "features_are_separate_from_existing_kte_columns": True,
        "nulls_preserved": True,
        "same_calendar_day_prior_matches_excluded": True,
        "temporal_h3_certified": False,
        "model_fit": False, "training_executed": False,
        "neon_writes": False, "provider_api_calls": False,
        "limitations": [
            "KPE source provides match dates, not final-whistle timestamps; H-3 cannot be certified.",
            "xG and xA aggregates remain null whenever any player row in the lookback has a missing value.",
            "This sidecar is Genoa-only and must not be treated as a full Italy enrichment.",
            "Ratings, BSD, position codes, and unverified event metrics are excluded."
        ]
    }
    Path(args.audit).write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))

if __name__ == "__main__":
    main()
