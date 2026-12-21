#!/usr/bin/env python3
"""Exploratory FBref match-minute collector for six Hellas Verona 2023/24 fixtures.

Uses soccerdata's FBref adapter. Output is secondary evidence only; it never edits
the certified Lega master and never certifies/trains/writes to a database.
"""
from __future__ import annotations
import csv, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import soccerdata as sd

TARGETS = {
    14: ("2023-12-03", "Udinese"),
    15: ("2023-12-09", "Lazio"),
    17: ("2023-12-23", "Cagliari"),
    18: ("2023-12-30", "Salernitana"),
    20: ("2024-01-13", "Empoli"),
    38: ("2024-05-26", "Inter"),
}
OUT = Path("artifacts/hellas_verona_fbref_2023_24")
TEAM = "Hellas Verona"

def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())

def col(df, *names):
    lookup = {norm(c): c for c in df.columns}
    for name in names:
        if norm(name) in lookup:
            return lookup[norm(name)]
    return None

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    audit = {"source":"FBREF_VIA_SOCCERDATA","season":"2023/24","team":TEAM,
             "targets":{}, "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
             "certification":"SECONDARY_NOT_LEGA_CERTIFIED",
             "training_started":False,"database_written":False}
    try:
        reader = sd.FBref(leagues="ITA-Serie A", seasons="2023-2024")
        schedule = reader.read_schedule(force_cache=False).reset_index()
        date_c = col(schedule,"date","game_date")
        game_c = col(schedule,"game","match","fixture")
        id_c = col(schedule,"game_id","match_id")
        home_c = col(schedule,"home_team","home")
        away_c = col(schedule,"away_team","away")
        if not all([date_c, game_c, id_c]):
            raise RuntimeError(f"FBref schedule schema unexpected: {list(schedule.columns)}")
        rows=[]
        for md,(date,opponent) in TARGETS.items():
            date_matches=schedule[schedule[date_c].astype(str).str[:10] == date]
            candidates=date_matches[date_matches[game_c].astype(str).str.contains("Hellas Verona",case=False,na=False)
                                    & date_matches[game_c].astype(str).str.contains(opponent,case=False,na=False)]
            if len(candidates)!=1:
                audit["targets"][str(md)]={"status":"NOT_UNIQUE_FIXTURE","matches_found":int(len(candidates))}
                continue
            match=candidates.iloc[0]
            match_id=str(match[id_c])
            stats=reader.read_player_match_stats(stat_type="summary",match_id=match_id,force_cache=False)
            if stats is None or stats.empty:
                audit["targets"][str(md)]={"status":"NO_PLAYER_STATS","match_id":match_id}
                continue
            stats=stats.reset_index()
            team_c=col(stats,"team","squad")
            player_c=col(stats,"player","name")
            min_c=col(stats,"Min","minutes","minutes_played")
            if not all([team_c,player_c,min_c]):
                audit["targets"][str(md)]={"status":"MINUTES_COLUMN_MISSING","columns":[str(c) for c in stats.columns]}
                continue
            verona=stats[stats[team_c].astype(str).map(norm).str.contains("hellasverona")]
            for _,p in verona.iterrows():
                raw=p[min_c]
                minutes=pd.to_numeric(raw,errors="coerce")
                rows.append({"matchday":md,"date":date,"fixture":str(match[game_c]),
                    "match_id":match_id,"player":str(p[player_c]),
                    "minutes":None if pd.isna(minutes) else float(minutes),
                    "raw_minutes":None if pd.isna(raw) else str(raw),
                    "source":"FBREF","source_method":"soccerdata.FBref.read_player_match_stats",
                    "source_url":f"https://fbref.com/en/matches/{match_id}",
                    "verification_status":"SECONDARY_NOT_LEGA_CERTIFIED"})
            audit["targets"][str(md)]={"status":"COLLECTED","match_id":match_id,
                "verona_rows":int(len(verona)),"minutes_column":str(min_c)}
        with (OUT/"fbref_player_minutes.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else
                ["matchday","date","fixture","match_id","player","minutes","raw_minutes","source","source_method","source_url","verification_status"])
            writer.writeheader(); writer.writerows(rows)
        audit["rows"]=len(rows)
        audit["matchdays_collected"]=sum(v.get("status")=="COLLECTED" for v in audit["targets"].values())
        audit["status"]="EXPLORATORY_OUTPUT" if rows else "NO_DATA"
        (OUT/"collection_audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(audit,indent=2,ensure_ascii=False))
        return 0 if rows else 2
    except Exception as exc:
        audit["status"]="COLLECTION_ERROR"; audit["error"]=str(exc)
        (OUT/"collection_audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf-8")
        print(f"FBREF_COLLECTION_ERROR: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
