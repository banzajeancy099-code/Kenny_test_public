#!/usr/bin/env python3
"""Resume only unprocessed 2023/24 roster rows; Bzzoiro second key only."""
import json, os, re, sys, time, zipfile, tempfile, unicodedata
from collections import Counter
from urllib.parse import urlparse, urljoin, quote
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

BASE="https://sports.bzzoiro.com/api/v2"
HOST=urlparse(BASE).netloc
SOURCE_REPO="banzajeancy099-code/Kenny_football_v4"
SOURCE_ARTIFACT=16603426733
PRIOR_REPO="banzajeancy099-code/Kenny_test_public"
PRIOR_ARTIFACT=16665665017
LEAGUES={
 "lot6_greece_stoiximan":"Greece Super League 1",
 "lot7_italy_serie_a":"Italy Serie A",
 "lot8_japan_j1":"Japan J1 League",
 "lot13_turkey_1_lig":"Türkiye 1. Lig",
}
SEASON="23/24"
# Registration windows used only to classify historical transfer dates.
# Exceptions and free-agent registrations remain subject to manual review.
WINDOWS={
 "Greece Super League 1":[("summer_2023","2023-07-01","2023-09-11"),("winter_2024","2024-01-01","2024-01-31")],
 "Italy Serie A":[("summer_2023","2023-07-01","2023-09-01"),("winter_2024","2024-01-02","2024-02-01")],
 "Türkiye 1. Lig":[("summer_2023","2023-06-26","2023-09-15"),("winter_2024","2024-01-11","2024-02-09")],
 "Japan J1 League":[("j1_window_1_2023","2023-01-06","2023-03-31"),("j1_window_2_2023","2023-07-21","2023-08-18")],
}
def classify_arrival(competition, date):
 if not date:return "NULL"
 for label,start,end in WINDOWS.get(competition,[]):
  if start<=date<=end:return label
 if date<"2023-01-01":return "pre_2023_existing_or_historical"
 if date<"2023-06-26":return "preseason_or_pre_window_review"
 season_end={"Greece Super League 1":"2024-05-31","Italy Serie A":"2024-05-31","Türkiye 1. Lig":"2024-06-30","Japan J1 League":"2023-12-31"}.get(competition,"2024-06-30")
 if date<=season_end:return "outside_official_window_manual_review"
 return "after_target_season_or_wrong_season_review"
PAUSE=float(os.getenv("BZZOIRO_PAUSE_SECONDS","0.65"))
ALIASES={
 "Monza":["Monza","AC Monza"],"Fiorentina":["Fiorentina","ACF Fiorentina"],
 "Amed Sportif Faaliyetler":["Amed Sportif Faaliyetler","Amed SK","Amedspor"],
 "Keçiörengücü":["Keçiörengücü","Ankara Keçiörengücü"],
 "Olympiacos Piraeus":["Olympiacos Piraeus","Olympiacos FC"],
}
def norm(v):
 s=unicodedata.normalize("NFKD",str(v or ""))
 s="".join(c for c in s if not unicodedata.combining(c)).lower()
 return re.sub(r"[^a-z0-9]+"," ",s).strip()
def family(v):
 n=norm(v)
 if n in {"g","goalkeeper","keeper"} or "goalkeeper" in n:return "GK"
 if n=="d" or any(x in n for x in ("back","defender","defence","defense","sweeper")):return "DEF"
 if n=="m" or "midfield" in n:return "MID"
 if n=="f" or any(x in n for x in ("forward","striker","winger","attacker")):return "FWD"
 return "UNKNOWN"
def natset(v):
 if isinstance(v,str):v=[v]
 return {{"turkiye":"turkey","turkish":"turkey"}.get(norm(x),norm(x)) for x in (v or [])}
def unwrap(d):return d.get("data") if isinstance(d.get("data"),dict) else d
def list_results(d):
 d=unwrap(d)
 for k in ("results","players"):
  if isinstance(d.get(k),list):return [x for x in d[k] if isinstance(x,dict)]
 return []
