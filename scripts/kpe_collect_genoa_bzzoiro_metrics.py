from __future__ import annotations
import json, os, sys, time
from pathlib import Path
from collections import Counter
from kenny_player_evaluation.bzzoiro_client import BzzoiroClient

OUT = Path("artifacts/kpe_genoa_bzzoiro_metrics")
OUT.mkdir(parents=True, exist_ok=True)

def norm(x):
    import unicodedata, re
    s=unicodedata.normalize("NFKD", str(x or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+"," ",s.casefold()).strip()

def rows_from(payload):
    if isinstance(payload,list): return payload
    if isinstance(payload,dict):
        for k in ("results","players","player_stats","stats"):
            if isinstance(payload.get(k),list): return payload[k]
    return []

def team_name(ev, side):
    value = ev.get(side + "_team")
    if isinstance(value, dict):
        value = value.get("name")
    return ev.get(side + "_team_name") or value or ""

def main():
    client=BzzoiroClient()
    candidates=client.find_team_candidates("Genoa")
    if not candidates: raise RuntimeError("Genoa introuvable dans Bzzoiro")
    eligible=[]
    for t in candidates:
        tid=t.get("id")
        if isinstance(tid,int):
            ms=client.list_team_matches(tid,4,"2023-08-01","2024-06-30")
            if ms: eligible.append((t,ms))
    if len(eligible)!=1:
        raise RuntimeError("Résolution Genoa/Serie A ambiguë: "+str(len(eligible))+" équipes avec matchs")
    team,events=eligible[0]
    if len(events)!=38:
        raise RuntimeError(f"Nombre de matchs inattendu: {len(events)} au lieu de 38")
    player_packs=[]; match_packs=[]; errors=[]
    for i,ev in enumerate(events,1):
        eid=ev["id"]
        try:
            p=client.get(f"/events/{eid}/player-stats/")
            s=client.get(f"/events/{eid}/stats/")
            player_packs.append({"event_id":eid,"event_date":ev.get("event_date",ev.get("date")),
                                 "home_team_id":ev.get("home_team_id"),"away_team_id":ev.get("away_team_id"),
                                 "home_team":team_name(ev,"home"),"away_team":team_name(ev,"away"),
                                 "payload":p})
            match_packs.append({"event_id":eid,"payload":s})
            print(f"[{i}/38] event={eid} player-stats=OK stats-shotmap=OK",flush=True)
        except Exception as e:
            errors.append({"event_id":eid,"error":str(e)[:500]})
            print(f"[{i}/38] event={eid} ERROR {str(e)[:250]}",flush=True)
        time.sleep(float(os.environ.get("BZZOIRO_PAUSE_SECONDS","0.25")))
    (OUT/"bzzoiro_player_stats_raw.json").write_text(json.dumps(player_packs,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"bzzoiro_match_stats_shotmap_raw.json").write_text(json.dumps(match_packs,ensure_ascii=False,indent=2),encoding="utf-8")
    metric_aliases={
      "interceptions":("interceptions",),
      "tackles":("tackles","total_tackles"),
      "duels_won":("duels_won","total_duels_won","ground_duels_won","aerial_duels_won"),
      "shots":("shots","total_shots"),
      "shots_on_target":("shots_on_target","on_target"),
      "key_passes":("key_passes","shot_assists"),
      "dribbles_attempted":("dribbles_attempted","dribbles"),
      "dribbles_successful":("dribbles_successful","successful_dribbles"),
      "xg":("xg","expected_goals"),
      "xa":("xa","xg_assisted","expected_assists")
    }
    coverage={k:0 for k in metric_aliases}
    row_count=0; genoarows=0; observed_fields=Counter(); player_rows_total=0
    for pack in player_packs:
        for row in rows_from(pack["payload"]):
            if not isinstance(row,dict): continue
            player_rows_total+=1
            tid=row.get("team_id")
            if str(tid)!=str(team["id"]): continue
            mins=row.get("minutes_played")
            try:
                if mins is not None and float(mins)<=0: continue
            except (TypeError,ValueError): pass
            genoarows+=1
            flat={}
            for k,v in row.items():
                if isinstance(v,(str,int,float,bool)) or v is None: flat[k]=v
            for cat in ("statistics","stats","advanced","Advanced"):
                val=row.get(cat)
                if isinstance(val,dict):
                    for k,v in val.items():
                        if isinstance(v,(str,int,float,bool)) or v is None: flat[k]=v
            for k in flat: observed_fields[k]+=1
            for metric,aliases in metric_aliases.items():
                if any(a in flat and flat[a] is not None for a in aliases): coverage[metric]+=1
    shot_rows=0; xg_values=0; xg_measured=0; xg_estimated=0; xgot_values=0; player_ids=set()
    for pack in match_packs:
        payload=pack["payload"] if isinstance(pack["payload"],dict) else {}
        shotmap=payload.get("shotmap")
        if isinstance(shotmap,list):
            for shot in shotmap:
                if not isinstance(shot,dict) or shot.get("sit")=="shootout": continue
                shot_rows+=1
                if shot.get("player_id") is not None: player_ids.add(str(shot["player_id"]))
                if shot.get("xg") is not None:
                    xg_values+=1
                    if shot.get("xg_estimated") is False: xg_measured+=1
                    elif shot.get("xg_estimated") is True: xg_estimated+=1
                if shot.get("xgot") is not None: xgot_values+=1
    summary={
      "provider":"Bzzoiro","team":team,"season":"2023/24","league_id":4,
      "events_expected":38,"events_found":len(events),"player_stats_captured":len(player_packs),
      "match_stats_captured":len(match_packs),"player_stats_rows_all_teams":player_rows_total,
      "genoa_player_rows_with_positive_or_unknown_minutes":genoarows,
      "metric_rows_with_non_null_values":coverage,
      "observed_player_stat_field_frequency":dict(observed_fields),
      "shotmap_rows_excluding_shootouts":shot_rows,"shotmap_player_ids":len(player_ids),
      "shot_xg_values":xg_values,"shot_xg_measured":xg_measured,"shot_xg_estimated":xg_estimated,
      "shot_xgot_values":xgot_values,"errors":errors,
      "odds_requested":False,"h2h_requested":False,"database_writes":False,"model_training":False,
      "status":"RAW_CAPTURE_COMPLETE_REQUIRES_PLAYER_IDENTITY_AND_METRIC_AUDIT" if len(player_packs)==38 and len(match_packs)==38 and not errors else "PARTIAL_OR_FAILED"
    }
    (OUT/"collection_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if errors or len(player_packs)!=38 or len(match_packs)!=38: sys.exit(2)

if __name__=="__main__": main()
