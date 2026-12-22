#!/usr/bin/env python3
"""Prepare a single team-season KTE input file. No training or certification."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from kte.identity import KTEScope, KTEProgressiveRegistry
from kte.ingestion import build_team_match_rows

def main():
    p=argparse.ArgumentParser()
    for arg in ("input","output","championship-id","championship-name","competition-id","competition-type","season-id","season-label","team-id","team-name","source"):
        p.add_argument("--"+arg, required=True)
    a=p.parse_args()
    scope=KTEScope(a.championship_id,a.championship_name,a.competition_id,a.competition_type,a.season_id,a.season_label,a.team_id,a.team_name,a.source)
    with Path(a.input).open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    registry=KTEProgressiveRegistry()
    registry.register_team(scope)
    prepared=build_team_match_rows(rows,scope,registry)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    with Path(a.output).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(prepared[0].keys())); writer.writeheader(); writer.writerows(prepared)
    report={"status":"EXPLORATORY_PREPARATION_ONLY","team_profile_key":scope.team_profile_key,
            "championship_model_key":scope.championship_model_key,"rows_prepared":len(prepared),
            "training_started":False,"validation_or_certification_performed":False,
            "neon_written":False,"deployment":False}
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__": main()