def transfer_list(d):
 for k in ("transfers","results","data"):
  v=d.get(k)
  if isinstance(v,list):return [x for x in v if isinstance(x,dict)]
  if isinstance(v,dict):
   for kk in ("transfers","results"):
    if isinstance(v.get(kk),list):return [x for x in v[kk] if isinstance(x,dict)]
 return []
class StripAuthOnCrossHostRedirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  old=urlparse(req.full_url);new=urlparse(newurl)
  hdrs={k:v for k,v in req.headers.items()
        if not (k.lower()=="authorization" and old.netloc!=new.netloc)}
  return Request(newurl,headers=hdrs,origin_req_host=req.origin_req_host,
                 unverifiable=True,method="GET")
def artifact_zip(repo,artifact_id,token):
 url=f"https://api.github.com/repos/{repo}/actions/artifacts/{artifact_id}/zip"
 headers={"Accept":"application/vnd.github+json","User-Agent":"Kenny-2023-24-resume"}
 if token:headers["Authorization"]="Bearer "+token
 req=Request(url,headers=headers)
 opener=build_opener(StripAuthOnCrossHostRedirect())
 try:
  with opener.open(req,timeout=120) as r:return r.read()
 except HTTPError as e:
  if token and e.code in (401,403,404) and repo==SOURCE_REPO:
   req=Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"Kenny-2023-24-resume"})
   with opener.open(req,timeout=120) as r:return r.read()
  raise
def read_zip_json(raw,filename):
 with zipfile.ZipFile(__import__("io").BytesIO(raw)) as z:
  names=[n for n in z.namelist() if n.endswith(filename)]
  if not names:raise RuntimeError("artifact_missing_"+filename)
  return json.loads(z.read(names[0]))
def load_missing_rows(source_token,token):
 source=artifact_zip(SOURCE_REPO,SOURCE_ARTIFACT,source_token)
 prior=artifact_zip(PRIOR_REPO,PRIOR_ARTIFACT,token or source_token)
 previous_report=read_zip_json(prior,"bzzoiro_arrival_date_mass_report.json")
 done={(str(x.get("tm_player_id")),str(x.get("competition")),str(x.get("season")),str(x.get("club")))
       for x in previous_report.get("results",[])
       if x.get("competition")=="Italy Serie A" and str(x.get("season"))==SEASON}
 rows=[]
 seen=set()
 with zipfile.ZipFile(__import__("io").BytesIO(source)) as z:
  for name in z.namelist():
   if not name.endswith("/squad.json"):continue
   parts=name.split("/")
   # This run is deliberately limited to the 2023/24 Italian Serie A.
   if len(parts)<5 or parts[1]!="lot7_italy_serie_a":continue
   d=json.loads(z.read(name))
   if str(d.get("season_label") or "")!=SEASON:continue
   for p in d.get("items") or []:
    pid=str(p.get("player_id") or "").strip()
    if not pid:continue
    row={"competition":"Italy Serie A","season":SEASON,"tm_player_id":pid,
      "name":p.get("name"),"dob":p.get("date_of_birth"),"nationalities":p.get("nationalities") or [],
      "position":p.get("position"),"club":d.get("club"),"tm_joined":p.get("joined")}
    k=(pid,row["competition"],SEASON,row["club"])
    if k in done or k in seen:continue
    seen.add(k);rows.append(row)
 return rows,done
