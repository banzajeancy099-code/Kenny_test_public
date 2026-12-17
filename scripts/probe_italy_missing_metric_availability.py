#!/usr/bin/env python3
"""Bounded Bzzoiro metric-availability probe; read-only, six stats calls maximum."""
import argparse, hashlib, json, os, re, time, urllib.error, urllib.request
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
SEASONS = ("2023_24", "2024_25", "2025_26")
DEFAULT_EVENTS_PER_SEASON = 6
PREVIOUSLY_SAMPLED_EVENT_IDS = {312967,312777,307292,307307,1083,1094}
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")
METRICS = {
    "attack","attack_pct","ball_safe","ball_safe_pct","big_chances","big_chances_missed",
    "big_chances_scored","big_saves","blocked_shots","dangerous_attack","dangerous_attack_pct",
    "distance_covered","distance_covered_by_outfield_players","errors_lead_to_a_goal",
    "errors_lead_to_a_shot","expected_goals_on_target","final_third_phase.pct",
    "final_third_phase.total","final_third_phase.value","fouled_in_final_third",
    "goalkeeper_saves","goals_prevented","high_claims","high_speed_running","hit_woodwork",
    "number_of_sprints","offsides","penalty_saves","punches","sprinting","through_balls",
    "total_saves","touches_in_penalty_area","xg.actual","xg.estimated"
}
def safe_key(k):
    return re.sub(r"[^a-z0-9_]", "", str(k).lower())
def forbidden_key(k):
    z=safe_key(k)
    return any(x in z for x in FORBIDDEN)
def clean(obj):
    if isinstance(obj,dict):
        return {k:clean(v) for k,v in obj.items() if not forbidden_key(k)}
    if isinstance(obj,list):
        return [clean(v) for v in obj]
    return obj
def flatten(obj,prefix=""):
    out={}
    if isinstance(obj,dict):
        for k,v in obj.items():
            if forbidden_key(k): continue
            path=f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v,dict): out.update(flatten(v,path))
            else: out[path]=v
    elif isinstance(obj,list):
        for i,v in enumerate(obj): out.update(flatten(v,f"{prefix}[{i}]"))
    return out
def metric_leaf(path):
    p=path.lower()
    for m in METRICS:
        if p==m or p.endswith("."+m) or p.endswith("."+m.replace(".",".")):
            return m
    return None
def req(token,event_id):
    url=f"{BASE}/events/{event_id}/stats/"
    q=urllib.request.Request(url,headers={"Authorization":f"Token {token}","Accept":"application/json","User-Agent":"Kenny-KTE-metric-availability-probe/1.0"})
    try:
        with urllib.request.urlopen(q,timeout=45) as r:
            return json.loads(r.read().decode("utf-8")),r.status
    except urllib.error.HTTPError as e:
        if e.code==429: raise RuntimeError("BZZOIRO_429_STOP: immediate stop; no further requests")
        raise RuntimeError(f"HTTP_{e.code}: {e.read().decode('utf-8','replace')[:300]}")
def read_archive(root,season):
    records=[]
    for f in sorted((root/season/"events").glob("*.json")):
        try:
            env=json.loads(f.read_text(encoding="utf-8"))
            detail=env.get("event_detail") or {}
            eid=env.get("event_id") or detail.get("id") or f.stem
            stats=env.get("team_match_stats") or {}
            if isinstance(stats,dict) and isinstance(stats.get("stats"),dict): stats=stats["stats"]
            flat=flatten(stats)
            present={metric_leaf(k) for k,v in flat.items() if v is not None}
            records.append({"event_id":int(eid),"file":f.name,"date":detail.get("event_date"),"missing":len(METRICS-present),"present":sorted(x for x in present if x)})
        except Exception:
            continue
    return records
