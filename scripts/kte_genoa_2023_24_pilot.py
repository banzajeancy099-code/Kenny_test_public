#!/usr/bin/env python3
"""Genoa 2023/24 KTE pilot: chronological reconstruction and descriptive audit only."""
import argparse, csv, json, hashlib, zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
PHASES = [(0, .10, "0–<10%"), (.10, .25, "10–<25%"), (.25, .50, "25–<50%"),
          (.50, .65, "50–<65%"), (.65, .90, "65–<90%"), (.90, 1.01, "90–100%")]
KPE_FIELDS = {"goals":"goals", "assists":"goal_assist", "passes_completed":"accurate_pass",
              "tackles_won":"won_tackle", "clearances":"total_clearance"}
KPE_CANDIDATES = [
 "kpe_genoa_season_goals_per90", "kpe_genoa_season_assists_per90",
 "kpe_genoa_season_passes_completed_per90", "kpe_genoa_season_tackles_won_per90",
 "kpe_genoa_season_clearances_per90", "kpe_genoa_recent5_goals_per90",
 "kpe_genoa_recent5_tackles_won_per90"]
REQUIRED = ["date","opponent","venue","home_team","away_team","home_goals","away_goals",
 "genoa_goals_for","genoa_goals_against","goal_difference","points","result"]

def phase_for(index, total):
    progress=(index-1)/total
    for lo,hi,label in PHASES:
        if lo <= progress < hi: return label
    return PHASES[-1][2]

def norm_team(s):
    return {"SSC Napoli":"Napoli","AS Roma":"Roma","AC Milan":"Milan","Hellas Verona":"Verona"}.get(s,s)

def read_matches(path):
    with path.open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    if not rows: raise ValueError("Match log is empty")
    missing=[c for c in REQUIRED if c not in rows[0]]
    if missing: raise ValueError(f"Missing columns: {missing}")
    for r in rows:
        r["date_obj"]=datetime.strptime(r["date"],"%Y-%m-%d").date()
        for c in ("home_goals","away_goals","genoa_goals_for","genoa_goals_against","goal_difference","points"): r[c]=int(r[c])
    rows.sort(key=lambda x:(x["date_obj"],x["opponent"]))
    if len(rows)!=38: raise ValueError(f"Expected 38 Serie A matches, found {len(rows)}")
    if len({(r["date"],r["opponent"]) for r in rows})!=38: raise ValueError("Duplicate match")
    if sum(r["venue"]=="home" for r in rows)!=19 or sum(r["venue"]=="away" for r in rows)!=19: raise ValueError("Expected 19 home and 19 away matches")
    for r in rows:
        gf,ga=r["genoa_goals_for"],r["genoa_goals_against"]
        expected=(r["home_goals"],r["away_goals"]) if r["venue"]=="home" else (r["away_goals"],r["home_goals"])
        pts=3 if gf>ga else (1 if gf==ga else 0); result="W" if gf>ga else ("D" if gf==ga else "L")
        if (gf,ga)!=(expected) or (r["goal_difference"],r["points"],r["result"])!=(gf-ga,pts,result):
            raise ValueError(f"Score/points/result inconsistency: {r['date']} vs {r['opponent']}")
    return rows