class Collector:
 def __init__(self,key):self.key=key;self.calls=0;self.consecutive_429=0;self.types=Counter();self.candidates=Counter()
 def api(self,path):
  url=path if str(path).startswith("https://") else f"{BASE}/{str(path).lstrip('/')}"
  u=urlparse(url)
  if u.netloc!=HOST or not u.path.startswith("/api/v2/"):raise RuntimeError("unsafe_api_url")
  last=None
  for attempt in range(6):
   self.calls+=1
   req=Request(url,headers={"Authorization":"Token "+self.key,"Accept":"application/json","User-Agent":"Kenny-2023-24-Arrival-Resume/1.0"})
   try:
    with urlopen(req,timeout=30) as r:d=json.loads(r.read().decode("utf-8"))
    if not isinstance(d,dict):raise RuntimeError("unexpected_json_type")
    self.consecutive_429=0;time.sleep(PAUSE);return d
   except HTTPError as e:
    last="http_"+str(e.code)
    if e.code==429:
     self.consecutive_429+=1
     if self.consecutive_429>=8:raise RuntimeError("rate_limit_circuit_breaker_8_consecutive_429")
     time.sleep(min(180,15*(2**attempt)))
    elif e.code in (500,502,503,504):time.sleep(5*(attempt+1))
    else:raise RuntimeError(last)
   except (URLError,TimeoutError,json.JSONDecodeError) as e:
    last="request_failed_"+type(e).__name__;time.sleep(3*(attempt+1))
  raise RuntimeError(last or "request_failed")
 def transfers(self,pid):
  first=self.api(f"players/{pid}/transfers/")
  rows=transfer_list(first);nxt=first.get("next");pages=1;seen=set()
  while nxt and pages<50:
   if nxt in seen:raise RuntimeError("transfer_pagination_loop")
   seen.add(nxt);d=self.api(urljoin(BASE+"/",nxt));rows.extend(transfer_list(d));pages+=1;nxt=d.get("next")
  return rows,pages,not bool(nxt)
