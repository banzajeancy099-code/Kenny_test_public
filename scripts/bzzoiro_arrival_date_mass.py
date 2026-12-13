#!/usr/bin/env python3
"""Mass, read-only Bzzoiro arrival-date collection for four Transfermarkt leagues."""
import json, os, re, sys, time, zipfile, tempfile, unicodedata
from collections import Counter
from urllib.parse import urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE="https://sports.bzzoiro.com/api/v2"
HOST=urlparse(BASE).netloc
SOURCE_ARTIFACT="https://sdmntprindiasocentral.oaiusercontent.com/files/00000000-0388-8211-8723-fc4d829c378e/raw?se=2026-12-13T06%3A43%3A42Z&sp=r&sv=2026-06-06&sr=b&scid=48011d51-a9c8-523c-97e1-19d52d64f590&skoid=ca37c3ec-ab43-496e-be5f-4684c5519a26&sktid=a48cca56-e6da-484e-a814-9c849652bcb3&skt=2026-12-13T05%3A03%3A11Z&ske=2026-12-14T05%3A03%3A11Z&sks=b&skv=2026-06-06&sig=ZVe6S%2BPHlWFPGrR7/bJX%2BSeId94IQA6xswWXz3cvHPM%3D"
LEAGUES={
 "lot6_greece_stoiximan":"Greece Super League 1",
 "lot7_italy_serie_a":"Italy Serie A",
 "lot8_japan_j1":"Japan J1 League",
 "lot13_turkey_1_lig":"Türkiye 1. Lig",
}
SEASONS={"23/24","24/25","25/26"}
PAUSE=float(os.getenv("BZZOIRO_PAUSE_SECONDS","0.65"))
MAX_PAGES=50
CHECKPOINT_EVERY=100
ALIASES={
 "Monza":["Monza","AC Monza"],
 "Fiorentina":["Fiorentina","ACF Fiorentina"],
 "Amed Sportif Faaliyetler":["Amed Sportif Faaliyetler","Amed SK","Amedspor"],
 "Keçiörengücü":["Keçiörengücü","Ankara Keçiörengücü","Ankara Keciörengücü"],
 "Olympiacos Piraeus":["Olympiacos Piraeus","Olympiacos FC"],
}
def norm(v):
 s=unicodedata.normalize("NFKD",str(v or ""))
 s="".join(c for c in s if not unicodedata.combining(c)).lower()
 return re.sub(r"[^a-z0-9]+"," ",s).strip()
def family(v):
 n=norm(v)
 if n in {"g","goalkeeper","keeper"} or "goalkeeper" in n: return "GK"
 if n in {"d"} or any(x in n for x in ("back","defender","defence","defense","sweeper")): return "DEF"
 if n in {"m"} or "midfield" in n: return "MID"
 if n in {"f"} or any(x in n for x in ("forward","striker","winger","attacker")): return "FWD"
 return "UNKNOWN"
def natset(v):
 if isinstance(v,str): v=[v]
 out=set()
 for x in v or []:
  n=norm(x)
  out.add({"turkiye":"turkey","turkish":"turkey"}.get(n,n))
 return out
def unwrap(d):
 if isinstance(d.get("data"),dict): return d["data"]
 return d
def list_results(d):
 d=unwrap(d)
 for k in ("results","players"):
  if isinstance(d.get(k),list): return [x for x in d[k] if isinstance(x,dict)]
 return []
def transfer_list(d):
 for k in ("transfers","results","data"):
  v=d.get(k)
  if isinstance(v,list): return [x for x in v if isinstance(x,dict)]
  if isinstance(v,dict):
   for kk in ("transfers","results"):
    if isinstance(v.get(kk),list): return [x for x in v[kk] if isinstance(x,dict)]
 return []