def load_kpe(path, matches):
    if not path: return None, {"status":"NOT_AVAILABLE","integrated_variables":0}
    with zipfile.ZipFile(path) as z:
        raw=json.loads(z.read("bzzoiro_player_stats_raw.json"))
    by_date={}
    for m in raw:
        event=str(m["event_id"]); date=m["date"]
        if date in by_date: raise ValueError(f"Multiple KPE event records for {date}")
        players=[x for x in m.get("payload",{}).get("player_stats",[]) if int(x.get("team_id",-1))==59]
        if not players: raise ValueError(f"No Genoa team_id=59 player rows for {date}")
        active=[x for x in players if (x.get("minutes_played") or 0)>0]
        if not active: raise ValueError(f"No active Genoa players for {date}")
        mins=sum(int(x["minutes_played"]) for x in active)
        agg={"event_id":event,"date":date,"player_rows":len(players),"active_appearances":len(active),"minutes":mins}
        for name,source in KPE_FIELDS.items():
            if any(x.get(source) is None for x in active):
                agg[name]=None
            else: agg[name]=sum(float(x[source]) for x in active)
        by_date[date]=agg
    if len(by_date)!=38: raise ValueError(f"KPE archive has {len(by_date)} dates, expected 38")
    for r in matches:
        k=by_date.get(r["date"])
        if not k: raise ValueError(f"KPE date missing for {r['date']}")
        # Verify home/away orientation, allowing documented provider name aliases.
        km=next(x for x in raw if str(x["event_id"])==k["event_id"])
        if norm_team(km["home_team"])!=norm_team(r["home_team"]) or norm_team(km["away_team"])!=norm_team(r["away_team"]):
            raise ValueError(f"KPE fixture identity mismatch on {r['date']}")
    active_total=sum(x["active_appearances"] for x in by_date.values())
    coverage={name:sum(1 for x in by_date.values() if x[name] is not None) for name in KPE_FIELDS}
    if any(v!=38 for v in coverage.values()): raise ValueError(f"Incomplete KPE match coverage: {coverage}")
    return by_date, {"status":"INTEGRATED_DESCRIPTIVE_ONLY_TEMPORAL_CUTOFF_NOT_CERTIFIED",
      "provider":"Bzzoiro API v2","team_id":59,"matches":38,"player_match_rows":sum(x["player_rows"] for x in by_date.values()),
      "active_player_appearances":active_total,"active_minutes":sum(x["minutes"] for x in by_date.values()),
      "metric_match_coverage":coverage,"metric_active_appearance_coverage":"100% for all five metrics",
      "source_file":"bzzoiro_player_stats_raw.json","source_artifact_run_id":50518176111,
      "source_artifact_id":17322195784,"integrated_variables":7,
      "limitations":["Source publication timestamps are not included; the 3-hour pre-kickoff rule is not certified.",
        "Player-attributed goals sum to 43, while official team match log totals 45; likely own-goal/attribution differences must remain explicit."]}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default=str(SOURCE)); ap.add_argument("--out",default="artifacts/kte_genoa_2023_24")
    ap.add_argument("--kpe-archive",default=None)
    a=ap.parse_args(); src=Path(a.input); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    rows=read_matches(src); kpe,kpe_report=load_kpe(a.kpe_archive,rows)
    cumulative={"played":0,"points":0,"gf":0,"ga":0,"wins":0,"draws":0,"losses":0,"clean_sheets":0}
    hist=[]; enriched=[]; phases=defaultdict(lambda:{"matches":0,"points":0,"gf":0,"ga":0,"wins":0,"draws":0,"losses":0,"clean_sheets":0,"home_matches":0,"away_matches":0})
    kpe_totals=defaultdict(float)
    for i,r in enumerate(rows,1):
        phase=phase_for(i,len(rows)); pre={f"pre_match_{x}":v for x,v in cumulative.items()}
        p=dict(r); p.pop("date_obj"); gf,ga=r["genoa_goals_for"],r["genoa_goals_against"]
        win,draw,loss=int(gf>ga),int(gf==ga),int(gf<ga)
        p.update({"matchday_chronological":i,"season_progress_pct":round((i-1)/38*100,2),"season_phase":phase,**pre,
          "post_match_win":win,"post_match_draw":draw,"post_match_loss":loss,"post_match_clean_sheet":int(ga==0),"post_match_goal_difference":gf-ga})
        # KPE features use ONLY completed matches before this kickoff.
        if kpe is not None and hist:
            prior_minutes=sum(x["minutes"] for x in hist)
            prior5=hist[-5:]; prior5_minutes=sum(x["minutes"] for x in prior5)
            for name,field in KPE_FIELDS.items():
                total=sum(x[field] for x in hist)
                p["kpe_genoa_season_"+name+"_per90"]=round(total/prior_minutes*90,6) if prior_minutes else None
            for name in ("goals","tackles_won"):
                total=sum(x[name] for x in prior5)
                p["kpe_genoa_recent5_"+name+"_per90"]=round(total/prior5_minutes*90,6) if prior5_minutes else None
        else:
            for c in KPE_CANDIDATES: p[c]=None
        enriched.append(p)
        post={"played":1,"points":r["points"],"gf":gf,"ga":ga,"wins":win,"draws":draw,"losses":loss,"clean_sheets":int(ga==0)}
        b=phases[phase]; b["matches"]+=1
        for key,val in post.items():
            if key != "played": b[key]+=val
            cumulative[key]+=val
        b[r["venue"]+"_matches"]+=1
        if kpe is not None: hist.append(kpe[r["date"]])
    with (out/"genoa_38_match_chronology.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(enriched[0])); w.writeheader(); w.writerows(enriched)
    phase_rows=[]
    for label in [x[2] for x in PHASES]:
        b=phases[label]
        if not b["matches"]: continue
        n=b["matches"]; phase_rows.append({"phase":label,**b,"points_per_match":round(b["points"]/n,3),
          "goals_for_per_match":round(b["gf"]/n,3),"goals_against_per_match":round(b["ga"]/n,3),
          "goal_difference_per_match":round((b["gf"]-b["ga"])/n,3),"win_rate":round(b["wins"]/n,3),
          "clean_sheet_rate":round(b["clean_sheets"]/n,3),"shot_conversion":"NOT_COMPUTABLE_NO_SHOT_DENOMINATOR"})
    with (out/"genoa_collective_by_phase.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(phase_rows[0])); w.writeheader(); w.writerows(phase_rows)
    report={"status":"DESCRIPTIVE_PILOT_NOT_TRAINING","club":"Genoa","league":"Italy Serie A","season":"2023/24",
      "matches":38,"home_matches":19,"away_matches":19,"first_match":rows[0]["date"],"last_match":rows[-1]["date"],
      "points":cumulative["points"],"wins":cumulative["wins"],"draws":cumulative["draws"],"losses":cumulative["losses"],
      "goals_for":cumulative["gf"],"goals_against":cumulative["ga"],"goal_difference":cumulative["gf"]-cumulative["ga"],
      "points_per_match":round(cumulative["points"]/38,3),"goals_for_per_match":round(cumulative["gf"]/38,3),
      "goals_against_per_match":round(cumulative["ga"]/38,3),"clean_sheets":cumulative["clean_sheets"],
      "kpe_integration":kpe_report,"integrity":{"chronological":True,"score_points_consistency":True,"duplicate_matches":0,
      "odds_used":False,"h2h_used":False,"friendlies_included":False,"post_match_fields_used_as_pre_match_predictors":False,
      "model_training":False,"database_writes":False,"neon_writes":False,"deployment":False},
      "limitations":["Shot conversion cannot be computed without a verified shots denominator.",
      "Defensive indicators include goals-against and clean sheets; KPE tackles/clearances are separately available as lagged player aggregates.",
      "Pre-match feature source publication timestamps are not available, so 3-hour temporal certification remains blocked."]}
    report["source_sha256"]=hashlib.sha256(src.read_bytes()).hexdigest()
    (out/"audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md=["# Genoa 2023/24 — KTE pilot audit","","**Status: DESCRIPTIVE_PILOT_NOT_TRAINING**",
      f"- Matchs : 38 (19 domicile, 19 extérieur)",f"- Bilan : {cumulative['wins']} V, {cumulative['draws']} N, {cumulative['losses']} D",
      f"- Points : {cumulative['points']} ({report['points_per_match']}/match)",
      f"- Buts : {cumulative['gf']} pour, {cumulative['ga']} contre; différence {cumulative['gf']-cumulative['ga']}",
      f"- Clean sheets : {cumulative['clean_sheets']}",f"- Intégration KPE : {kpe_report.get('integrated_variables',0)}/7 variables",
      "- Entraînement KTE : non lancé; Neon : aucune écriture; déploiement : non","",
      "## Phases de saison","| Phase | Matchs | Points | BP | BC | Diff./match | Points/match | Clean sheets |",
      "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for x in phase_rows: md.append(f"| {x['phase']} | {x['matches']} | {x['points']} | {x['gf']} | {x['ga']} | {x['goal_difference_per_match']} | {x['points_per_match']} | {x['clean_sheets']} |")
    md += ["","## Intégration KPE","Les variables KPE sont agrégées uniquement à partir des matchs terminés avant la rencontre cible. Les valeurs du match cible ne sont jamais injectées dans ses propres variables pré-match.",
      f"Statut KPE : {kpe_report['status']}.","Les horodatages de publication/récupération ne sont pas disponibles : la coupure indépendante de trois heures n'est pas certifiée.",
      "Les buts individuels Bzzoiro totalisent 43 contre 45 buts du journal officiel; l'écart d'attribution (par exemple buts contre son camp) est conservé et non corrigé.","",
      "## Limites","- Conversion tirs/buts non calculée sans dénominateur de tirs vérifié.",
      "- Résultat descriptif seulement; aucun entraînement ni écriture de base de données."]
    (out/"audit_report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
