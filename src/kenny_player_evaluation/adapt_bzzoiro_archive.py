#!/usr/bin/env python3
"""Adapt the quarantined Genoa Bzzoiro player-match archive to KPE's native inputs."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from kenny_player_evaluation.engine import build_report, write_report

def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_rows(path, rows, fields):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="normalized player_match_metrics_corrected.csv")
    ap.add_argument("--out", required=True)
    args=ap.parse_args()
    out=Path(args.out); out.mkdir(parents=True, exist_ok=True)
    source=read_rows(args.input)
    if len(source)!=858: raise ValueError(f"Expected 858 source rows, got {len(source)}")
    keys=[(r["event_id"],r["player_id"]) for r in source]
    if len(keys)!=len(set(keys)): raise ValueError("Duplicate event/player keys")
    if len({str(r["event_id"]) for r in source})!=38: raise ValueError("Expected exactly 38 distinct Serie A fixtures")
    if any(str(r.get("league_id"))!="4" or str(r.get("team_id"))!="59" for r in source):
        raise ValueError("Unexpected league/team identity in source rows")
    if any(str(r.get("status","")).casefold()!="finished" for r in source):
        raise ValueError("Non-finished match row found")
    if any(str(r.get("lineup_status","")).casefold()!="confirmed" for r in source):
        raise ValueError("Unconfirmed lineup row found")
    players={}
    appearances=[]
    stats=[]
    excluded_zero=[]
    metric_map={
      "goals":"goals","assists":"assists","xg":"xg","xa":"xa",
      "shots":"shots","shots_on_target":"shots_on_target","key_passes":"key_passes",
      "passes_attempted":"passes_total","passes_completed":"passes_completed",
      "duels_won":"duels_won","duels_total":"duels_total",
      "aerial_duels_won":"aerial_duels_won","aerial_duels_total":"aerial_duels_total",
      "tackles":"tackles","tackles_won":"tackles_won","interceptions":"interceptions",
      "blocked_scoring_attempt":"blocked_scoring_attempt","outfielder_blocks":"outfielder_blocks",
      "fouls_committed":"fouls_committed","fouls_drawn":"fouls_drawn",
      "yellow_cards":"yellow_cards","red_cards":"red_cards",
      "big_chances_created":"big_chances_created","total_contests":"total_contests",
      "contests_won":"contests_won","clearances":"clearances",
      "ball_recoveries":"ball_recoveries","dispossessed":"dispossessed",
      "possession_lost":"possession_lost","offsides":"offsides",
      "errors_lead_to_goal":"errors_lead_to_goal"
    }
    for r in source:
        pid=str(r["player_id"]); mid=str(r["event_id"])
        players[pid]={"player_id":pid,"name":r.get("player_name",""),"position":r.get("position_code","")}
        mins=float(r["minutes"]) if r.get("minutes") not in ("",None) else None
        if mins is None or mins<=0:
            excluded_zero.append({"player_id":pid,"match_id":mid,"minutes":r.get("minutes"),"participation_status":r.get("participation_status")})
            continue
        home,away=r.get("home_team",""),r.get("away_team","")
        opponent=away if str(r.get("team_id"))=="59" and home.casefold()=="genoa" else home
        appearances.append({
          "player_id":pid,"match_id":mid,"date":r.get("date",""),
          "competition":"Serie A","opponent":opponent,"minutes":r.get("minutes",""),
          "started":r.get("is_starter",""),"role":"",
          "team_id":r.get("team_id","59"),"source_url":"Bzzoiro archived event "+mid,
          "observed_at":"","home_away":"home" if home.casefold()=="genoa" else "away"
        })
        stat={"player_id":pid,"match_id":mid}
        for dest,src in metric_map.items(): stat[dest]=r.get(src,"")
        stats.append(stat)
    write_rows(out/"players.csv",list(players.values()),["player_id","name","position"])
    app_fields=["player_id","match_id","date","competition","opponent","minutes","started","role","team_id","source_url","observed_at","home_away"]
    write_rows(out/"appearances.csv",appearances,app_fields)
    stat_fields=["player_id","match_id",*metric_map.keys()]
    write_rows(out/"player_match_stats.csv",stats,stat_fields)
    report=build_report("Genoa","2023/24",out)
    report["status"]="INTEGRATED_QUARANTINED_NOT_CERTIFIED"
    report["source_dataset"]={
      "provider":"Bzzoiro","team_id":59,"league_id":4,"season":"2023/24",
      "source_rows":len(source),"distinct_players":len(players),
      "positive_minute_appearances":len(appearances),
      "zero_minute_rows_preserved_outside_scoring":len(excluded_zero),
      "lineups_confirmed":38,"matches":38,
      "semantic_certification":"PENDING",
      "position_codes":"G/D/M/F are broad provider groups; no tactical role inferred",
      "xg_sources":"player expected_goals kept separate from shotmap xg_measured/xg_estimated/xgot",
      "dribbles":"not present in player-level source; omitted",
      "missing_values":"null/empty values remain missing; never imputed to zero",
      "odds_used":False,"h2h_used":False,"friendlies_included":False,
      "api_calls":False,"neon_writes":False,"model_training":False
    }
    report["quality"]["zero_minute_rows_preserved_outside_scoring"]=excluded_zero
    report["quality"]["integrity"]["odds_used"]=False
    report["quality"]["integrity"]["h2h_used"]=False
    report["quality"]["integrity"]["friendlies_included"]=False
    write_report(report,out)
    (out/"kpe_integration_manifest.json").write_text(json.dumps({
      "status":report["status"],"engine_version":report["version"],
      "source_rows":len(source),"players":len(players),
      "positive_minute_appearances":len(appearances),
      "zero_minute_rows_preserved":len(excluded_zero),
      "metric_mapping":metric_map,
      "semantic_certification":"PENDING",
      "training":False,"database_writes":False,"api_calls":False
    },ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":report["status"],"players":len(players),
      "source_rows":len(source),"evaluated_appearances":len(appearances),
      "zero_minute_preserved":len(excluded_zero),"report":str(out/"player_evaluation_report.json")},ensure_ascii=False,indent=2))
    if len(players)!=41 or len(appearances)!=578 or len(excluded_zero)!=280:
        raise SystemExit("KPE integration count assertion failed")

if __name__=="__main__": main()
