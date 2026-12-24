#!/usr/bin/env python3
"""Audit Bzzoiro availability and retrieve confirmed lineups only.

The availability endpoint is called once per archived match. The lineups endpoint
is called only when availability explicitly says lineup_status=confirmed and
available.lineups=true. Predicted lineups are never persisted as usable data.
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path
from typing import Any

BASE="https://sports.bzzoiro.com/api/v2"

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def strip_forbidden(x: Any):
    if isinstance(x,dict):
        out={}
        for k,v in x.items():
            token=re.sub(r"[^a-z0-9]","",str(k).lower())
            if "odds" in token or "cote" in token or token in {"h2h","headtohead"}: continue
            out[k]=strip_forbidden(v)
        return out
    if isinstance(x,list): return [strip_forbidden(v) for v in x]
    return x

class Client:
    def __init__(self,token): self.token=token; self.calls=0
    def get(self,path):
        req=urllib.request.Request(BASE+path,headers={
            "Authorization":f"Token {self.token}","Accept":"application/json",
            "User-Agent":"Kenny-SerieA-Lineup-Audit/1.0"})
        try:
            with urllib.request.urlopen(req,timeout=45) as resp:
                payload=json.loads(resp.read().decode("utf-8"))
            self.calls+=1
            return payload
        except urllib.error.HTTPError as e:
            body=e.read().decode("utf-8","replace")[:500]
            raise RuntimeError(f"HTTP_{e.code}:{body}") from e
        except (urllib.error.URLError,TimeoutError,json.JSONDecodeError) as e:
            raise RuntimeError(f"REQUEST_FAILED:{type(e).__name__}") from e

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a"))
    ap.add_argument("--output-dir",type=Path,default=Path("data/raw/bzzoiro_historical/italy_serie_a/lineup_audit"))
    a=ap.parse_args()
    token=os.getenv("BZZOIRO_API_KEY_5","").strip() or os.getenv("BZZOIRO_API_KEY","").strip()
    if not token: raise SystemExit("Missing BZZOIRO_API_KEY_5 or BZZOIRO_API_KEY")
    events=[]
    for sk in ("2023_24","2024_25","2025_26"):
        files=sorted((a.root/sk/"events").glob("*.json"))
        if len(files)!=380: raise SystemExit(f"{sk}: expected 380 archived matches, got {len(files)}")
        for path in files:
            d=load(path); detail=d["event_detail"]
            events.append({"season":sk,"event_id":int(detail["id"]),
                           "home_team_id":int(detail["home_team_id"]),
                           "away_team_id":int(detail["away_team_id"])})
    if len(events)!=1140 or len({e["event_id"] for e in events})!=1140:
        raise SystemExit("Expected 1,140 unique Serie A event IDs")
    a.output_dir.mkdir(parents=True,exist_ok=True)
    client=Client(token); availability=[]; confirmed=0; predicted=0; unavailable=0; conflicts=0
    report_path=a.output_dir/"lineup_availability_report.json"
    for i,event in enumerate(events,1):
        eid=event["event_id"]
        try:
            data=client.get(f"/events/{eid}/availability/")
            status=str(data.get("lineup_status","unknown")).lower()
            available=data.get("available") or {}
            has_lineups=bool(available.get("lineups"))
            row={**event,"lineup_status":status,"lineups_available":has_lineups}
            if status=="confirmed" and has_lineups:
                lineup=client.get(f"/events/{eid}/lineups/")
                returned_status=str(lineup.get("lineup_status","confirmed")).lower()
                payload=lineup.get("lineups")
                if returned_status=="confirmed" and payload:
                    (a.output_dir/f"{eid}_confirmed_lineups.json").write_text(
                        json.dumps(strip_forbidden({"event_id":eid,"season":event["season"],
                          "lineup_status":"confirmed","lineups":payload}),ensure_ascii=False,indent=2)+"\\n",
                        encoding="utf-8")
                    confirmed+=1; row["confirmed_lineup_saved"]=True
                else:
                    conflicts+=1; row["confirmed_lineup_saved"]=False
                    row["lineups_endpoint_status"]=returned_status
            elif status=="predicted":
                predicted+=1; row["confirmed_lineup_saved"]=False
            else:
                unavailable+=1; row["confirmed_lineup_saved"]=False
            availability.append(row)
        except Exception as exc:
            availability.append({**event,"lineup_status":"ERROR","error":str(exc),
                                 "confirmed_lineup_saved":False})
            report={"status":"STOPPED_WITH_ERROR","events_checked":len(availability),
                    "api_calls_completed":client.calls,"error_event_id":eid,
                    "confirmed_lineups_saved":confirmed,"predicted_not_used":predicted,
                    "unavailable":unavailable,"status_conflicts":conflicts,
                    "odds_requested":False,"h2h_requested":False}
            report_path.write_text(json.dumps(report,indent=2)+"\\n",encoding="utf-8")
            raise
        if i%50==0:
            print(f"[PROGRESS] {i}/1140 availability checked; {confirmed} confirmed lineups saved; API calls={client.calls}")
        time.sleep(0.25)
    with (a.output_dir/"lineup_availability_by_match.jsonl").open("w",encoding="utf-8") as f:
        for row in availability: f.write(json.dumps(row,ensure_ascii=False)+"\\n")
    report={"status":"COMPLETED","matches_expected":1140,"matches_checked":len(availability),
            "confirmed_lineups_saved":confirmed,"predicted_lineups_seen_but_not_used":predicted,
            "unavailable_or_not_confirmed":unavailable,"availability_lineup_conflicts":conflicts,
            "api_calls_completed":client.calls,"availability_calls":1140,
            "lineups_calls":client.calls-1140,"odds_requested":False,"h2h_requested":False,
            "predicted_lineups_persisted":False}
    report_path.write_text(json.dumps(report,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
