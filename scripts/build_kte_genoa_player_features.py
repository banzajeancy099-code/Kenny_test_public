#!/usr/bin/env python3
"""Convert leakage-aware Genoa player snapshots into KTE-ready team features.

The output remains a Genoa-only sidecar: it is not joined to other Italian clubs.
Season and recent-five aggregates are computed from player-level snapshots that
were cut off before each target fixture. Missing metric values are never imputed
or silently summed; a team aggregate is null unless every eligible player's
cumulative metric is present. Coverage counts are emitted alongside features.
"""
import argparse, csv, json, math
from pathlib import Path

METRICS = [
    "minutes", "goals", "assists", "xg", "xa", "passes_completed",
    "tackles", "tackles_won", "duels_won", "clearances", "interceptions",
    "shots", "shots_on_target", "key_passes", "ball_recoveries",
]
def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def number(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError):
        return None
def write_csv(path, rows):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    fields=list(rows[0]) if rows else []
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def aggregate(players, prefix, metric):
    col=f"{prefix}_{metric}_sum"
    vals=[number(p.get(col)) for p in players]
    known=[v for v in vals if v is not None]
    return (round(sum(known),8) if vals and len(known)==len(vals) else None,
            len(known),len(vals)-len(known))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--matches",required=True)
    ap.add_argument("--players",required=True)
    ap.add_argument("--out",required=True)
    ap.add_argument("--audit",required=True)
    a=ap.parse_args()
    matches=read_csv(a.matches); players=read_csv(a.players)
    if len(matches)!=38 or len({r["event_id"] for r in matches})!=38:
        raise SystemExit(f"BLOCKED: expected 38 unique Genoa match rows, got {len(matches)}")
    match_ids={r["event_id"] for r in matches}
    if any(r["target_event_id"] not in match_ids for r in players):
        raise SystemExit("BLOCKED: player snapshots reference a match outside the 38-match bridge")
    grouped={}
    for r in players: grouped.setdefault(r["target_event_id"],[]).append(r)
    output=[]; coverage={}; errors=[]
    for m in matches:
        eid=m["event_id"]; allp=grouped.get(eid,[])
        season=[p for p in allp if int(number(p.get("prior_played_appearances")) or 0)>0]
        recent=[p for p in allp if int(number(p.get("recent5_played_appearances")) or 0)>0]
        if m["kickoff_utc"] != (allp[0]["target_kickoff_utc"] if allp else m["kickoff_utc"]):
            errors.append(f"kickoff mismatch {eid}")
        if len(season)==0 and int(number(m.get("genoa_prior_match_count")) or 0)>0:
            errors.append(f"no player snapshots for prior history {eid}")
        row={
            "event_id":eid,"kickoff_utc":m["kickoff_utc"],"genoa_side":m["genoa_side"],
            "genoa_prior_match_count":m["genoa_prior_match_count"],
            "genoa_recent5_match_count":len([x for x in (m.get("genoa_recent5_event_ids") or "").split(";") if x]),
            "genoa_season_active_players":len(season),
            "genoa_recent5_active_players":len(recent),
            "genoa_season_player_appearances":sum(int(number(p.get("prior_played_appearances")) or 0) for p in season),
            "genoa_season_starts":sum(int(number(p.get("prior_starts")) or 0) for p in season),
            "genoa_recent5_player_appearances":sum(int(number(p.get("recent5_played_appearances")) or 0) for p in recent),
            "genoa_season_players_multi_position":sum(1 for p in season if int(number(p.get("season_distinct_position_count")) or 0)>1),
            "genoa_season_position_transitions":sum(int(number(p.get("season_position_transition_count")) or 0) for p in season),
        }
        for layer, cohort, pfx, denom in (
            ("season",season,"season", "season"),
            ("recent5",recent,"recent5", "recent5"),
        ):
            for metric in METRICS:
                total,observed,missing=aggregate(cohort,pfx,metric)
                row[f"genoa_{layer}_{metric}_sum"]="" if total is None else total
                row[f"genoa_{layer}_{metric}_players_observed"]=observed
                row[f"genoa_{layer}_{metric}_players_missing"]=missing
                minutes=number(row.get(f"genoa_{layer}_minutes_sum"))
                appearances=(number(row.get("genoa_season_player_appearances" if layer=="season" else "genoa_recent5_player_appearances")) or 0)
                prior_matches=(number(row.get("genoa_prior_match_count" if layer=="season" else "genoa_recent5_match_count")) or 0)
                per90=None
                if total is not None and minutes is not None and minutes>0 and metric!="minutes":
                    per90=round(total*90/minutes,8)
                row[f"genoa_{layer}_{metric}_per90"]="" if per90 is None else per90
                per_match=None
                if total is not None and prior_matches>0:
                    per_match=round(total/prior_matches,8)
                row[f"genoa_{layer}_{metric}_per_match"]="" if per_match is None else per_match
        output.append(row)
        coverage[eid]={
            "prior_matches":int(number(m.get("genoa_prior_match_count")) or 0),
            "player_snapshots":len(allp),"season_active_players":len(season),
            "recent5_active_players":len(recent),
            "season_metric_coverage":{
                metric:{"observed_players":row[f"genoa_season_{metric}_players_observed"],
                        "missing_players":row[f"genoa_season_{metric}_players_missing"],
                        "feature_available":row[f"genoa_season_{metric}_sum"]!=""}
                for metric in METRICS},
            "recent5_metric_coverage":{
                metric:{"observed_players":row[f"genoa_recent5_{metric}_players_observed"],
                        "missing_players":row[f"genoa_recent5_{metric}_players_missing"],
                        "feature_available":row[f"genoa_recent5_{metric}_sum"]!=""}
                for metric in METRICS},
        }
    if errors:
        raise SystemExit("BLOCKED: " + "; ".join(errors[:20]))
    write_csv(a.out,output)
    feature_cols=[c for c in output[0] if c.startswith("genoa_") and
                  (c.endswith("_sum") or c.endswith("_per90") or c.endswith("_per_match") or
                   c.endswith("_active_players") or c.endswith("_player_appearances") or
                   c.endswith("_starts") or c.endswith("_multi_position") or
                   c.endswith("_position_transitions"))]
    cov={}
    for c in feature_cols:
        n=sum(1 for r in output if r.get(c,"")!="")
        cov[c]={"available_matches":n,"total_matches":len(output),"coverage_rate":round(n/len(output),4)}
    report={
        "status":"GENOA_KTE_FEATURE_SIDECAR_BUILT",
        "match_rows":len(output),"player_snapshot_rows":len(players),
        "unique_players":len({p["player_id"] for p in players}),
        "feature_columns":len(feature_cols),"feature_coverage":cov,
        "match_coverage_detail":coverage,
        "missing_values_preserved":True,"imputation":False,
        "partial_player_metric_aggregates_suppressed":True,
        "season_layer":"all player appearances before target match, cumulative across the season",
        "recent_layer":"player appearances in up to five previous Genoa Serie A matches",
        "per90_denominator":"cumulative minutes of eligible players; only emitted when both numerator and denominator are complete",
        "per_match_denominator":"number of prior Genoa league matches",
        "same_day_fixtures_excluded_upstream":True,
        "no_same_match_stats":True,"odds_used":False,"h2h_used":False,
        "neon_writes":False,"provider_api_calls":False,
        "training_executed":False,
        "limitations":[
            "This is Genoa-only coverage and cannot populate other Italian clubs.",
            "Player-level features are cumulative team aggregates; individual player rows remain available in the separate history CSV.",
            "Position codes show observed positional categories, not tactical roles.",
            "Strict complete-player aggregation can leave features null when any eligible player metric is missing."
        ]
    }
    Path(a.audit).parent.mkdir(parents=True,exist_ok=True)
    Path(a.audit).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