def select(records, events_per_season, excluded):
    # Exclude the first probe and select the widest deterministic gap sample.
    records=[r for r in records if r["event_id"] not in excluded]
    records.sort(key=lambda r:(-r["missing"],r["event_id"]))
    chosen=records[:events_per_season]
    if len(chosen)<events_per_season:
        raise RuntimeError(f"Insufficient unique archive events: need {events_per_season}, found {len(chosen)}")
    return chosen
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--events-per-season",type=int,default=DEFAULT_EVENTS_PER_SEASON)
    ap.add_argument("--exclude-event-ids",default="")
    a=ap.parse_args()
    if a.events_per_season < 1 or a.events_per_season > 10:
        raise SystemExit("--events-per-season must be between 1 and 10")
    excluded=set(PREVIOUSLY_SAMPLED_EVENT_IDS)
    if a.exclude_event_ids.strip():
        excluded.update(int(x) for x in a.exclude_event_ids.split(",") if x.strip())
    max_calls=a.events_per_season*len(SEASONS)
    token=os.getenv("BZZOIRO_API_KEY_5")
    if not token: raise SystemExit("Missing BZZOIRO_API_KEY_5; no requests sent")
    a.out.mkdir(parents=True,exist_ok=True)
    report={"status":"STARTED","competition":"Italy Serie A","metric_count":len(METRICS),"max_api_calls":max_calls,"events_per_season":a.events_per_season,"api_calls":0,
      "selection":"events per season with the highest number of archived gaps; first-probe event IDs excluded; deterministic event-id tie-break",
      "excluded_event_ids":sorted(excluded),
      "seasons":{},"training":False,"neon_writes":False,"deployment":False,"h3_certified":False,
      "forbidden_fields_excluded":list(FORBIDDEN),"post_match_endpoint_warning":"Stats endpoint responses are observations from the current API and are not evidence of H-3 availability."}
    try:
        for season in SEASONS:
            chosen=select(read_archive(a.root,season),a.events_per_season,excluded)
            report["seasons"][season]={"selected_event_ids":[x["event_id"] for x in chosen],"events":[]}
            for i,event in enumerate(chosen):
                if report["api_calls"]>=max_calls: raise RuntimeError("API_CALL_CAP_REACHED")
                payload,status=req(token,event["event_id"]); report["api_calls"]+=1
                cleaned=clean(payload); flat=flatten(cleaned)
                values={}
                for path,value in flat.items():
                    m=metric_leaf(path)
                    if m: values.setdefault(m,[]).append({"path":path,"state":"EXPLICIT_NULL" if value is None else "BOOLEAN" if isinstance(value,bool) else "NUMERIC" if isinstance(value,(int,float)) else "OTHER","value":value})
                returned=sorted(values)
                report["seasons"][season]["events"].append({
                    "event_id":event["event_id"],"archive_file":event["file"],"archive_missing_metric_count":event["missing"],
                    "http_status":status,"returned_target_metrics":returned,
                    "target_metrics_not_found_in_response":sorted(METRICS-set(returned)),
                    "metric_values":values,"response_sha256":hashlib.sha256(json.dumps(cleaned,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                })
                raw=json.dumps(cleaned,ensure_ascii=False,indent=2).encode()
                (a.out/f"{season}_event_{event['event_id']}_stats.json").write_bytes(raw)
                time.sleep(.4)
        # Aggregate per metric: events with a non-null returned value vs null-only / absent.
        totals={}
        for season_data in report["seasons"].values():
            for event in season_data["events"]:
                for m in METRICS:
                    vals=event["metric_values"].get(m,[])
                    state="ABSENT_FROM_RESPONSE" if not vals else "EXPLICIT_NULL_ONLY" if all(v["state"]=="EXPLICIT_NULL" for v in vals) else "VALUE_RETURNED"
                    totals.setdefault(m,[]).append(state)
        report["metric_summary"]=[]
        for m in sorted(METRICS):
            states=totals.get(m,[])
            report["metric_summary"].append({"metric":m,"sampled_events":len(states),
              "events_with_value":sum(s=="VALUE_RETURNED" for s in states),
              "events_null_only":sum(s=="EXPLICIT_NULL_ONLY" for s in states),
              "events_absent":sum(s=="ABSENT_FROM_RESPONSE" for s in states),
              "availability":"OBSERVED_IN_SAMPLE" if any(s=="VALUE_RETURNED" for s in states) else "NOT_OBSERVED_IN_SAMPLE"})
        report["status"]="PROBE_COMPLETED"
    except Exception as e:
        report["error"]=str(e); report["status"]="STOPPED_ON_429" if "BZZOIRO_429_STOP" in str(e) else "PROBE_FAILED"
        report["stopped_on_429"]="BZZOIRO_429_STOP" in str(e)
    raw=json.dumps(report,ensure_ascii=False,indent=2).encode()
    (a.out/"metric_availability_probe.json").write_bytes(raw)
    (a.out/"metric_availability_probe.sha256").write_text(hashlib.sha256(raw).hexdigest()+"  metric_availability_probe.json\n")
    print(json.dumps({k:report.get(k) for k in ("status","api_calls","seasons","metric_summary","error","stopped_on_429","h3_certified")},ensure_ascii=False,indent=2))
    if report["status"]!="PROBE_COMPLETED": raise SystemExit(1)
if __name__=="__main__": main()
