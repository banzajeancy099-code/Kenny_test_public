#!/usr/bin/env python3
"""Offline reconciliation of Genoa 2023/24 zero-minute rows with mercato/debut records.

The audit is descriptive only; it does not certify registration or authorize training.
"""
from __future__ import annotations
import argparse,csv,json,re,unicodedata
from collections import defaultdict,Counter
from pathlib import Path

def norm(v):
 s=unicodedata.normalize("NFKD",str(v or ""));s="".join(c for c in s if not unicodedata.combining(c))
 return re.sub(r"[^a-z0-9]+"," ",s.casefold()).strip()
def read_csv(p):
 with Path(p).open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def num(v):
 try:return float(v) if v not in (None,"") else 0.0
 except (ValueError,TypeError):return 0.0
def write_csv(p,rows,fields):
 with Path(p).open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--matches",required=True);ap.add_argument("--mercato",required=True)
 ap.add_argument("--first-appearances",required=True);ap.add_argument("--out",required=True)
 a=ap.parse_args();matches=read_csv(a.matches);mercato=read_csv(a.mercato);apps=read_csv(a.first_appearances)
 if len(matches)!=858:raise ValueError(f"Expected 858 Bzzoiro rows, got {len(matches)}")
 if len({str(r.get("event_id")) for r in matches})!=38:raise ValueError("Expected 38 matches")
 if any(str(r.get("team_id"))!="59" or str(r.get("league_id"))!="4" for r in matches):raise ValueError("Unexpected team/league")
 players=defaultdict(list);zero_events=[]
 for r in matches:
  players[str(r.get("player_id") or "")].append(r)
  if num(r.get("minutes"))==0:zero_events.append(r)
 app_by=defaultdict(list)
 for r in apps:
  if norm(r.get("player")):app_by[norm(r["player"])].append(r)
 mercato_by=defaultdict(list)
 for r in mercato:
  if norm(r.get("transfermarkt_club"))!=norm("Genoa CFC"):continue
  key=norm(r.get("transfermarkt_player_name"))
  if not key:continue
  sig=(r.get("movement_direction",""),r.get("transfermarkt_player_id",""),r.get("other_club",""),r.get("loan_status",""))
  if not any((x.get("movement_direction",""),x.get("transfermarkt_player_id",""),x.get("other_club",""),x.get("loan_status",""))==sig for x in mercato_by[key]):mercato_by[key].append(r)
 summary=[];first_by_id={}
 for pid,rr in players.items():
  name=next((r.get("player_name") for r in rr if r.get("player_name")),"")
  mins=sum(num(r.get("minutes")) for r in rr)
  posdates=sorted({str(r.get("date") or "")[:10] for r in rr if num(r.get("minutes"))>0 and r.get("date")})
  debut=posdates[0] if posdates else "";first_by_id[pid]=debut
  if not any(num(r.get("minutes"))==0 for r in rr):continue
  ar=app_by.get(norm(name),[]);app=ar[0] if len(ar)==1 else {}
  mr=mercato_by.get(norm(name),[]);dirs=sorted({r.get("movement_direction","") for r in mr if r.get("movement_direction")})
  mstatus="GENOA_ARRIVAL_CANDIDATE" if "arrival" in dirs else "GENOA_DEPARTURE_CANDIDATE" if "departure" in dirs else "NO_MATCH_IN_859_ROW_GENOA_MERCATO_AUDIT"
  if mins==0:zstatus="ZERO_MINUTES_ACROSS_ALL_38_MATCHES"
  elif debut and any(str(r.get("date") or "")[:10]<debut for r in rr if num(r.get("minutes"))==0):zstatus="UNUSED_BENCH_BEFORE_FIRST_POSITIVE_MINUTE"
  else:zstatus="UNUSED_BENCH_AFTER_OR_ONCE_PLAYER_HAD_APPEARED"
  summary.append({
   "bzzoiro_player_id":pid,"player_name":name,"matches_in_archive":len(rr),"total_minutes":round(mins,1),
   "zero_minute_match_rows":sum(num(r.get("minutes"))==0 for r in rr),"first_positive_minute_date_bzzoiro":debut,
   "first_serie_a_date_register":app.get("first_serie_a_date",""),
   "first_appearance_register_status":app.get("status","NOT_IN_FIRST_APPEARANCE_REGISTER"),
   "first_appearance_register_notes":app.get("notes",""),"mercato_status":mstatus,"mercato_directions":"|".join(dirs),
   "mercato_transfermarkt_ids":"|".join(sorted({r.get("transfermarkt_player_id","") for r in mr if r.get("transfermarkt_player_id")})),
   "mercato_other_clubs":"|".join(sorted({r.get("other_club","") for r in mr if r.get("other_club")})),
   "mercato_loan_statuses":"|".join(sorted({r.get("loan_status","") for r in mr})),
   "zero_minute_interpretation":zstatus,
   "mercato_source_scope":"Transfermarkt-derived candidate movement rows; not legal registration proof"})
 summary.sort(key=lambda r:(r["total_minutes"]!=0,r["player_name"].casefold()))
 event=[]
 lookup={r["bzzoiro_player_id"]:r for r in summary}
 for r in zero_events:
  pid=str(r.get("player_id") or "");name=r.get("player_name","");debut=first_by_id.get(pid,"");date=str(r.get("date") or "")[:10]
  s=lookup.get(pid,{})
  event.append({"date":date,"match_id":r.get("event_id",""),"player_id":pid,"player_name":name,"minutes":r.get("minutes","0"),
   "first_positive_minute_date_bzzoiro":debut,
   "event_status":"ZERO_MINUTES_SEASON" if not debut else "BENCH_BEFORE_FIRST_APPEARANCE" if date<debut else "BENCH_AFTER_FIRST_APPEARANCE",
   "mercato_status":s.get("mercato_status",""),"mercato_directions":s.get("mercato_directions",""),
   "first_serie_a_date_register":s.get("first_serie_a_date_register",""),
   "first_appearance_register_status":s.get("first_appearance_register_status","")})
 out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 sf=list(summary[0]) if summary else [];ef=list(event[0]) if event else []
 write_csv(out/"genoa_zero_minutes_mercato_player_reconciliation.csv",summary,sf)
 write_csv(out/"genoa_zero_minute_match_rows.csv",event,ef)
 sz=[r for r in summary if num(r["total_minutes"])==0]
 report={"status":"RECONCILIATION_COMPLETE_CANDIDATE_MERCATO_NOT_LEGAL_REGISTRATION_CERTIFICATION",
  "scope":{"team":"Genoa","team_id":59,"competition":"Serie A","league_id":4,"season":"2023/24"},
  "bzzoiro":{"player_match_rows":len(matches),"matches":38,"unique_players":len(players),"zero_minute_match_rows":len(zero_events),
   "players_with_at_least_one_zero_minute_row":len(summary),"players_with_zero_minutes_across_all_matches":len(sz)},
  "mercato_source":{"artifact_run_id":50378535617,"artifact_id":17262093816,"rows":len(mercato),
   "genoa_rows":sum(norm(r.get("transfermarkt_club"))==norm("Genoa CFC") for r in mercato),
   "limitation":"Transfermarkt-derived movement candidates, not proof of FIGC registration or legal eligibility"},
  "first_appearance_source":{"file":"data/research/genoa_2023_24_first_serie_a_appearances_verified.csv",
   "limitation":"Missing register row is not interpreted as no appearance"},
  "season_zero_players":[{"player":r["player_name"],"bzzoiro_player_id":r["bzzoiro_player_id"],"mercato_status":r["mercato_status"],
   "mercato_directions":r["mercato_directions"],"first_appearance_register_status":r["first_appearance_register_status"]} for r in sz],
  "zero_minute_interpretation_counts":dict(Counter(r["zero_minute_interpretation"] for r in summary)),
  "safeguards":{"api_calls":False,"neon_writes":False,"training":False,"odds":False,"h2h":False,"imputation":False}}
 (out/"genoa_zero_minutes_mercato_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
