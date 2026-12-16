#!/usr/bin/env python3
"""Read-only audit of OpenFootball Italian Serie A JSON seasons."""
from __future__ import annotations
import hashlib, json, urllib.request
from collections import Counter
from datetime import datetime, timezone

SEASONS = {
    "2023-24": ("https://raw.githubusercontent.com/openfootball/football.json/master/2023-24/it.1.json", 380),
    "2024-25": ("https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/it.1.json", 380),
    "2025-26": ("https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/it.1.json", 380),
}
FIELDS = ("round", "date", "time", "team1", "team2", "score", "score.ft", "score.ht")
def get(d, path):
    cur=d
    for p in path.split("."):
        if not isinstance(cur, dict) or p not in cur: return None
        cur=cur[p]
    return cur
def main():
    report={"source":"openfootball/football.json","competition":"Italian Serie A","generated_at":datetime.now(timezone.utc).isoformat(),"seasons":{},"training_writes":False,"database_writes":False,"temporal_certification":"NOT_CERTIFIED"}
    for season,(url,expected) in SEASONS.items():
        req=urllib.request.Request(url,headers={"User-Agent":"Kenny-read-only-audit/1.0"})
        with urllib.request.urlopen(req,timeout=30) as resp: raw=resp.read()
        payload=json.loads(raw)
        matches=payload.get("matches",[])
        rows=[]
        for m in matches:
            score=m.get("score")
            if isinstance(score,list): ft=score; ht=None
            elif isinstance(score,dict): ft=score.get("ft"); ht=score.get("ht")
            else: ft=ht=None
            rows.append({"round":m.get("round"),"date":m.get("date"),"time":m.get("time"),"home":m.get("team1"),"away":m.get("team2"),"ft":ft,"ht":ht})
        keys=[(r["date"],r["time"],r["home"],r["away"]) for r in rows]
        counts=Counter(keys)
        date_values=[r["date"] for r in rows if r["date"]]
        stats={
            "dataset_name":payload.get("name"),
            "matches":len(rows),"expected_reference_matches":expected,"count_difference":len(rows)-expected,
            "date_min":min(date_values) if date_values else None,"date_max":max(date_values) if date_values else None,
            "unique_teams":len({x for r in rows for x in (r["home"],r["away"]) if x}),
            "missing_round":sum(r["round"] is None for r in rows),
            "missing_date":sum(r["date"] is None for r in rows),
            "missing_time":sum(r["time"] is None for r in rows),
            "missing_home":sum(r["home"] is None for r in rows),
            "missing_away":sum(r["away"] is None for r in rows),
            "missing_ft":sum(r["ft"] is None for r in rows),
            "missing_ht":sum(r["ht"] is None for r in rows),
            "duplicate_composite_keys":sum(v-1 for v in counts.values() if v>1),
            "match_ids_present":False,"statistics_columns_present":False,
            "publication_timestamps_present":False,
            "sample_first_match":rows[0] if rows else None,
            "sample_last_match":rows[-1] if rows else None,
        }
        stats["source_sha256"]=hashlib.sha256(raw).hexdigest()
        stats["status"]="COUNT_MATCHES_REFERENCE" if len(rows)==expected else "COUNT_DIFFERS_FROM_REFERENCE"
        report["seasons"][season]=stats
    report["decision"]="RESULTS_FIXTURE_BASE_ONLY_NOT_TRAINING_CERTIFIED"
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
