#!/usr/bin/env python3
"""Mass read-only recovery of Serie A match statistics from Bzzoiro."""
import hashlib, json, os, re, time, urllib.error, urllib.request
from pathlib import Path

BASE="https://sports.bzzoiro.com/api/v2"
SEASONS=("2023_24","2024_25","2025_26")
FORBIDDEN=("odds","cote","bookmaker","h2h","head_to_head")
METRICS={
"attack","attack_pct","ball_safe","ball_safe_pct","big_chances","big_chances_missed",
"big_chances_scored","big_saves","blocked_shots","dangerous_attack","dangerous_attack_pct",
"distance_covered","distance_covered_by_outfield_players","errors_lead_to_a_goal","errors_lead_to_a_shot",
"expected_goals_on_target","final_third_phase.pct","final_third_phase.total","final_third_phase.value",
"fouled_in_final_third","goalkeeper_saves","goals_prevented","high_claims","high_speed_running",
"hit_woodwork","number_of_sprints","offsides","penalty_saves","punches","sprinting","through_balls",
"total_saves","touches_in_penalty_area","xg.actual","xg.estimated"}
PREVIOUS={312967,312777,307292,307307,1083,1094,312877,312937,313013,313075,313094,312881,
307298,307299,307313,307439,307498,307558,1075,1078,1086,1089,1100,1233}
def forbidden(k):
    z=re.sub(r"[^a-z0-9_]","",str(k).lower())
    return any(x in z for x in FORBIDDEN)
def clean(x):
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items() if not forbidden(k)}
    if isinstance(x,list): return [clean(v) for v in x]
    return x
def flatten(x,p=""):
    o={}
    if isinstance(x,dict):
        for k,v in x.items():
            if forbidden(k): continue
            q=f"{p}.{k}" if p else str(k)
            if isinstance(v,dict): o.update(flatten(v,q))
            else: o[q]=v
    elif isinstance(x,list):
        for i,v in enumerate(x): o.update(flatten(v,f"{p}[{i}]"))
    return o
def metric_for(path):
    p=path.lower()
    for m in METRICS:
        if p==m or p.endswith("."+m): return m
    return None
def archive_events(root):
    out=[]
    for season in SEASONS:
        files=sorted((root/season/"events").glob("*.json"))
        for f in files:
            try:
                x=json.loads(f.read_text(encoding="utf-8"))
                detail=x.get("event_detail") or {}
                eid=int(x.get("event_id") or detail.get("id") or f.stem)
                if eid in PREVIOUS: continue
                out.append({"season":season,"event_id":eid,"file":f.name})
            except Exception as e:
                out.append({"season":season,"event_id":None,"file":f.name,"archive_error":str(e)})
    return out
def request(token,eid):
    url=f"{BASE}/events/{eid}/stats/"
    req=urllib.request.Request(url,headers={"Authorization":f"Token {token}","Accept":"application/json","User-Agent":"Kenny-KTE-historical-metric-recovery/1.0"})
    try:
        with urllib.request.urlopen(req,timeout=45) as r:
            return json.loads(r.read().decode("utf-8")),r.status,None
    except urllib.error.HTTPError as e:
        if e.code==429: return None,429,"HTTP_429_RATE_LIMIT"
        return None,e.code,f"HTTP_{e.code}: {e.read().decode('utf-8','replace')[:250]}"
    except Exception as e:
        return None,None,f"{type(e).__name__}: {str(e)[:250]}"
