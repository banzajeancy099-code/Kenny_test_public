#!/usr/bin/env python3
"""Join Bzzoiro player-match statistics to observed post-match average-position roles.

This is retrospective descriptive evidence only. It does not infer starting status,
formation, tactical sub-role, or pre-match availability.
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

SEASONS = ("2023_24", "2024_25", "2025_26")
LABELS = {"2023_24":"2023/24", "2024_25":"2024/25", "2025_26":"2025/26"}
ROLE = {"G":"GOALKEEPER", "D":"DEFENDER", "M":"MIDFIELDER", "F":"FORWARD"}
METRICS = {
    "goals":"goals", "assists":"goal_assist", "xg":"expected_goals",
    "xa":"expected_assists", "shots":"total_shots", "shots_on_target":"shots_on_target",
    "key_passes":"key_pass", "passes":"total_pass", "accurate_passes":"accurate_pass",
    "duels_won":"duel_won", "duels_lost":"duel_lost", "aerial_won":"aerial_won",
    "tackles":"total_tackle", "won_tackles":"won_tackle", "interceptions":"interception",
    "recoveries":"ball_recovery", "clearances":"total_clearance", "blocks":"outfielder_block",
    "errors_to_goal":"error_lead_to_a_goal", "errors_to_shot":"error_lead_to_a_shot",
    "saves":"saves", "goals_conceded":"goals_conceded",
}

def read_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)

def write_csv(path: Path, rows: list[dict], fields: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

def build(root: Path, out: Path):
    bridge=[]; match_counts={}; team_counts={}; role_sets=defaultdict(set); played_rows=0
    for sk in SEASONS:
        files=sorted((root/sk/"events").glob("*.json"))
        if len(files)!=380:
            raise ValueError(f"{sk}: expected 380 event envelopes, got {len(files)}")
        teams=set()
        for path in files:
            env=read_json(path); detail=env["event_detail"]
            teams.update((str(detail["home_team_id"]),str(detail["away_team_id"])))
            positions=env.get("team_match_stats",{}).get("average_positions") or {}
            posmap={}
            for side in ("home","away"):
                tid=str(detail[f"{side}_team_id"])
                for item in positions.get(side,[]) if isinstance(positions,dict) else []:
                    pid=item.get("player_id")
                    if pid is not None and item.get("pos") in ROLE:
                        posmap[(str(pid),tid)]=item
            stats=env.get("player_match_stats",{}).get("player_stats",[])
            for p in stats:
                mins=p.get("minutes_played")
                if not isinstance(mins,(int,float)) or mins<=0:
                    continue
                played_rows += 1
                tid=str(p.get("team_id")); pid=str(p.get("player_id"))
                pos=posmap.get((pid,tid))
                if not pos:
                    continue
                side="home" if tid==str(detail["home_team_id"]) else "away"
                row={
                    "season":LABELS[sk],"event_id":p.get("event_id"),"team_id":tid,
                    "team_name":detail[f"{side}_team"],"player_id":pid,
                    "minutes_played":mins,"position_code":pos["pos"],
                    "role_group":ROLE[pos["pos"]],"avg_x":pos.get("x"),
                    "avg_y":pos.get("y"),"shirt_number":pos.get("n"),
                }
                for out_key,src_key in METRICS.items():
                    row[out_key]=p.get(src_key)
                bridge.append(row)
                role_sets[(LABELS[sk],tid,pid)].add(ROLE[pos["pos"]])
        if len(teams)!=20:
            raise ValueError(f"{sk}: expected 20 distinct clubs, got {len(teams)}")
        match_counts[LABELS[sk]]=len(files); team_counts[LABELS[sk]]=len(teams)

    fields=["season","event_id","team_id","team_name","player_id","minutes_played",
            "position_code","role_group","avg_x","avg_y","shirt_number",*METRICS.keys()]
    write_csv(out/"player_match_position_bridge.csv",bridge,fields)

    groups=defaultdict(list)
    for row in bridge:
        groups[(row["season"],row["team_id"],row["team_name"],row["role_group"])].append(row)
    profiles=[]
    for (season,tid,name,role),items in sorted(groups.items()):
        minutes=sum(float(x["minutes_played"]) for x in items)
        profile={"season":season,"team_id":tid,"team_name":name,"role_group":role,
                 "player_match_rows":len(items),"unique_players":len({x["player_id"] for x in items}),
                 "minutes":round(minutes,2)}
        for metric in METRICS:
            vals=[float(x[metric]) for x in items if isinstance(x.get(metric),(int,float))]
            metric_minutes=sum(float(x["minutes_played"]) for x in items if isinstance(x.get(metric),(int,float)))
            profile[metric+"_observed_rows"]=len(vals)
            profile[metric+"_per90"]=round(sum(vals)/metric_minutes*90,4) if metric_minutes else None
        profiles.append(profile)
    profile_fields=list(profiles[0]) if profiles else []
    write_csv(out/"club_season_role_profiles.csv",profiles,profile_fields)

    changes=[]
    for (season,tid,pid),roles in sorted(role_sets.items()):
        if len(roles)>1:
            changes.append({"season":season,"team_id":tid,"player_id":pid,
                            "observed_role_groups":"|".join(sorted(roles)),
                            "status":"MULTI_ROLE_OBSERVED_REQUIRES_MATCH_LEVEL_REVIEW"})
    write_csv(out/"player_multi_role_observations.csv",changes,
              ["season","team_id","player_id","observed_role_groups","status"])

    report={
        "status":"EXPERIMENTAL_RETROSPECTIVE_POSITION_BRIDGE",
        "seasons":match_counts,"clubs_per_season":team_counts,
        "player_match_rows_with_minutes":played_rows,
        "player_match_rows_with_observed_position":len(bridge),
        "position_match_coverage_pct":round(len(bridge)/played_rows*100,2) if played_rows else 0,
        "position_code_counts":{code:sum(r["position_code"]==code for r in bridge) for code in ROLE},
        "player_team_season_multi_role_records":len(changes),
        "role_mapping":{"G":"GOALKEEPER","D":"DEFENDER","M":"MIDFIELDER","F":"FORWARD"},
        "limitations":["average_positions is post-match evidence",
          "does not identify starters vs substitutes",
          "does not certify tactical sub-roles such as CB/fullback/DM/AM/winger/striker",
          "does not establish pre-match H-3 availability"],
        "safety":{"odds_used":False,"h2h_used":False,"imputation":False,
          "predictive_training":False,"neon_written":False,"deployment":False}
    }
    (out/"position_bridge_report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    ap.add_argument("--output-dir",type=Path,default=Path("artifacts/position_bridge"))
    a=ap.parse_args(); build(a.root,a.output_dir)

if __name__=="__main__": main()
