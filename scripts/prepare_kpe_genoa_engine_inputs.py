#!/usr/bin/env python3
"""Convert the complete archived Genoa player-match matrix into KPE engine inputs.

All 858 source rows are retained in the cohort-training dataset. Confirmed lineup position is used for roster display only when a player logged zero minutes. The descriptive
player engine receives all 858 appearance records (including unused substitutes)
and only positive-minute stat rows, so its own integrity checks do not mislabel
unused substitutes as missing appearances.
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_rows(path, rows, fields):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args=ap.parse_args()
    rows=read_rows(args.input)
    if len(rows)!=858: raise ValueError(f"Expected all 858 Genoa rows, got {len(rows)}")
    if len({str(r["event_id"]) for r in rows})!=38: raise ValueError("Expected 38 matches")
    if any(str(r.get("team_id"))!="59" or str(r.get("league_id"))!="4" for r in rows):
        raise ValueError("Unexpected team or competition")
    if any((r.get("status") or "").casefold()!="finished" for r in rows):
        raise ValueError("Only finished league matches are accepted")

    minute_by_player=defaultdict(lambda: defaultdict(float))
    players_seen={}
    for r in rows:
        pid=str(r["player_id"])
        players_seen[pid]=r
        try: mins=float(r.get("minutes") or 0)
        except ValueError: mins=0
        if mins>0 and r.get("position_code"):
            minute_by_player[pid][str(r["position_code"]).upper()]+=mins

    player_rows=[]
    for pid,r in sorted(players_seen.items()):
        groups=minute_by_player[pid]
        ranked=sorted(groups.items(), key=lambda kv:(-kv[1],kv[0]))
        total=sum(groups.values())
        position="UNKNOWN"
        if ranked and total and ranked[0][1]/total>=0.50 and (len(ranked)==1 or ranked[0][1]>ranked[1][1]):
            position=ranked[0][0]
        elif total == 0:
            listed={str(x.get("position_code") or "").upper() for x in rows
                    if str(x["player_id"])==pid and str(x.get("position_code") or "").upper() in {"G","D","M","F"}}
            if len(listed)==1:
                position=next(iter(listed))
        player_rows.append({"player_id":pid,"name":r.get("player_name") or "",
                            "position":position,"team_id":"59"})

    appearance_rows=[]
    stat_rows=[]
    for r in rows:
        pid=str(r["player_id"]); mid=str(r["event_id"])
        mins=float(r.get("minutes") or 0)
        home=str(r.get("home_team") or "")
        away=str(r.get("away_team") or "")
        team_name="Genoa"
        opponent=away if "genoa" in home.casefold() else home
        appearance_rows.append({
            "player_id":pid,"match_id":mid,"date":r.get("date") or "",
            "competition":"Serie A","opponent":opponent,"minutes":r.get("minutes") or "0",
            "started":"true" if str(r.get("is_starter")).casefold() in ("true","1") else "false",
            "role":"","tactical_role":"","team_id":"59","team":team_name,
            "source_url":"","observed_at":"","home_away":""
        })
        if mins<=0:
            continue
        stat_rows.append({
            "player_id":pid,"match_id":mid,
            "goals":r.get("goals"),"assists":r.get("assists"),
            "xg":r.get("xg"),"xa":r.get("xa"),"xgot":r.get("xgot"),
            "shots":r.get("shots"),"shots_on_target":r.get("shots_on_target"),
            "passes_attempted":r.get("passes_total"),"passes_completed":r.get("passes_completed"),
            "long_balls_total":r.get("long_balls_total"),"long_balls_completed":r.get("long_balls_completed"),
            "key_passes":r.get("key_passes"),"crosses":r.get("crosses_total"),
            "aerial_duels_won":r.get("aerial_duels_won"),
            "aerial_duels_total":r.get("aerial_duels_total"),
            "duels_won":r.get("duels_won"),"duels_total":r.get("duels_total"),
            "tackles":r.get("tackles"),"tackles_won":r.get("tackles_won"),
            "interceptions":r.get("interceptions"),"clearances":r.get("clearances"),
            "blocked_scoring_attempt":r.get("blocked_scoring_attempt"),
            "outfielder_blocks":r.get("outfielder_blocks"),
            "ball_recoveries":r.get("ball_recoveries"),
            "dispossessed":r.get("dispossessed"),"possession_lost":r.get("possession_lost"),
            "errors_lead_to_goal":r.get("errors_lead_to_goal"),
            "errors_lead_to_shot":r.get("errors_lead_to_shot"),
            "big_chances_created":r.get("big_chances_created")
        })

    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    write_rows(out/"players.csv",player_rows,["player_id","name","position","team_id"])
    write_rows(out/"appearances.csv",appearance_rows,[
        "player_id","match_id","date","competition","opponent","minutes","started",
        "role","tactical_role","team_id","team","source_url","observed_at","home_away"])
    stat_fields=list(stat_rows[0]) if stat_rows else ["player_id","match_id"]
    write_rows(out/"player_match_stats.csv",stat_rows,stat_fields)
    report={
        "status":"PREPARED_FOR_EXPERIMENTAL_KPE_ENGINE",
        "source":"Bzzoiro archived capture; project-owner approved for experimental KPE",
        "team":"Genoa","team_id":59,"competition":"Serie A","league_id":4,"season":"2023/24",
        "source_rows_all":len(rows),"matches":38,"players":len(player_rows),
        "appearance_rows_including_unused_substitutes":len(appearance_rows),
        "positive_minute_stat_rows":len(stat_rows),
        "zero_minute_rows":len(rows)-len(stat_rows),
        "position_policy":"broad G/D/M/F family only; unique strict majority >=50% of positive minutes; zero-minute squad members may inherit a consistent confirmed-lineup family for roster display only and never receive performance scores from that label",
        "null_policy":"source nulls preserved; no imputation; no invented tactical roles",
        "excluded_from_feature_derivation":["rating","bsd_rating","bsd_rating_breakdown","total_contests_as_dribbles"],
        "no_odds":True,"no_h2h":True,"no_friendlies":True,"api_calls":False,"neon_writes":False
    }
    (out/"engine_input_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
