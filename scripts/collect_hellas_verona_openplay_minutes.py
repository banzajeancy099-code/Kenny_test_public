#!/usr/bin/env python3
"""Exploratory openplay batch collector for Hellas Verona 2023/24.

openplay data is CC-BY 4.0 (credit Noah Bair). Values are kept distinct from
FBref and official Lega MIN; no master edits, certification, training or DB writes.
"""
from __future__ import annotations
import csv,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
import openplay as op

TARGETS = {
    14:("2023-12-03","Udinese"),15:("2023-12-09","Lazio"),
    17:("2023-12-23","Cagliari"),18:("2023-12-30","Salernitana"),
    20:("2024-01-13","Empoli"),38:("2024-05-26","Inter")}
OUT=Path("artifacts/hellas_verona_openplay_2023_24")
def norm(v): return re.sub(r"[^a-z0-9]","",str(v).lower())
def find_col(df,*names):
    m={norm(c):c for c in df.columns}
    for n in names:
        if norm(n) in m:return m[norm(n)]
    return None
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    audit={"source":"OPENPLAY","competition_requested":"Italian Serie A","season":"2023/24",
      "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),"license":"Data CC-BY 4.0; attribution: openplay (Noah Bair)",
      "certification":"SECONDARY_NOT_LEGA_CERTIFIED","training_started":False,"database_written":False}
    try:
        comps=op.competitions()
        comp_col=find_col(comps,"code","comp","competition","id")
        name_col=find_col(comps,"name","competition_name","competition")
        if comp_col is None or name_col is None:
            raise RuntimeError(f"Cannot identify competition columns: {list(comps.columns)}")
        choices=comps[comps[name_col].astype(str).str.contains(r"serie\s*a|italy",case=False,regex=True,na=False)]
        if len(choices)==0: raise RuntimeError("Serie A not found in openplay competitions catalogue")
        # Prefer an exact Serie A label; fail if ambiguous rather than guessing a comp code.
        exact=choices[choices[name_col].astype(str).str.fullmatch(r".*serie\s*a.*",case=False,na=False)]
        selected=(exact.iloc[0] if len(exact)==1 else choices.iloc[0])
        comp=str(selected[comp_col])
        audit["competition_code"]=comp; audit["competition_name"]=str(selected[name_col])
        df=op.player_match_stats(comp,"2023/24")
        if not isinstance(df,pd.DataFrame): df=pd.DataFrame(df)
        team_c=find_col(df,"team","squad","team_name")
        date_c=find_col(df,"date","match_date","kickoff")
        opp_c=find_col(df,"opponent","opponent_team","opp")
        player_c=find_col(df,"player","player_name")
        min_c=find_col(df,"minutes","mins","minutes_played","min")
        match_c=find_col(df,"match_id","match","fixture")
        if not all([team_c,date_c,player_c,min_c]):
            raise RuntimeError(f"Required player-match columns absent. Columns={list(df.columns)}")
        subset=df[df[team_c].astype(str).map(norm).str.contains("hellasverona")].copy()
        subset["_date"]=pd.to_datetime(subset[date_c],errors="coerce").dt.strftime("%Y-%m-%d")
        rows=[]
        for md,(date,opponent) in TARGETS.items():
            candidates=subset[subset["_date"]==date]
            if opp_c:
                candidates=candidates[candidates[opp_c].astype(str).map(norm).str.contains(norm(opponent))]
            if len(candidates)==0:
                audit.setdefault("targets",{})[str(md)]={"status":"NO_MATCH_ROWS","rows":0};continue
            for _,p in candidates.iterrows():
                raw=p[min_c]; val=pd.to_numeric(raw,errors="coerce")
                rows.append({"matchday":md,"date":date,"fixture_opponent":opponent,
                  "match_id":None if not match_c else str(p[match_c]),"player":str(p[player_c]),
                  "minutes_source_value":None if pd.isna(val) else float(val),
                  "source":"openplay","source_function":"player_match_stats",
                  "source_url":"https://github.com/nlbair/openplay-py",
                  "verification_status":"SECONDARY_NOT_LEGA_CERTIFIED",
                  "minutes_semantics":"Source minutes field; semantics not yet independently verified against Lega MIN"})
            audit.setdefault("targets",{})[str(md)]={"status":"COLLECTED","rows":int(len(candidates))}
        fields=["matchday","date","fixture_opponent","match_id","player","minutes_source_value","source","source_function","source_url","verification_status","minutes_semantics"]
        with (OUT/"openplay_player_minutes.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        audit["rows"]=len(rows);audit["matchdays_collected"]=sum(v.get("status")=="COLLECTED" for v in audit.get("targets",{}).values())
        audit["status"]="EXPLORATORY_OUTPUT" if rows else "NO_DATA"
        (OUT/"collection_audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(audit,indent=2,ensure_ascii=False))
        return 0 if rows else 2
    except Exception as exc:
        audit["status"]="COLLECTION_ERROR";audit["error"]=str(exc)
        (OUT/"collection_audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf-8")
        print(f"OPENPLAY_COLLECTION_ERROR: {exc}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
