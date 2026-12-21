#!/usr/bin/env python3
"""Read-only Genoa 2023/24 KTE descriptive audit; never fits a model or writes to Neon."""
import csv, json, os, subprocess, shutil
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime

ROOT=Path(".")
MATCHES=ROOT/"data/research/genoa_2023_24_serie_a_match_log.csv"
OUT=ROOT/"artifacts/kte_genoa_2023_24"
RUN_ID="50518176111"
ARTIFACT_ID="17322195784"
TOKEN=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
REPO="banzajeancy099-code/Kenny_test_public"
PHASES=[(0,10,"0–<10%"),(10,25,"10–<25%"),(25,50,"25–<50%"),(50,65,"50–<65%"),(65,90,"65–<90%"),(90,101,"90–100%")]

def download_kpe():
    target=Path("/tmp/kpe-genoa-player-metrics")
    if target.exists(): shutil.rmtree(target)
    target.mkdir(parents=True)
    subprocess.run(["gh","run","download",RUN_ID,"--repo",REPO,"--name","kpe-genoa-bzzoiro-full-player-metrics-v2","--dir",str(target)],check=True)
    return target

def phase_for(index,total):
    pct=index*100/total
    for lo,hi,label in PHASES:
        if lo<=pct<hi: return label
    return PHASES[-1][2]

def num(v):
    try: return float(v) if v not in ("",None) else None
    except (TypeError,ValueError): return None

