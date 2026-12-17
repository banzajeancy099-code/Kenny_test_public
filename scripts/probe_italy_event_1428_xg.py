#!/usr/bin/env python3
"""Single-event Bzzoiro xG recovery probe for Serie A event 1428. Read-only."""
import json, os, re, time, urllib.error, urllib.request, hashlib
from pathlib import Path
BASE="https://sports.bzzoiro.com/api/v2"
FORBIDDEN=("odds","cote","bookmaker","h2h","head_to_head")
def clean(x):
    if isinstance(x,dict):
        return {k:clean(v) for k,v in x.items() if not any(z in re.sub(r"[^a-z0-9_]","",k.lower()) for z in FORBIDDEN)}
    if isinstance(x,list): return [clean(v) for v in x]
    return x
def req(token,path):
    q=urllib.request.Request(BASE+path,headers={"Authorization":f"Token {token}","Accept":"application/json","User-Agent":"Kenny-KTE-targeted-xg-audit/1.0"})
    try:
        with urllib.request.urlopen(q,timeout=40) as r: return json.loads(r.read().decode()),r.status
    except urllib.error.HTTPError as e:
        if e.code==429: raise RuntimeError("BZZOIRO_429: stopped immediately; no further calls")
        raise RuntimeError(f"HTTP_{e.code}: {e.read().decode('utf-8','replace')[:500]}")
def find_event(root,eid):
    hits=[]
    for f in sorted((root/"2025_26"/"events").glob("*.json")):
        try:
            o=json.loads(f.read_text())
            if str(o.get("event_id") or (o.get("event_detail") or {}).get("id"))==str(eid): hits.append((f,o))
        except Exception: pass
    if len(hits)!=1: raise SystemExit(f"Expected exactly one archive record for event {eid}; found {len(hits)}. No API calls.")
    return hits[0]
def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument("--root",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a")); p.add_argument("--out",type=Path,default=Path("artifacts/italy_event_1428_xg")); a=p.parse_args()
    token=os.getenv("BZZOIRO_API_KEY_5")
    if not token: raise SystemExit("Missing BZZOIRO_API_KEY_5; no requests sent")
    f,old=find_event(a.root,1428)
    detail_old=old.get("event_detail") or {}
    a.out.mkdir(parents=True,exist_ok=True)
    report={"event_id":1428,"season":"2025_26","archive_file":f.name,"api_calls":0,"training":False,"neon_writes":False,"deployment":False,"forbidden_fields_removed":list(FORBIDDEN)}
    try:
        detail,ds=req(token,"/events/1428/"); report["api_calls"]+=1
        time.sleep(.3)
        stats,ss=req(token,"/events/1428/stats/"); report["api_calls"]+=1
        report["detail_http_status"]=ds; report["stats_http_status"]=ss
        report["identity"]={"archive_event_id":detail_old.get("id",old.get("event_id")),"live_event_id":detail.get("id"),"identity_match":str(detail.get("id"))=="1428"}
        report["archive_team_stats"]=clean(old.get("team_match_stats",{}))
        report["live_team_stats"]=clean(stats)
        def find_xg(obj,path=""):
            found={}
            if isinstance(obj,dict):
                for k,v in obj.items():
                    q=f"{path}.{k}" if path else k
                    if "xg" in k.lower() or "expected_goals" in k.lower(): found[q]=v
                    if isinstance(v,(dict,list)): found.update(find_xg(v,q))
            elif isinstance(obj,list):
                for i,v in enumerate(obj): found.update(find_xg(v,f"{path}[{i}]"))
            return found
        report["archive_xg_fields"]=find_xg(report["archive_team_stats"])
        report["live_xg_fields"]=find_xg(report["live_team_stats"])
        report["interpretation"]="Live endpoint response is post-match unless independent source-available-at evidence proves otherwise; this probe cannot certify H-3."
        report["status"]="IDENTITY_MATCH_XG_RETURNED" if report["identity"]["identity_match"] and report["live_xg_fields"] else "IDENTITY_OR_XG_REQUIRES_REVIEW"
    except Exception as e:
        report["error"]=str(e); report["status"]="STOPPED_OR_FAILED"
        if "BZZOIRO_429" in str(e): report["stopped_on_429"]=True
    raw=json.dumps(report,ensure_ascii=False,indent=2).encode()
    (a.out/"event_1428_xg_probe.json").write_bytes(raw)
    (a.out/"event_1428_xg_probe.sha256").write_text(hashlib.sha256(raw).hexdigest()+"  event_1428_xg_probe.json\n")
    print(json.dumps({k:report.get(k) for k in ("status","event_id","api_calls","identity","archive_xg_fields","live_xg_fields","error","training","neon_writes")},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