def main():
 key=os.getenv("BZZOIRO_API_KEY_5","").strip()
 if not key:print(json.dumps({"fatal":"missing_BZZOIRO_API_KEY_5"}));return 2
 token=os.getenv("GITHUB_TOKEN","")
 source_token=os.getenv("KENNY_SOURCE_REPO_TOKEN","").strip()
 if not source_token:print(json.dumps({"fatal":"missing_KENNY_SOURCE_REPO_TOKEN"}));return 2
 rows,previous=load_missing_rows(source_token,token)
 byid={}
 for r in rows:byid.setdefault(r["tm_player_id"],[]).append(r)
 c=Collector(key);out=[];identity=Counter();api_errors=Counter()
 for i,(tmid,group) in enumerate(sorted(byid.items()),1):
  first=group[0]
  if len({norm(x["name"]) for x in group})!=1 or len({str(x["dob"] or "") for x in group})!=1:
   status="MANUAL_REVIEW_conflicting_roster_identity";profile_ok=False
  else:
   try:
    d=c.api("players/?name="+quote(str(first["name"] or "")))
    exact=[p for p in list_results(d) if norm(p.get("name") or p.get("full_name"))==norm(first["name"])]
    if len(exact)!=1:raise RuntimeError("manual_review_exact_name_candidates_"+str(len(exact)))
    pid=exact[0].get("id") or exact[0].get("player_id")
    if not pid:raise RuntimeError("missing_bzzoiro_player_id")
    prof=unwrap(c.api(f"players/{pid}/"))
    bnat=prof.get("nationality");bpos=prof.get("position") or prof.get("specific_position") or ""
    if isinstance(bnat,str):bnat=[bnat]
    checks={"name":norm(prof.get("name") or prof.get("full_name") or exact[0].get("name"))==norm(first["name"]),
      "dob":bool(prof.get("date_of_birth")) and str(prof.get("date_of_birth"))==str(first["dob"] or ""),
      "nationality":bool(natset(first["nationalities"]) & natset(bnat)),
      "position":family(first["position"])!="UNKNOWN" and family(first["position"])==family(bpos)}
    if not all(checks.values()):
     status="MANUAL_REVIEW_identity_checks";profile_ok=False
    else:
     profile_ok=True;tr,pages,complete=c.transfers(pid)
     for t in tr:c.types[str(t.get("transfer_type") if t.get("transfer_type") is not None else "MISSING")]+=1
     for rr in group:
      aliases={norm(x) for x in ALIASES.get(rr["club"],[rr["club"]])}
      matches=[]
      for t in tr:
       dt=str(t.get("transfer_date") or "")[:10]
       if norm(t.get("to_team_name")) in aliases and re.fullmatch(r"\d{4}-\d{2}-\d{2}",dt):
        matches.append((dt,str(t.get("transfer_type") if t.get("transfer_type") is not None else "MISSING")))
      joined=str(rr.get("tm_joined") or "")[:10]
      hits=[code for dt,code in matches if dt==joined]
      unique=sorted({dt for dt,_ in matches})
      if not complete:st="NULL_transfer_history_incomplete";arrival=None
      elif len(hits)==1 and not joined.endswith("-01"):st="candidate_cross_source_match";arrival=joined
      elif len(hits)>1 and not joined.endswith("-01"):st="NULL_duplicate_reference_date";arrival=None
      elif joined.endswith("-01") and joined in unique:st="NULL_suspected_first_day_placeholder";arrival=None
      elif len(unique)>1:st="NULL_multiple_club_arrival_dates";arrival=None
      else:st="NULL_no_club_arrival_match";arrival=None
      for code in hits:c.candidates[code]+=1
      out.append({"tm_player_id":tmid,"competition":rr["competition"],"season":SEASON,"club":rr["club"],
        "arrival_date":arrival,"arrival_period":classify_arrival(rr["competition"],arrival),"status":st,"candidate_transfer_type_codes":sorted(set(hits)),
        "transfer_history_pages":pages,"transfer_history_complete":complete})
   except RuntimeError as e:
    status="UNVERIFIED_"+str(e);profile_ok=False
    api_errors[str(e)]+=1
  if not profile_ok:
   for rr in group:out.append({"tm_player_id":tmid,"competition":rr["competition"],"season":SEASON,
    "club":rr["club"],"arrival_date":None,"status":status})
  if i%50==0:
   with open("bzzoiro_arrival_2023_24_checkpoint.jsonl","a") as f:
    f.write(json.dumps({"unique_players_processed":i,"rows_emitted":len(out),"api_calls":c.calls})+"\n")
   print(json.dumps({"progress_unique_players":i,"total_unique_players":len(byid),"rows_emitted":len(out),"api_calls":c.calls}),flush=True)
  if c.consecutive_429>=8:break
 counts=Counter(x["status"] for x in out)
 bycomp={}
 for league in ["Italy Serie A"]:
  items=[x for x in out if x["competition"]==league]
  bycomp[league]={"rows":len(items),"date_candidates":sum(bool(x["arrival_date"]) for x in items),
    "null_or_review":sum(not x["arrival_date"] for x in items)}
 report={"scope":{"season":SEASON,"competitions":["Italy Serie A"],"missing_roster_rows":len(rows),
   "unique_players_to_query":len(byid),"previously_processed_rows_excluded":len(previous),"full_recollection":False,"recollection_mode":"ITALY_ONLY_UNPROCESSED","window_classification":"provisional_official_registration_windows; exceptions_manual_review"},
  "credential_source":"BZZOIRO_API_KEY_5 only","read_only":True,"database_writes":False,"training":False,"odds":False,
  "transfer_type_interpretation":"raw codes only; meanings not assumed","results":out,
  "summary":{"rows_expected":len(rows),"rows_processed":len(out),"complete":len(out)==len(rows) and c.consecutive_429<8,
   "date_candidates":sum(bool(x["arrival_date"]) for x in out),"status_counts":dict(counts),
   "by_competition":bycomp,"api_calls":c.calls,"transfer_type_code_counts":dict(c.types),
   "candidate_code_counts":dict(c.candidates),"api_errors":dict(api_errors)}}
 with open("bzzoiro_arrival_2023_24_resume_report.json","w") as f:json.dump(report,f,ensure_ascii=False,indent=2)
 print(json.dumps({"summary":report["summary"]},ensure_ascii=False),flush=True)
 return 0 if report["summary"]["complete"] else 1
if __name__=="__main__":raise SystemExit(main())
