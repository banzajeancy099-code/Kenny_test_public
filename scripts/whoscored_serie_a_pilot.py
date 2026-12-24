#!/usr/bin/env python3
"""Low-volume WhoScored/Apify pilot for three known Serie A fixtures.

Requires APIFY_API_TOKEN in the environment. Never prints the token.
Outputs sanitized JSON only; no Neon writes, training, odds or H2H.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

ACTOR = "skammato~whoscored-scraper"
BASE = "https://api.apify.com/v2"
BLOCK = re.compile(r"(?:h2h|head.?to.?head|odds|cote)", re.I)
PILOTS = [
    {"season":"2023/2024","date":"2023-08-19","expected_home":"Empoli","expected_away":"Hellas Verona"},
    {"season":"2024/2025","date":"2024-08-17","expected_home":"Genoa","expected_away":"Inter"},
    {"season":"2025/2026","date":"2025-08-23","expected_home":"Genoa","expected_away":"Lecce"},
]

def sanitize(x):
    if isinstance(x, dict):
        return {k:sanitize(v) for k,v in x.items() if not BLOCK.search(str(k))}
    if isinstance(x, list):
        return [sanitize(v) for v in x]
    return x

def request(url, token, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req=urllib.request.Request(url, data=data, method=method, headers={
        "Authorization":f"Bearer {token}", "Content-Type":"application/json",
        "Accept":"application/json", "User-Agent":"Kenny-WhoScored-pilot/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        raw=r.read()
        return json.loads(raw.decode("utf-8")) if raw else {}

def main():
    token=os.getenv("APIFY_API_TOKEN")
    if not token:
        print("ERROR: APIFY_API_TOKEN secret is missing; no scraping was attempted.")
        return 2
    out=Path("whoscored_serie_a_pilot")
    out.mkdir(exist_ok=True)
    report={"provider":"WhoScored via Apify community Actor","actor":ACTOR,
      "scope":"3 match-date pilot","read_only":True,"training":False,
      "neon_writes":False,"odds_requested":False,"h2h_requested":False,
      "matches":[]}
    for pilot in PILOTS:
        # Restrict each run to a single date and a small result count.
        inp={"leagues":["Serie A"],"seasons":[pilot["season"]],
          "dates":[pilot["date"]],"data":True,"skip":0,"limit":10,
          "showFormations":True,"showIncidents":True,
          "includeAttrs":["matchCentreData.events","matchCentreEventTypeJson"]}
        started=request(f"{BASE}/acts/{ACTOR}/runs?waitForFinish=0",token,"POST",inp)
        run_id=started.get("data",{}).get("id")
        if not run_id:
            report["matches"].append({**pilot,"error":"actor_run_id_missing","response":started})
            continue
        status="READY"; detail={}
        for _ in range(90):
            detail=request(f"{BASE}/actor-runs/{run_id}",token)
            status=detail.get("data",{}).get("status","UNKNOWN")
            if status in ("SUCCEEDED","FAILED","ABORTED","TIMED-OUT"):
                break
            time.sleep(5)
        entry={**pilot,"actor_run_id":run_id,"actor_status":status}
        if status=="SUCCEEDED":
            dataset=detail.get("data",{}).get("defaultDatasetId")
            items=request(f"{BASE}/datasets/{dataset}/items?clean=true&format=json",token) if dataset else []
            if isinstance(items,dict): items=[items]
            clean_items=[sanitize(v) for v in items]
            filename=f"{pilot['season'].replace('/','-')}_{pilot['date']}.json"
            (out/filename).write_text(json.dumps(clean_items,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            matched=[]
            for item in clean_items:
                home=str(item.get("home_team","")).casefold()
                away=str(item.get("away_team","")).casefold()
                if pilot["expected_home"].casefold() in home and pilot["expected_away"].casefold() in away:
                    mc=item.get("matchCentreData") or {}
                    h=mc.get("home") or {}; a=mc.get("away") or {}
                    formations=[]
                    for side,team in (("home",h),("away",a)):
                        for f in team.get("formations",[]) or []:
                            formations.append({"side":side,"formationName":f.get("formationName"),
                              "startMinuteExpanded":f.get("startMinuteExpanded"),
                              "endMinuteExpanded":f.get("endMinuteExpanded"),
                              "formationPositions":f.get("formationPositions")})
                    events=mc.get("events") or []
                    entry["matched_fixture"]={"match_id":item.get("match_id"),
                      "home_team":item.get("home_team"),"away_team":item.get("away_team"),
                      "event_count":len(events),"formation_periods":len(formations),
                      "formations":formations,
                      "event_types":{}}
                    for ev in events:
                        typ=(ev.get("type") or {}).get("displayName","unknown")
                        entry["matched_fixture"]["event_types"][typ]=entry["matched_fixture"]["event_types"].get(typ,0)+1
                    matched.append(item.get("match_id"))
            entry["returned_match_documents"]=len(clean_items)
            entry["target_fixture_found"]=bool(matched)
            entry["saved_file"]=filename
        report["matches"].append(entry)
        (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if all(x.get("actor_status")=="SUCCEEDED" and x.get("target_fixture_found") for x in report["matches"]) else 1

if __name__=="__main__":
    sys.exit(main())
