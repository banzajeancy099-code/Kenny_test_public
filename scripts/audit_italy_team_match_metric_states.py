#!/usr/bin/env python3
"""Exhaustive read-only match/team statistic coverage audit."""
import argparse,csv,json,re
from collections import Counter
from pathlib import Path
SEASONS=("2023_24","2024_25","2025_26"); FORBIDDEN=("odds","cote","bookmaker","h2h","head_to_head")
def flatten(o,p=""):
 out={}
 if isinstance(o,dict):
  for k,v in o.items():
   q=f"{p}.{k}" if p else str(k)
   if any(x in re.sub(r"[^a-z0-9_]","",q.lower()) for x in FORBIDDEN): continue
   if isinstance(v,dict): out.update(flatten(v,q))
   elif v is None or isinstance(v,(int,float,str,bool,list)): out[q]=v
 return out
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
 details=[]; summaries=[]; matches=[]; errors=[]; seasons={}
 for s in SEASONS:
  files=sorted((a.root/s/"events").glob("*.json")); records=[]; ids=set(); allkeys=set()
  for f in files:
   try:
    env=json.loads(f.read_text()); d=env.get("event_detail") or {}; eid=int(env.get("event_id") or d.get("id") or f.stem)
    if eid in ids: errors.append({"season":s,"file":f.name,"error":"duplicate_event_id"}); continue
    ids.add(eid); st=env.get("team_match_stats") or {}; st=st.get("stats") if isinstance(st,dict) else {}
    if not isinstance(st,dict): st={}
    def team(side):
     v=d.get(side+"_team"); tid=d.get(side+"_team_id")
     if isinstance(v,dict): tid=tid or v.get("id"); v=v.get("name") or v.get("short_name")
     if tid is None: raise ValueError("missing "+side+"_team_id")
     return int(tid),str(v or tid)
    hi,hn=team("home"); ai,an=team("away")
    matches.append({"season":s,"event_id":eid,"event_date":d.get("event_date"),"home_team_id":hi,"home_team":hn,"away_team_id":ai,"away_team":an})
    for side,tid,name,opp,oname in (("home",hi,hn,ai,an),("away",ai,an,hi,hn)):
     raw=st.get(side); flat=flatten(raw) if isinstance(raw,dict) else {}; allkeys.update(flat)
     records.append({"event_id":eid,"event_date":d.get("event_date"),"team_id":tid,"team_name":name,"opponent_team_id":opp,"opponent_team_name":oname,"venue":side,"present":isinstance(raw,dict),"metrics":flat})
   except Exception as e: errors.append({"season":s,"file":f.name,"error":str(e)})
  counts=Counter()
  for r in records:
   for m in allkeys:
    v=r["metrics"].get(m); state="MISSING_KEY" if m not in r["metrics"] else "EXPLICIT_NULL" if v is None else "BOOLEAN_VALUE" if isinstance(v,bool) else "NUMERIC_VALUE" if isinstance(v,(int,float)) else "STRING_OR_LIST"
    counts[(m,state)]+=1
    details.append({"season":s,"event_id":r["event_id"],"event_date":r["event_date"],"team_id":r["team_id"],"team_name":r["team_name"],"opponent_team_id":r["opponent_team_id"],"opponent_team_name":r["opponent_team_name"],"venue":r["venue"],"metric":m,"state":state,"value_json":json.dumps(v,ensure_ascii=False) if state not in ("MISSING_KEY","EXPLICIT_NULL") else ""})
  for m in sorted(allkeys):
   row={"season":s,"metric":m,"observations":len(records)}
   for state in ("NUMERIC_VALUE","BOOLEAN_VALUE","STRING_OR_LIST","EXPLICIT_NULL","MISSING_KEY"): row[state.lower()+"_count"]=counts[(m,state)]
   row["value_count"]=sum(counts[(m,x)] for x in ("NUMERIC_VALUE","BOOLEAN_VALUE","STRING_OR_LIST"))
   row["coverage_pct"]=round(row["value_count"]*100/len(records),3) if records else 0
   summaries.append(row)
  seasons[s]={"event_files":len(files),"unique_matches":len(ids),"team_match_observations":len(records),"distinct_metrics":len(allkeys)}
 def write(name,rows):
  if rows:
   with (a.out/name).open("w",newline="",encoding="utf-8") as f: w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
 write("team_match_metric_states.csv",details); write("season_metric_coverage.csv",summaries); write("match_inventory.csv",matches); write("audit_errors.csv",errors)
 report={"status":"READ_ONLY_EXHAUSTIVE_TEAM_MATCH_METRIC_AUDIT","seasons":seasons,"errors":errors,"api_calls":0,"training":False,"neon_writes":False,"deployment":False,"temporal_certification":"NOT_ESTABLISHED","forbidden_fields_excluded":list(FORBIDDEN)}
 (a.out/"coverage_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n"); print(json.dumps(report,ensure_ascii=False,indent=2))
 if errors: raise SystemExit(1)
if __name__=="__main__": main()