def main():
    with MATCHES.open(newline="",encoding="utf-8") as f: matches=list(csv.DictReader(f))
    matches.sort(key=lambda r:(r["date"],r["opponent"]))
    if len(matches)!=38: raise ValueError(f"Expected 38 league matches, found {len(matches)}")
    if len({r["date"]+"|"+r["opponent"] for r in matches})!=38: raise ValueError("Duplicate match key.")
    if any(datetime.strptime(matches[i]["date"],"%Y-%m-%d")>datetime.strptime(matches[i+1]["date"],"%Y-%m-%d") for i in range(37)):
        raise ValueError("Chronology is not ascending.")
    for i,m in enumerate(matches,1):
        m["matchday"]=i; m["phase"]=phase_for(i,38)
        for k in ("genoa_goals_for","genoa_goals_against","points","goal_difference"):
            m[k]=int(m[k])
    totals={k:sum(m[k] for m in matches) for k in ("genoa_goals_for","genoa_goals_against","points")}
    totals.update({"matches":38,"wins":sum(m["result"]=="W" for m in matches),"draws":sum(m["result"]=="D" for m in matches),"losses":sum(m["result"]=="L" for m in matches),"clean_sheets":sum(m["genoa_goals_against"]==0 for m in matches)})
    totals["goal_difference"]=totals["genoa_goals_for"]-totals["genoa_goals_against"]
    totals["points_per_match"]=round(totals["points"]/38,3)
    totals["goals_for_per_match"]=round(totals["genoa_goals_for"]/38,3)
    totals["goals_against_per_match"]=round(totals["genoa_goals_against"]/38,3)
    totals["failed_to_score"]=sum(m["genoa_goals_for"]==0 for m in matches)
    totals["matches_conceding_2plus"]=sum(m["genoa_goals_against"]>=2 for m in matches)
    totals["home"]={"matches":sum(m["venue"]=="home" for m in matches),"points":sum(m["points"] for m in matches if m["venue"]=="home"),"goals_for":sum(m["genoa_goals_for"] for m in matches if m["venue"]=="home"),"goals_against":sum(m["genoa_goals_against"] for m in matches if m["venue"]=="home")}
    totals["away"]={"matches":sum(m["venue"]=="away" for m in matches),"points":sum(m["points"] for m in matches if m["venue"]=="away"),"goals_for":sum(m["genoa_goals_for"] for m in matches if m["venue"]=="away"),"goals_against":sum(m["genoa_goals_against"] for m in matches if m["venue"]=="away")}
    for side in ("home","away"):
        totals[side]["points_per_match"]=round(totals[side]["points"]/totals[side]["matches"],3)
    phase_rows=[]
    for label in [p[2] for p in PHASES]:
        group=[m for m in matches if m["phase"]==label]
        if not group: continue
        gf=sum(m["genoa_goals_for"] for m in group); ga=sum(m["genoa_goals_against"] for m in group); pts=sum(m["points"] for m in group)
        phase_rows.append({"phase":label,"matchdays":f'{group[0]["matchday"]}-{group[-1]["matchday"]}',"matches":len(group),"points":pts,"points_per_match":round(pts/len(group),3),"goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,"gf_per_match":round(gf/len(group),3),"ga_per_match":round(ga/len(group),3),"wins":sum(m["result"]=="W" for m in group),"draws":sum(m["result"]=="D" for m in group),"losses":sum(m["result"]=="L" for m in group),"clean_sheets":sum(m["genoa_goals_against"]==0 for m in group)})
    kpe_dir=download_kpe()
    summary=json.loads((kpe_dir/"collection_summary.json").read_text(encoding="utf-8"))
    with (kpe_dir/"player_match_metrics.csv").open(newline="",encoding="utf-8") as f:
        players=list(csv.DictReader(f))
    if summary.get("matches_found")!=38 or summary.get("player_match_rows")!=858 or summary.get("team_id")!=59:
        raise ValueError("KPE archive identity/count gate failed.")
    metric_names=["minutes","rating","goals","shots","shots_on_target","xa","xg","interceptions","tackles","duels_won","duels_total","blocks","key_passes","passes_total","passes_completed","dribbles_attempted","dribbles_successful"]
    coverage=[]; values={}
    for metric in metric_names:
        present=sum(1 for r in players if num(r.get(metric)) is not None)
        event_coverage=len({r["event_id"] for r in players if num(r.get(metric)) is not None})
        coverage.append({"metric":metric,"nonnull_rows":present,"rows":len(players),"row_coverage_pct":round(100*present/len(players),1),"events_covered":event_coverage,"events_total":38,"event_coverage_pct":round(100*event_coverage/38,1),"decision":"EXCLUDE_FROM_KTE_FEATURES"})
        values[metric]=present
    # Minutes is retained strictly as post-match exposure context, never as a pre-match predictor.
    coverage[0]["decision"]="DESCRIPTIVE_EXPOSURE_ONLY_NOT_PREDICTOR"
    # Check player-reported goals against the independently sourced match log.
    kpe_goals=sum(num(r.get("goals")) or 0 for r in players)
    goal_gap=int(totals["genoa_goals_for"]-kpe_goals)
    # Player exposure by id; do not infer missing names or impute values.
    exposure=defaultdict(lambda:{"minutes":0.0,"rows":0,"zero_minute_rows":0,"positive_minute_rows":0})
    for r in players:
        pid=r.get("player_id"); mins=num(r.get("minutes"))
        if pid in ("",None): continue
        exposure[pid]["rows"]+=1
        if mins is not None:
            exposure[pid]["minutes"]+=mins
            exposure[pid]["zero_minute_rows"]+=int(mins==0)
            exposure[pid]["positive_minute_rows"]+=int(mins>0)
    OUT.mkdir(parents=True,exist_ok=True)
    def write_csv(name,rows):
        if not rows: return
        with (OUT/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    write_csv("genoa_match_chronology.csv",matches)
    write_csv("genoa_collective_by_phase.csv",phase_rows)
    write_csv("genoa_kpe_metric_coverage.csv",coverage)
    write_csv("genoa_kpe_player_exposure.csv",[{"player_id":k,**v} for k,v in sorted(exposure.items())])
    report={"status":"DESCRIPTIVE_AUDIT_COMPLETE_KTE_TRAINING_BLOCKED","club":"Genoa","team_id":59,"competition":"Serie A","season":"2023/24","match_log_rows":38,"chronology_valid":True,"collective":totals,"phases":phase_rows,"kpe":{"provider":"Bzzoiro API v2","archive_run_id":RUN_ID,"artifact_id":ARTIFACT_ID,"matches":summary.get("matches_found"),"player_match_rows":len(players),"players":len(exposure),"unresolved_rows_quarantined":summary.get("unresolved_player_rows_quarantined"),"minutes_non_null":values["minutes"],"zero_minute_rows":sum(1 for r in players if num(r.get("minutes"))==0),"player_reported_goals":kpe_goals,"match_log_goals":totals["genoa_goals_for"],"goal_reconciliation_gap":goal_gap,"metric_coverage":coverage,"policy":"Post-match KPE metrics are descriptive only; none are eligible as pre-match predictors. Minutes are exposure context only. Goals are excluded because the player-stat sum does not reconcile with the match log. Sparse or empty metrics are excluded."},"integrity":{"odds_used":False,"h2h_used":False,"friendlies_included":False,"neon_writes":False,"model_training":False,"deployment":False},"next_gate":"Independent match-by-match source reconciliation and feature-availability timestamps are required before KTE fitting."}
    (OUT/"audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Genoa 2023/24 — KTE audit","",f'**Status : {report["status"]}**',"",f'- Matchs reconstitués : 38/38, ordre chronologique vérifié.',f'- Bilan : {totals["wins"]} V, {totals["draws"]} N, {totals["losses"]} D.',f'- Points : {totals["points"]}/114 ; buts : {totals["genoa_goals_for"]} pour, {totals["genoa_goals_against"]} contre ; différence {totals["goal_difference"]}.',f'- Clean sheets : {totals["clean_sheets"]}.','',"## Évolution par phase","", "| Phase | Matchs | Points/match | Buts pour | Buts contre | V-N-D |", "|---|---:|---:|---:|---:|---:|"]
    for p in phase_rows: lines.append(f'| {p["phase"]} ({p["matchdays"]}) | {p["matches"]} | {p["points_per_match"]} | {p["goals_for"]} | {p["goals_against"]} | {p["wins"]}-{p["draws"]}-{p["losses"]} |')
    lines += ["","## Raccord KPE","",f'- Archive Bzzoiro : 38 matchs, {len(players)} lignes joueur-match, {len(exposure)} identifiants joueurs.',f'- Minutes : {values["minutes"]}/{len(players)} lignes renseignées; {report["kpe"]["zero_minute_rows"]} lignes à 0 minute. Conservées comme exposition descriptive uniquement.',f'- Buts joueur : {kpe_goals} contre {totals["genoa_goals_for"]} dans le journal de match (écart {goal_gap}) : exclus.', '- Rating, xG/xA, passes, duels, tacles, interceptions, blocs et autres métriques : couverture insuffisante ou nulle; exclus.', '- Les statistiques KPE étant post-match, elles ne deviennent jamais des prédicteurs pré-match du même match.',"","## Contrôles","",'- Cotes/H2H : non utilisés. Amicaux : exclus.','- Écriture Neon : non. Entraînement KTE : non. Déploiement : non.','- Audit descriptif uniquement; la certification temporelle pré-match reste à établir.']
    (OUT/"audit_report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