def main():
    token=os.getenv("BZZOIRO_API_KEY_5")
    if not token: raise SystemExit("Missing BZZOIRO_API_KEY_5; no requests sent")
    root=Path("data/raw/bzzoiro_historical/italy_serie_a")
    out=Path("artifacts/italy_serie_a_mass_metric_collection")
    out.mkdir(parents=True,exist_ok=True)
    events=archive_events(root)
    valid=[x for x in events if x.get("event_id") is not None]
    ids=[x["event_id"] for x in valid]
    if len(ids)!=len(set(ids)): raise SystemExit("Duplicate event IDs in archive; refusing mass collection")
    expected={"2023_24":380,"2024_25":380,"2025_26":380}
    counts={s:sum(x["season"]==s for x in valid) for s in SEASONS}
    if counts!=expected: raise SystemExit(f"Archive season counts mismatch; refusing collection: {counts}")
    report={"status":"STARTED","competition":"Italy Serie A","seasons":counts,"archive_events":len(valid),
      "previously_sampled_event_ids_excluded":sorted(PREVIOUS),"planned_api_calls":len(valid),
      "api_calls_started":0,"responses_saved":0,"http_errors":0,"stopped_on_429":False,
      "h3_certified":False,"training":False,"neon_writes":False,"deployment":False,
      "original_archive_modified":False,"missing_values_imputed":False,
      "forbidden_fields_removed":list(FORBIDDEN),"metric_count":len(METRICS),
      "endpoint_warning":"Post-match stats endpoint responses are historical observations only; they do not prove H-3 pre-kickoff availability.",
      "events":[]}
    summary={m:{"events_with_value":0,"events_null_only":0,"events_absent":0} for m in sorted(METRICS)}
    for n,e in enumerate(valid,1):
        eid=e["event_id"]; report["api_calls_started"]+=1
        payload,status,error=request(token,eid)
        row={"season":e["season"],"event_id":eid,"archive_file":e["file"],"http_status":status}
        if status==429:
            row["error"]="HTTP_429_RATE_LIMIT"; report["events"].append(row)
            report["stopped_on_429"]=True; report["status"]="STOPPED_ON_429"
            break
        if error:
            row["error"]=error; report["http_errors"]+=1
            for m in METRICS: summary[m]["events_absent"]+=1
        else:
            cleaned=clean(payload)
            raw=json.dumps(cleaned,ensure_ascii=False,sort_keys=True,indent=2).encode()
            digest=hashlib.sha256(raw).hexdigest()
            (out/f"{e['season']}_event_{eid}_stats.json").write_bytes(raw)
            flat=flatten(cleaned); vals={}
            for path,value in flat.items():
                m=metric_for(path)
                if m: vals.setdefault(m,[]).append({"path":path,"state":"EXPLICIT_NULL" if value is None else "BOOLEAN" if isinstance(value,bool) else "NUMERIC" if isinstance(value,(int,float)) else "OTHER","value":value})
            row.update({"response_sha256":digest,"returned_target_metrics":sorted(vals),
                        "target_metrics_not_found":sorted(METRICS-set(vals))})
            report["responses_saved"]+=1
            for m in METRICS:
                v=vals.get(m,[])
                if not v: summary[m]["events_absent"]+=1
                elif all(z["state"]=="EXPLICIT_NULL" for z in v): summary[m]["events_null_only"]+=1
                else: summary[m]["events_with_value"]+=1
        report["events"].append(row)
        if n%25==0:
            report["progress"]={"processed":n,"planned":len(valid),"saved":report["responses_saved"],"errors":report["http_errors"]}
            (out/"collection_progress.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        time.sleep(0.6)
    if report["status"]=="STARTED":
        report["status"]="COMPLETED" if report["responses_saved"]==len(valid) else "COMPLETED_WITH_ERRORS"
    report["metric_summary"]=[{"metric":m,**summary[m]} for m in sorted(METRICS)]
    report["completed_api_calls"]=report["api_calls_started"]
    data=json.dumps(report,ensure_ascii=False,indent=2).encode()
    (out/"mass_collection_report.json").write_bytes(data)
    (out/"mass_collection_report.sha256").write_text(hashlib.sha256(data).hexdigest()+"  mass_collection_report.json\n",encoding="utf-8")
    (out/"mass_collection_report.md").write_text(
      "# Rapport de collecte massive — Serie A\n\n"+
      f"- Statut : {report['status']}\n- Matchs dans l'archive : {len(valid)}\n"+
      f"- Appels démarrés : {report['api_calls_started']}\n- Réponses sauvegardées : {report['responses_saved']}\n"+
      f"- Erreurs HTTP/réseau : {report['http_errors']}\n- Arrêt 429 : {report['stopped_on_429']}\n"+
      "- Certification H-3 : NON\n- Entraînement / Neon / déploiement : NON\n\n"+
      "Les réponses stats sont des observations post-match et ne prouvent pas la disponibilité avant le coup d'envoi. Les originaux ne sont pas modifiés; aucune valeur absente n'est remplacée par zéro.\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"planned":len(valid),"calls":report["api_calls_started"],
      "saved":report["responses_saved"],"errors":report["http_errors"],"stopped_on_429":report["stopped_on_429"],
      "metric_summary":report["metric_summary"]},ensure_ascii=False,indent=2))
    if report["status"] not in ("COMPLETED","COMPLETED_WITH_ERRORS"): raise SystemExit(1)
if __name__=="__main__": main()
