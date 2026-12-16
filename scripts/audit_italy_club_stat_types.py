#!/usr/bin/env python3
"""Typed, read-only inventory of all Serie A team-stat fields in the archived seasons.
No API calls, training, Neon writes, or deployment.
"""
from __future__ import annotations
import argparse, csv, json, re
from collections import Counter
from pathlib import Path

SEASONS=("2023_24","2024_25","2025_26")
FORBIDDEN=("odds","cote","bookmaker","h2h","head_to_head")

def forbidden(path):
    token=re.sub(r"[^a-z0-9_]","",path.lower())
    return any(x in token for x in FORBIDDEN)

def flatten(obj,prefix=""):
    out={}
    if isinstance(obj,dict):
        for k,v in obj.items():
            key=f"{prefix}.{k}" if prefix else str(k)
            if forbidden(key): continue
            if isinstance(v,dict):
                out.update(flatten(v,key))
            elif isinstance(v,list):
                # Preserve list-valued leaves as JSON; don't explode positional data.
                out[key]=v
            else:
                out[key]=v
    return out

def value_type(v):
    if v is None: return "EXPLICIT_NULL"
    if isinstance(v,bool): return "BOOLEAN_VALUE"
    if isinstance(v,(int,float)): return "NUMERIC_VALUE"
    if isinstance(v,str): return "STRING_VALUE"
    if isinstance(v,list): return "LIST_VALUE"
    return "OTHER_VALUE"

def team(detail,side):
    name=detail.get(f"{side}_team"); tid=detail.get(f"{side}_team_id")
    if isinstance(name,dict):
        tid=tid or name.get("id"); name=name.get("name") or name.get("short_name")
    if tid is None: raise ValueError(f"missing {side}_team_id")
    return int(tid),str(name or tid)

