from __future__ import annotations
import json, os, sys, time
from pathlib import Path
import requests

BASE="https://v3.football.api-sports.io"
KEY=os.environ["NOM_DU_SECRET"]
RAW=Path("data/raw"); OUT=Path("data/player_evaluation/audits/apifootball_genoa_2023_24")
S=requests.Session(); S.headers.update({"x-apisports-key":KEY})
def api(path,params=None):
    r=S.get(BASE+"/"+path,params=params,timeout=35)
    r.raise_for_status()
    d=r.json()
    if d.get("errors"): raise RuntimeError(f"{path} API errors: {d['errors']}")
    return d
def main():
    RAW.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
    status=api("status")
    req=status.get("response",{}).get("requests",{})
    limit=req.get("limit_day"); used=req.get("current")
    if not isinstance(limit,int) or not isinstance(used,int):
        raise RuntimeError("Quota API-Football non lisible; arrêt avant toute collecte.")
    remaining=limit-used
    required=77
    (OUT/"quota_preflight.json").write_text(json.dumps({"limit_day":limit,"used":used,"remaining":remaining,"required_max":required},indent=2))
    print(json.dumps({"quota_limit":limit,"quota_used":used,"quota_remaining":remaining,"required":required}))
    if remaining < required:
        raise RuntimeError(f"Quota insuffisant: {remaining} requêtes restantes, {required} nécessaires. Aucune fixture appelée.")
    fixtures=json.loads((RAW/"fixtures_genoa.json").read_text())
    lineups=[]; events=[]; failures=[]
    for i,f in enumerate(fixtures,1):
        fid=f["fixture_id"]
        for endpoint,target in (("fixtures/lineups",lineups),("fixtures/events",events)):
            try:
                d=api(endpoint,{"fixture":fid})
                target.append({"fixture_id":fid,"fixture_date":f["date"],"payload":d})
            except Exception as e:
                failures.append({"fixture_id":fid,"endpoint":endpoint,"error":str(e)})
            time.sleep(6.6)
        print(f"[{i}/{len(fixtures)}] fixture={fid} lineups/events collectés")
    (RAW/"fixtures_lineups_independent_endpoint.json").write_text(json.dumps(lineups,ensure_ascii=False))
    (RAW/"fixtures_events_raw.json").write_text(json.dumps(events,ensure_ascii=False))
    report={"provider":"API-Football","fixture_count":len(fixtures),"lineup_payloads":len(lineups),"event_payloads":len(events),"failures":failures,"status":"ENDPOINT_CAPTURE_COMPLETE_REQUIRES_CROSSCHECK" if not failures else "PARTIAL_CAPTURE_REQUIRES_REVIEW","note":"Separate API-Football endpoints; not an independent provider. No training, database writes, odds or H2H."}
    (OUT/"endpoint_capture_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if failures: sys.exit(2)
if __name__=="__main__": main()

# Workflow trigger after secret interpolation correction.
