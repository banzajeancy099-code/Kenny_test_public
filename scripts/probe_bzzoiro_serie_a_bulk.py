#!/usr/bin/env python3
"""Read-only bulk probe for Bzzoiro stats, lineups and incidents."""
import json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter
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
    url = f"{BASE}/events/{event_id}/{route}/"
    for attempt in range(6):
        req = urllib.request.Request(url, headers={
            "Authorization": f"Token {token}", "Accept": "application/json",
            "User-Agent": "Kenny-Bzzoiro-SerieA-coverage-audit/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                return res.status, json.loads(res.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:250]
            if e.code == 429 or 500 <= e.code < 600:
                wait = int(e.headers.get("Retry-After", min(60, 2 ** (attempt + 1))))
                time.sleep(max(1, wait))
                continue
            return e.code, None, body
        except Exception as e:
            if attempt < 5:
                time.sleep(min(30, 2 ** (attempt + 1)))
                continue
            return None, None, type(e).__name__
    return None, None, "retry_exhausted"

def rows_for(payload, keys):
    if isinstance(payload, list): return payload
    if isinstance(payload, dict):
        for k in keys:
            if isinstance(payload.get(k), list): return payload[k]
    return []

def inspect(route, payload):
    if route == "stats" and isinstance(payload, dict):
        stats = payload.get("stats") or {}
        avg = payload.get("average_positions") or {}
        return {
            "first_half_stats": isinstance(stats, dict) and isinstance(stats.get("first_half"), dict),
            "second_half_stats": isinstance(stats, dict) and isinstance(stats.get("second_half"), dict),
            "average_positions_home": len(rows_for(avg.get("home"), ("players","results","data"))) if isinstance(avg,dict) else 0,
            "average_positions_away": len(rows_for(avg.get("away"), ("players","results","data"))) if isinstance(avg,dict) else 0,
            "average_positions_half_split": isinstance(avg,dict) and ("first_half" in avg or "second_half" in avg),
        }
    if route == "lineups":
        txt = json.dumps(payload).lower()
        return {"formation_field": "formation" in txt, "confirmed_marker": "confirmed" in txt,
                "starting_xi_marker": any(s in txt for s in ("starting", "start_xi", "lineup"))}
    if route == "incidents":
        rows = rows_for(payload, ("incidents","results","data"))
        subs = [x for x in rows if isinstance(x,dict) and "sub" in str(x.get("type",x.get("incident_type",""))).lower()]
        return {"incident_count":len(rows),"substitution_count":len(subs),
                "subs_with_period_second":sum(x.get("period_second") is not None for x in subs),
                "subs_with_added_time":sum(x.get("added_time") is not None for x in subs),
                "formation_change_count":sum("formation_change" in str(x).lower() for x in rows)}
    return {"payload_type":type(payload).__name__}

def main():
    token = os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
    if not token:
        print("ERROR: missing BZZOIRO_API_KEY_5/BZZOIRO_API_KEY; no requests made.")
        return 2
    manifest = json.loads(Path("data/manifests/bzzoiro_serie_a_2023_24_event_ids.json").read_text())
    ids = manifest["event_ids"]
    out = Path("bzzoiro_serie_a_2023_24_bulk_probe")
    out.mkdir(exist_ok=True)
    summary = {"competition":manifest["competition"],"season":manifest["season"],
      "expected_matches":len(ids),"routes":list(ROUTES),"read_only":True,
      "training":False,"neon_writes":False,"odds_requested":False,"h2h_requested":False,
      "matches":[]}
    status_counts = Counter()
    feature_counts = Counter()
    for index, event_id in enumerate(ids,1):
        item={"event_id":event_id,"routes":{}}
        for route in ROUTES:
            status,payload,error=get(token,event_id,route)
            status_counts[f"{route}:{status if status is not None else 'ERROR'}"] += 1
            info={"http_status":status,"error":error}
            if payload is not None:
                payload=clean(payload)
                target=out / f"{event_id}_{route}.json"
                target.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
                info["saved_file"]=target.name
                info["inspection"]=inspect(route,payload)
                for k,v in info["inspection"].items():
                    if isinstance(v,bool): feature_counts[f"{route}.{k}:{v}"] += 1
                    elif isinstance(v,int): feature_counts[f"{route}.{k}"] += v
            item["routes"][route]=info
            time.sleep(0.25)
        summary["matches"].append(item)
        if index % 10 == 0:
            print(f"PROGRESS {index}/{len(ids)} matches; {index*3} endpoint calls",flush=True)
    summary["endpoint_status_counts"]=dict(status_counts)
    summary["aggregate_feature_counts"]=dict(feature_counts)
    summary["successful_matches_all_routes"]=sum(all(m["routes"][r]["http_status"]==200 for r in ROUTES) for m in summary["matches"])
    summary["api_calls"]=len(ids)*len(ROUTES)
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k not in ("matches",)},ensure_ascii=False,indent=2))
    return 0 if summary["successful_matches_all_routes"]==len(ids) else 1

if __name__=="__main__":
    sys.exit(main())