class Collector:
 def __init__(self,key):
  self.key=key; self.calls=0; self.consecutive_429=0; self.type_counts=Counter(); self.type_on_candidate=Counter()
 def api(self,path):
  if str(path).startswith("https://"):
   u=urlparse(path)
   if u.netloc!=HOST or not u.path.startswith("/api/v2/"): raise RuntimeError("unsafe_pagination_url")
   url=path
  else: url=f"{BASE}/{str(path).lstrip('/')}"
  last=None
  for attempt in range(6):
   self.calls+=1
   req=Request(url,headers={"Authorization":f"Token {self.key}","Accept":"application/json","User-Agent":"Kenny-Arrival-Date-Mass-Collector/1.0"})
   try:
    with urlopen(req,timeout=25) as r: data=json.loads(r.read().decode("utf-8"))
    if not isinstance(data,dict): raise RuntimeError("unexpected_json_type")
    self.consecutive_429=0
    time.sleep(PAUSE)
    return data
   except HTTPError as e:
    last=f"http_{e.code}"
    if e.code==429:
     self.consecutive_429+=1
     if self.consecutive_429>=8: raise RuntimeError("rate_limit_circuit_breaker_8_consecutive_429")
     time.sleep(min(180,15*(2**attempt)))
    elif e.code in (500,502,503,504): time.sleep(5*(attempt+1))
    else: raise RuntimeError(last)
   except (URLError,TimeoutError,json.JSONDecodeError) as e:
    last="request_failed_"+type(e).__name__; time.sleep(3*(attempt+1))
  raise RuntimeError(last or "request_failed")
 def transfers(self,pid):
  first=self.api(f"players/{pid}/transfers/")
  rows=transfer_list(first); nxt=first.get("next"); pages=1; seen=set()
  while nxt and pages<MAX_PAGES:
   if nxt in seen: raise RuntimeError("transfer_pagination_loop")
   seen.add(nxt); d=self.api(urljoin(BASE+"/",nxt))
   rows.extend(transfer_list(d)); pages+=1; nxt=d.get("next")
  return rows,pages,not bool(nxt)
def load_rosters():
 req=Request(SOURCE_ARTIFACT,headers={"Accept":"application/vnd.github+json","User-Agent":"Kenny-Mass-Collector"})
 with urlopen(req,timeout=90) as r: raw=r.read()
 tmp=tempfile.NamedTemporaryFile(suffix=".zip",delete=False); tmp.write(raw); tmp.close()
 players={}
 with zipfile.ZipFile(tmp.name) as z:
  for name in z.namelist():
   if not name.endswith("/squad.json"): continue
   parts=name.split("/")
   if len(parts)<5 or parts[1] not in LEAGUES: continue
   d=json.loads(z.read(name)); season=str(d.get("season_label") or "")
   if season not in SEASONS: continue
   for p in d.get("items") or []:
    pid=str(p.get("player_id") or "").strip()
    if not pid: continue
    rec={"competition":LEAGUES[parts[1]],"season":season,"tm_player_id":pid,
         "name":p.get("name"),"dob":p.get("date_of_birth"),"nationalities":p.get("nationalities") or [],
         "position":p.get("position"),"club":d.get("club"),"tm_joined":p.get("joined")}
    players.setdefault(pid,[]).append(rec)
 os.unlink(tmp.name)
 return players
def target_aliases(club):
 vals=ALIASES.get(club,[club])
 return {norm(x) for x in vals}
