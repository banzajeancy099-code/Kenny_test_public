#!/usr/bin/env python3
"""Compare archived Serie A team-stat payloads with a small live Bzzoiro sample.
Only probes selected events whose archived payload lacks a team-stat key.
Default is 2 events per season (max 12 HTTP calls: detail + stats).
Stops immediately on HTTP 429. No training or Neon writes.
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE="https://sports.bzzoiro.com/api/v2"
FORBIDDEN=("odds","cote","bookmaker","h2h","head_to_head")
def clean(o):
    if isinstance(o,dict):
        return {k:clean(v) for k,v in o.items() if not any(x in re.sub(r"[^a-z0-9_]","",k.lower()) for x in FORBIDDEN)}
    if isinstance(o,list): return [clean(x) for x in o]
    return o
def leaves(o,p=""):
    out={}
    if isinstance(o,dict):
        for k,v in o.items():
            q=f"{p}.{k}" if p else k
            if isinstance(v,dict): out.update(leaves(v,q))
            elif v is None or isinstance(v,(int,float)): out[q]=v
    return out
def req(token,path):
    u=BASE+path
    q=urllib.request.Request(u,headers={"Authorization":f"Token {token}","Accept":"application/json","User-Agent":"Kenny-KTE-coverage-probe/1.0"})
    try:
        with urllib.request.urlopen(q,timeout=40) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        if e.code==429: raise RuntimeError("BZZOIRO_429: quota/rate limit; stopped immediately")
        raise RuntimeError(f"HTTP_{e.code} {path}: {e.read().decode('utf-8','replace')[:300]}")
def side(payload,s):
    x=payload.get("stats",payload) if isinstance(payload,dict) else {}
    return x.get(s,{}) if isinstance(x,dict) and isinstance(x.get(s),dict) else {}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    p.add_argument("--out",type=Path,default=Path("artifacts/italy_bzzoiro_source_probe"))
    p.add_argument("--per-season",type=int,default=2)
    a=p.parse_args(); token=os.getenv("BZZOIRO_API_KEY_5")
    if not token: raise SystemExit("Missing BZZOIRO_API_KEY_5")
    a.out.mkdir(parents=True,exist_ok=True); report={"probe_limit_per_season":a.per_season,"api_calls":0,"seasons":{},"errors":[],"training":False,"neon_writes":False}
    for season in ("2023_24","2024_25","2025_26"):
        candidates=[]
        for f in sorted((a.root/season/"events").glob("*.json")):
            try:
                e=json.loads(f.read_text()); st=e.get("team_match_stats",{}); h=side(st,"home"); aw=side(st,"away")
                # Probe event if either side has no stats or fewer numeric/null leaves than peer.
                if not h or not aw or len(leaves(h))==0 or len(leaves(aw))==0:
                    candidates.append((f,int(e.get("event_id") or (e.get("event_detail") or {}).get("id") or f.stem)))
            except Exception as ex: report["errors"].append({"file":str(f),"error":str(ex)})
        # If no totally empty payload exists, sample sparsest metric-bearing payloads.
        if len(candidates)<a.per_season:
            ranked=[]
            for f in sorted((a.root/season/"events").glob("*.json")):
                try:
                    e=json.loads(f.read_text()); st=e.get("team_match_stats",{})
                    h=side(st,"home"); aw=side(st,"away")
                    ranked.append((len(leaves(h))+len(leaves(aw)),f,int(e.get("event_id") or (e.get("event_detail") or {}).get("id") or f.stem)))
                except: pass
            have={x[1] for x in candidates}
            for _,f,eid in sorted(ranked):
                if f not in have: candidates.append((f,eid))
                if len(candidates)>=a.per_season: break
        results=[]
        for f,eid in candidates[:a.per_season]:
            archived=json.loads(f.read_text()); old=archived.get("team_match_stats",{})
            try:
                detail=req(token,f"/events/{eid}/"); report["api_calls"]+=1
                time.sleep(.3)
                stats=req(token,f"/events/{eid}/stats/"); report["api_calls"]+=1
                old_h,old_a=side(old,"home"),side(old,"away")
                new_h,new_a=side(stats,"home"),side(stats,"away")
                def diff(x,y):
                    ox,ny=leaves(x),leaves(y)
                    return {"archived_keys":len(ox),"live_keys":len(ny),
                      "new_keys_available_now":sorted(set(ny)-set(ox)),
                      "archived_keys_absent_now":sorted(set(ox)-set(ny)),
                      "null_to_value":[k for k in set(ox)&set(ny) if ox[k] is None and ny[k] is not None]}
                results.append({"event_id":eid,"archive_file":f.name,
                  "home":diff(old_h,new_h),"away":diff(old_a,new_a),
                  "event_detail_identity_match":str((archived.get("event_detail") or {}).get("id",eid))==str(detail.get("id",eid)),
                  "live_payload":clean(stats)})
                time.sleep(.3)
            except Exception as ex:
                report["errors"].append({"season":season,"event_id":eid,"error":str(ex)})
                if "BZZOIRO_429" in str(ex): raise
        report["seasons"][season]=results
    (a.out/"source_probe_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