def write_csv(path,rows):
    if not rows: return
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    p.add_argument("--out",type=Path,default=Path("artifacts/italy_club_stat_typed_audit"))
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    summaries=[]; details=[]; matches=[]; errors=[]; season_report={}
    for season in SEASONS:
        files=sorted((a.root/season/"events").glob("*.json"))
        observations=[]; seen=set(); clubs=set()
        for f in files:
            try:
                env=json.loads(f.read_text(encoding="utf-8"))
                d=env.get("event_detail") or {}
                if not isinstance(d,dict) or not d: raise ValueError("missing event_detail")
                eid=int(env.get("event_id") or d.get("id") or f.stem)
                if eid in seen:
                    errors.append({"season":season,"file":f.name,"error":"duplicate_event_id"}); continue
                seen.add(eid)
                tm=env.get("team_match_stats")
                stats=tm.get("stats") if isinstance(tm,dict) and isinstance(tm.get("stats"),dict) else {}
                h_id,h_name=team(d,"home"); a_id,a_name=team(d,"away")
                for side,tid,tname,oid,oname in (("home",h_id,h_name,a_id,a_name),("away",a_id,a_name,h_id,h_name)):
                    raw=stats.get(side) if isinstance(stats,dict) else None
                    flat=flatten(raw) if isinstance(raw,dict) else {}
                    observations.append({"season":season,"event_id":eid,"event_date":d.get("event_date"),
                      "team_id":tid,"team_name":tname,"opponent_team_id":oid,"opponent_team_name":oname,
                      "venue":side,"stats_object_present":isinstance(raw,dict),"metrics":flat})
                    clubs.add(tid)
                matches.append({"season":season,"event_id":eid,"event_date":d.get("event_date"),
                  "home_team_id":h_id,"home_team":h_name,"away_team_id":a_id,"away_team":a_name,
                  "team_stats_object_present":isinstance(tm,dict) and isinstance(tm.get("stats"),dict),
                  "home_stats_present":isinstance(stats.get("home"),dict) if isinstance(stats,dict) else False,
                  "away_stats_present":isinstance(stats.get("away"),dict) if isinstance(stats,dict) else False})
            except Exception as e: errors.append({"season":season,"file":f.name,"error":str(e)})
        keys=sorted({k for o in observations for k in o["metrics"]})
        counts=Counter()
        for o in observations:
            for k in keys:
                state=value_type(o["metrics"][k]) if k in o["metrics"] else "MISSING_KEY"
                counts[(k,state)]+=1
                v=o["metrics"].get(k)
                details.append({"season":season,"event_id":o["event_id"],"event_date":o["event_date"],
                  "team_id":o["team_id"],"team_name":o["team_name"],"opponent_team_id":o["opponent_team_id"],
                  "opponent_team_name":o["opponent_team_name"],"venue":o["venue"],"metric":k,
                  "state":state,"value_json":json.dumps(v,ensure_ascii=False) if state!="MISSING_KEY" else ""})
        for k in keys:
            row={"season":season,"metric":k,"observations":len(observations)}
            for state in ("NUMERIC_VALUE","BOOLEAN_VALUE","STRING_VALUE","LIST_VALUE","OTHER_VALUE","EXPLICIT_NULL","MISSING_KEY"):
                row[state.lower()+"_count"]=counts[(k,state)]
            row["present_count"]=len(observations)-counts[(k,"MISSING_KEY")]
            row["present_pct"]=round(row["present_count"]*100/len(observations),3) if observations else 0
            row["recoverable_candidates"]=counts[(k,"MISSING_KEY")]+counts[(k,"EXPLICIT_NULL")]
            summaries.append(row)
        for tid in clubs:
            n=sum(1 for o in observations if o["team_id"]==tid)
            if n!=38: errors.append({"season":season,"team_id":tid,"error":f"expected_38_team_matches_found_{n}"})
        season_report[season]={"event_files":len(files),"unique_matches":len(seen),"clubs":len(clubs),
          "team_match_observations":len(observations),"distinct_stat_keys":len(keys)}
    write_csv(a.out/"typed_metric_coverage.csv",summaries)
    write_csv(a.out/"team_match_field_inventory.csv",details)
    write_csv(a.out/"match_inventory.csv",matches)
    write_csv(a.out/"audit_errors.csv",errors)
    # Targeted integrity checks to prevent the previous bool-as-missing defect.
    checks={}
    for s in SEASONS:
        for metric,expected in (("xg.estimated","BOOLEAN_VALUE"),("xg.actual","NUMERIC_VALUE")):
            row=next((r for r in summaries if r["season"]==s and r["metric"]==metric),None)
            checks[f"{s}:{metric}"]={"expected_type":expected,"observed_count":row.get(expected.lower()+"_count",0) if row else 0,
              "expected_observations":760,"passed":bool(row and row.get(expected.lower()+"_count",0)==760)}
    report={"status":"READ_ONLY_TYPED_COVERAGE_AND_MISSING_FIELD_INVENTORY","seasons":season_report,
      "state_definitions":{"NUMERIC_VALUE":"number, excluding booleans","BOOLEAN_VALUE":"true/false",
       "STRING_VALUE":"text","LIST_VALUE":"array-valued field","EXPLICIT_NULL":"key exists with null",
       "MISSING_KEY":"key absent from this team-match payload","OTHER_VALUE":"other JSON type"},
      "recoverable_candidates":"missing keys and explicit nulls; recovery is not guaranteed",
      "integrity_checks":checks,"integrity_checks_passed":all(x["passed"] for x in checks.values()),
      "forbidden_fields_excluded":list(FORBIDDEN),"api_calls":0,"training":False,"neon_writes":False,
      "deployment":False,"temporal_certification":"NOT_ESTABLISHED",
      "next_step":"Use typed_metric_coverage.csv to prioritize source recovery; do not convert missing/null to zero."}
    (a.out/"typed_audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 1 if errors else 0
if __name__=="__main__": raise SystemExit(main())