def main():
 key=os.getenv("BZZOIRO_API_KEY","").strip()
 if not key: print(json.dumps({"fatal":"missing_BZZOIRO_API_KEY"})); return 2
 players=load_rosters()
 c=Collector(key)
 report={"scope":{"competitions":list(LEAGUES.values()),"seasons":sorted(SEASONS),
                  "roster_rows":sum(map(len,players.values())),"unique_transfermarkt_player_ids":len(players)},
         "read_only":True,"database_writes":False,"training":False,"odds":False,
         "matching_policy":"exact normalized name + exact DOB + nationality overlap + compatible position",
         "transfer_type_interpretation":"raw numeric codes only; no semantic mapping assumed",
         "results":[],"transfer_type_code_counts":{},"candidate_code_counts":{},"api_calls":0}
 checkpoint="bzzoiro_arrival_mass_checkpoint.jsonl"
 open(checkpoint,"w").close()
 for idx,(tmid,rosters) in enumerate(sorted(players.items()),1):
  base={"tm_player_id":tmid,"roster_rows":len(rosters)}
  names={norm(x.get("name")) for x in rosters}; dobs={str(x.get("dob") or "") for x in rosters}
  nats={tuple(sorted(natset(x.get("nationalities")))) for x in rosters}
  poss={family(x.get("position")) for x in rosters}
  if len(names)!=1 or len(dobs)!=1 or len(nats)!=1 or len(poss)!=1:
   base["identity_status"]="MANUAL_REVIEW_conflicting_roster_identity"
   profile_ok=False
  else:
   tm=rosters[0]; base["tm_name"]=tm.get("name")
   try:
    search=c.api("players/?name="+__import__("urllib.parse").parse.quote(str(tm.get("name") or "")))
    hits=list_results(search)
    exact=[p for p in hits if norm(p.get("name") or p.get("full_name"))==norm(tm.get("name"))]
    if len(exact)!=1: raise RuntimeError("manual_review_exact_name_candidates_"+str(len(exact)))
    pid=exact[0].get("id") or exact[0].get("player_id")
    if not pid: raise RuntimeError("missing_bzzoiro_player_id")
    profile=unwrap(c.api(f"players/{pid}/"))
    bdob=str(profile.get("date_of_birth") or "")
    bnat=profile.get("nationality"); bpos=profile.get("position") or profile.get("specific_position") or ""
    if isinstance(bnat,str): bnat=[bnat]
    checks={"name":norm(profile.get("name") or profile.get("full_name") or exact[0].get("name"))==norm(tm.get("name")),
            "dob":bool(bdob) and bdob==str(tm.get("dob") or ""),
            "nationality":bool(natset(tm.get("nationalities")) & natset(bnat)),
            "position":family(tm.get("position"))!="UNKNOWN" and family(tm.get("position"))==family(bpos)}
    if not all(checks.values()):
     base["identity_status"]="MANUAL_REVIEW_identity_checks"; base["identity_checks"]=checks; profile_ok=False
    else:
     profile_ok=True; base["identity_status"]="IDENTITY_CONFIRMED"
     rows,pages,complete=c.transfers(pid)
     for tr in rows:
      code=str(tr.get("transfer_type")) if tr.get("transfer_type") is not None else "MISSING"
      c.type_counts[code]+=1
     base["transfer_pages"]=pages; base["transfer_history_complete"]=complete
     # Aggregate only date evidence for the target club. Prior clubs and fees are discarded.
     for rr in rosters:
      aliases=target_aliases(rr.get("club"))
      matching=[]
      for tr in rows:
       date=str(tr.get("transfer_date") or "")[:10]
       to_name=norm(tr.get("to_team_name") or "")
       code=str(tr.get("transfer_type")) if tr.get("transfer_type") is not None else "MISSING"
       if to_name in aliases and re.fullmatch(r"\d{4}-\d{2}-\d{2}",date):
        matching.append((date,code))
      uniq=sorted({d for d,_ in matching})
      joined=str(rr.get("tm_joined") or "")[:10]
      hit=[code for date,code in matching if date==joined]
      if not complete: status="NULL_transfer_history_incomplete"; arrival=None
      elif len(hit)==1 and not joined.endswith("-01"): status="candidate_cross_source_match"; arrival=joined
      elif len(hit)>1 and not joined.endswith("-01"): status="NULL_duplicate_reference_date"; arrival=None
      elif joined.endswith("-01") and joined in uniq: status="NULL_suspected_first_day_placeholder"; arrival=None
      elif len(uniq)>1: status="NULL_multiple_club_arrival_dates"; arrival=None
      else: status="NULL_no_club_arrival_match"; arrival=None
      for code in hit: c.type_on_candidate[code]+=1
      report["results"].append({"tm_player_id":tmid,"competition":rr["competition"],"season":rr["season"],
          "club":rr["club"],"arrival_date":arrival,"status":status,"candidate_transfer_type_codes":sorted(set(hit))})
   except RuntimeError as e:
    base["identity_status"]="UNVERIFIED_"+str(e)
    profile_ok=False
    base["error"]=str(e)
  if not profile_ok:
   for rr in rosters:
    report["results"].append({"tm_player_id":tmid,"competition":rr["competition"],"season":rr["season"],
      "club":rr["club"],"arrival_date":None,"status":base.get("identity_status")})
  if base.get("error","").startswith("rate_limit_circuit_breaker"):
   break
  if idx%CHECKPOINT_EVERY==0:
   with open(checkpoint,"a") as f: f.write(json.dumps({"processed_unique_players":idx,"results_so_far":len(report["results"]),"api_calls":c.calls})+"\n")
   print(json.dumps({"progress":idx,"total":len(players),"roster_rows_processed":len(report["results"]),"api_calls":c.calls}),flush=True)
  if c.consecutive_429>=8: break
 report["api_calls"]=c.calls
 report["transfer_type_code_counts"]=dict(c.type_counts)
 report["candidate_code_counts"]=dict(c.type_on_candidate)
 counts=Counter(x["status"] for x in report["results"])
 report["summary"]={"unique_players_total":len(players),"roster_rows_total":sum(map(len,players.values())),
  "roster_rows_processed":len(report["results"]),"status_counts":dict(counts),
  "arrival_date_candidates":sum(bool(x.get("arrival_date")) for x in report["results"]),
  "null_dates":sum(not x.get("arrival_date") for x in report["results"]),
  "complete":len(report["results"])==sum(map(len,players.values()))}
 with open("bzzoiro_arrival_date_mass_report.json","w") as f: json.dump(report,f,ensure_ascii=False,indent=2)
 print(json.dumps({"summary":report["summary"],"api_calls":c.calls,"transfer_type_code_counts":dict(c.type_counts),
                   "candidate_code_counts":dict(c.type_on_candidate)},ensure_ascii=False),flush=True)
 return 0 if report["summary"]["complete"] and c.consecutive_429<8 else 1
if __name__=="__main__": raise SystemExit(main())
