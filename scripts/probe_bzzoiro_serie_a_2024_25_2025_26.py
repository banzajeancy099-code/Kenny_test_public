#!/usr/bin/env python3
"""Read-only bulk probe for Bzzoiro stats, lineups and incidents, two seasons."""
import json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
ROUTES = ("stats", "lineups", "incidents")
BLOCKED = re.compile(r"(head.?to.?head|odds|cote)", re.I)

def clean(v):
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items() if not BLOCKED.search(str(k))}
    if isinstance(v, list):
        return [clean(x) for x in v]
    return v

def get(token, event_id, route):
    url=f"{BASE}/events/{event_id}/{route}/"
    for attempt in range(6):
        req=urllib.request.Request(url,headers={"Authorization":f"Token {token}","Accept":"application/json","User-Agent":"Kenny-Bzzoiro-SerieA-coverage-audit/1.0"})
        try:
            with urllib.request.urlopen(req,timeout=60) as res:
                return res.status,json.loads(res.read().decode("utf-8")),None
        except urllib.error.HTTPError as e:
            body=e.read().decode("utf-8","replace")[:250]
            if e.code==429 or 500<=e.code<600:
                time.sleep(max(1,int(e.headers.get("Retry-After",min(60,2**(attempt+1))))))
                continue
            return e.code,None,body
        except Exception as e:
            if attempt<5:
                time.sleep(min(30,2**(attempt+1))); continue
            return None,None,type(e).__name__
    return None,None,"retry_exhausted"

def rows(payload,keys):
    if isinstance(payload,list): return payload
    if isinstance(payload,dict):
        for k in keys:
            if isinstance(payload.get(k),list): return payload[k]
    return []

def inspect(route,p):
    if route=="stats" and isinstance(p,dict):
        s=p.get("stats") or {}; a=p.get("average_positions") or {}
        return {"first_half_stats":isinstance(s,dict) and isinstance(s.get("first_half"),dict),
          "second_half_stats":isinstance(s,dict) and isinstance(s.get("second_half"),dict),
          "average_positions_home":len(rows(a.get("home"),("players","results","data"))) if isinstance(a,dict) else 0,
          "average_positions_away":len(rows(a.get("away"),("players","results","data"))) if isinstance(a,dict) else 0,
          "average_positions_half_split":isinstance(a,dict) and ("first_half" in a or "second_half" in a)}
    if route=="lineups":
        t=json.dumps(p).lower()
        return {"formation_field":"formation" in t,"confirmed_marker":"confirmed" in t,
          "starting_xi_marker":any(x in t for x in ("starting","start_xi","lineup"))}
    if route=="incidents":
        rr=rows(p,("incidents","results","data"))
        ss=[x for x in rr if isinstance(x,dict) and "sub" in str(x.get("type",x.get("incident_type",""))).lower()]
        return {"incident_count":len(rr),"substitution_count":len(ss),
          "subs_with_period_second":sum(x.get("period_second") is not None for x in ss),
          "subs_with_added_time":sum(x.get("added_time") is not None for x in ss),
          "formation_change_count":sum("formation_change" in str(x).lower() for x in rr)}
    return {"payload_type":type(p).__name__}

def main():
    token=os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
    if not token:
        print("ERROR: missing BZZOIRO_API_KEY_5/BZZOIRO_API_KEY; no requests made."); return 2
    m=json.loads(Path("data/manifests/bzzoiro_serie_a_2024_25_2025_26_event_ids.json").read_text())
    out=Path("bzzoiro_serie_a_2024_25_2025_26_bulk_probe"); out.mkdir(exist_ok=True)
    status=Counter(); features=defaultdict(Counter); summaries=[]; total=len(m["matches"])
    for i,match in enumerate(m["matches"],1):
        season=match["season"]; eid=match["event_id"]; folder=out/season; folder.mkdir(exist_ok=True)
        item={"season":season,"event_id":eid,"routes":{}}
        for route in ROUTES:
            code,payload,error=get(token,eid,route); status[f"{route}:{code if code is not None else 'ERROR'}"]+=1
            info={"http_status":code,"error":error}
            if payload is not None:
                payload=clean(payload); name=f"{eid}_{route}.json"
                (folder/name).write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
                info["saved_file"]=f"{season}/{name}"; info["inspection"]=inspect(route,payload)
                for k,v in info["inspection"].items():
                    if isinstance(v,bool): features[season][f"{route}.{k}:{v}"]+=1
                    elif isinstance(v,int): features[season][f"{route}.{k}"]+=v
            item["routes"][route]=info; time.sleep(0.25)
        summaries.append(item)
        if i%10==0: print(f"PROGRESS {i}/{total} matches; {i*3} endpoint calls",flush=True)
    byseason={}
    for season in m["seasons"]:
        subset=[x for x in summaries if x["season"]==season]
        byseason[season]={"matches":len(subset),"successful_matches_all_routes":sum(all(x["routes"][r]["http_status"]==200 for r in ROUTES) for x in subset),
          "feature_counts":dict(features[season])}
    report={"competition":m["competition"],"seasons":m["seasons"],"expected_matches":total,"api_calls":total*3,
      "endpoint_status_counts":dict(status),"by_season":byseason,"read_only":True,"training":False,
      "neon_writes":False,"odds_requested":False,"h2h_requested":False,"matches":summaries}
    (out/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="matches"},ensure_ascii=False,indent=2))
    return 0 if sum(x["successful_matches_all_routes"] for x in byseason.values())==total else 1
if __name__=="__main__": sys.exit(main())
