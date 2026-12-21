#!/usr/bin/env python3
"""Genoa 2023/24 chronological collective audit. Descriptive only; never trains or writes to a DB."""
import csv, json, hashlib
from collections import defaultdict
from datetime import date
from pathlib import Path

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
OUT = Path("artifacts/kte_genoa_2023_24_collective_audit")
PHASES = [(0.00,0.10,"0–<10%"),(0.10,0.25,"10–<25%"),(0.25,0.50,"25–<50%"),
          (0.50,0.65,"50–<65%"),(0.65,0.90,"65–<90%"),(0.90,1.01,"90–100%")]

def phase_for(match_no, total):
    progress=(match_no-1)/total
    for i,(lo,hi,label) in enumerate(PHASES,1):
        if lo <= progress < hi:
            return i,label
    return 6,PHASES[-1][2]

def write_csv(path, rows):
    if not rows:
        path.write_text("",encoding="utf-8"); return
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    raw=list(csv.DictReader(SOURCE.open(encoding="utf-8-sig",newline="")))
    if len(raw)!=38: raise SystemExit(f"Expected 38 Genoa Serie A matches, found {len(raw)}")
    raw.sort(key=lambda r:(r["date"],r["opponent"]))
    seen=set(); matches=[]
    for n,r in enumerate(raw,1):
        d=date.fromisoformat(r["date"])
        key=(r["date"],r["opponent"],r["venue"])
        if key in seen: raise SystemExit(f"Duplicate match key: {key}")
        seen.add(key)
        gf=int(r["genoa_goals_for"]); ga=int(r["genoa_goals_against"])
        if gf!=int(r["home_goals"] if r["venue"]=="home" else r["away_goals"]):
            raise SystemExit(f"Genoa goals-for mismatch on {key}")
        if ga!=int(r["away_goals"] if r["venue"]=="home" else r["home_goals"]):
            raise SystemExit(f"Genoa goals-against mismatch on {key}")
        pts=3 if gf>ga else (1 if gf==ga else 0)
        result="W" if gf>ga else ("D" if gf==ga else "L")
        if int(r["points"])!=pts or r["result"]!=result:
            raise SystemExit(f"Points/result mismatch on {key}")
        phase,phase_name=phase_for(n,len(raw))
        matches.append({"match_no":n,"date":r["date"],"opponent":r["opponent"],"venue":r["venue"],
          "home_team":r["home_team"],"away_team":r["away_team"],"goals_for":gf,"goals_against":ga,
          "goal_difference":gf-ga,"points":pts,"result":result,"clean_sheet":int(ga==0),
          "failed_to_score":int(gf==0),"phase":phase,"phase_name":phase_name,"source":r["source"]})
    phase_rows=[]
    for phase,phase_name in enumerate([x[2] for x in PHASES],1):
        group=[m for m in matches if m["phase"]==phase]
        if not group: continue
        n=len(group); gf=sum(x["goals_for"] for x in group); ga=sum(x["goals_against"] for x in group)
        pts=sum(x["points"] for x in group); wins=sum(x["result"]=="W" for x in group)
        draws=sum(x["result"]=="D" for x in group); losses=sum(x["result"]=="L" for x in group)
        phase_rows.append({"phase":phase,"phase_name":phase_name,"match_from":group[0]["match_no"],
          "match_to":group[-1]["match_no"],"matches":n,"points":pts,"points_per_match":round(pts/n,3),
          "wins":wins,"draws":draws,"losses":losses,"win_rate":round(wins/n,3),
          "goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,
          "goals_for_per_match":round(gf/n,3),"goals_against_per_match":round(ga/n,3),
          "clean_sheets":sum(x["clean_sheet"] for x in group),
          "failed_to_score":sum(x["failed_to_score"] for x in group)})
    n=len(matches); gf=sum(x["goals_for"] for x in matches); ga=sum(x["goals_against"] for x in matches)
    pts=sum(x["points"] for x in matches); wins=sum(x["result"]=="W" for x in matches)
    draws=sum(x["result"]=="D" for x in matches); losses=sum(x["result"]=="L" for x in matches)
    home=[x for x in matches if x["venue"]=="home"]; away=[x for x in matches if x["venue"]=="away"]
    def venue_summary(rows):
        k=len(rows); return {"matches":k,"points":sum(x["points"] for x in rows),
          "points_per_match":round(sum(x["points"] for x in rows)/k,3),
          "goals_for":sum(x["goals_for"] for x in rows),"goals_against":sum(x["goals_against"] for x in rows),
          "wins":sum(x["result"]=="W" for x in rows),"draws":sum(x["result"]=="D" for x in rows),
          "losses":sum(x["result"]=="L" for x in rows)}
    summary={"status":"DESCRIPTIVE_COLLECTIVE_AUDIT_NOT_TRAINING","club":"Genoa","competition":"Italy Serie A",
      "season":"2023/24","matches":n,"home_matches":len(home),"away_matches":len(away),
      "record":{"wins":wins,"draws":draws,"losses":losses,"points":pts,"points_per_match":round(pts/n,3)},
      "attack":{"goals_for":gf,"goals_for_per_match":round(gf/n,3),"failed_to_score":sum(x["failed_to_score"] for x in matches)},
      "defense":{"goals_against":ga,"goals_against_per_match":round(ga/n,3),
        "goal_difference":gf-ga,"clean_sheets":sum(x["clean_sheet"] for x in matches)},
      "efficiency":{"win_rate":round(wins/n,3),"points_per_match":round(pts/n,3),
        "goals_for_per_match":round(gf/n,3),"shots_conversion":"NOT_COMPUTABLE_NO_VERIFIED_SHOT_DENOMINATOR"},
      "venue":{"home":venue_summary(home),"away":venue_summary(away)},
      "phase_definitions":"six season-progress bands applied to chronological match index (index starts at 0)",
      "phases":phase_rows,
      "kpe_integration":{"status":"NOT_INTEGRATED_IN_THIS_RUN",
        "reason":"The repository snapshot contains the KPE chronology summary but not the normalized player-match metric table or per-match certified KPE feature export. Candidate KPE values are not silently substituted.",
        "candidate_features_documented":7,"certified_kpe_features_used":0},
      "integrity":{"chronological":True,"unique_match_keys":len(seen)==38,"score_points_consistency":"PASS",
        "source":"Football-Data.co.uk Serie A 2023/24 match log","odds_used":False,"h2h_used":False,
        "friendlies_included":False,"neon_writes":False,"model_training":False,"deployment":False},
      "limitations":["Retrospective descriptive statistics only; not a causal explanation.",
        "Shot conversion cannot be computed without a verified shots denominator.",
        "KPE candidate variables are not included until their source export, semantics, coverage and temporal eligibility are verified.",
        "Three-hour pre-kickoff availability is not certified by this match-results file."]}
    write_csv(OUT/"genoa_38_matches_chronological.csv",matches)
    write_csv(OUT/"genoa_collective_by_phase.csv",phase_rows)
    (OUT/"audit_report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md=["# Genoa 2023/24 — audit collectif chronologique","",
      "**Statut : DESCRIPTIVE_COLLECTIVE_AUDIT_NOT_TRAINING**","",
      f"- Matchs : {n}/38 ; domicile : {len(home)} ; extérieur : {len(away)}",
      f"- Bilan : {wins} V, {draws} N, {losses} D ; {pts} points ({pts/n:.3f}/match)",
      f"- Attaque : {gf} buts ({gf/n:.3f}/match)",
      f"- Défense : {ga} buts encaissés ({ga/n:.3f}/match), {summary['defense']['clean_sheets']} clean sheets",
      f"- Différence de buts : {gf-ga:+d}",
      f"- KPE : 0 variable certifiée intégrée dans cette exécution ({summary['kpe_integration']['reason']})","",
      "## Évolution par phase","",
      "| Phase | Matchs | Points | Pts/match | V-N-D | BP | BC | Diff. | Clean sheets |",
      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in phase_rows:
        md.append(f"| {p['phase_name']} | {p['matches']} | {p['points']} | {p['points_per_match']:.3f} | {p['wins']}-{p['draws']}-{p['losses']} | {p['goals_for']} | {p['goals_against']} | {p['goal_difference']:+d} | {p['clean_sheets']} |")
    md += ["","## Contrôles et limites","",
      "- 38 matchs triés par date; clés de match uniques; cohérence score/résultat/points contrôlée.",
      "- Les six phases utilisent le rang chronologique des matchs rapporté à 38.",
      "- L'efficacité tirs/buts n'est pas calculable sans dénominateur de tirs vérifié.",
      "- Les 7 variables KPE mentionnées dans la documentation restent candidates, pas certifiées; aucune n'est ajoutée à cette agrégation.",
      "- Pas de cotes, H2H, amicaux, écriture Neon, entraînement ou déploiement.",
      "- Les résultats sont post-match : ils décrivent la saison, ils ne deviennent pas des prédicteurs pré-match.",
      ""]
    (OUT/"audit_report.md").write_text("\n".join(md),encoding="utf-8")
    print(json.dumps({"status":summary["status"],"matches":n,"record":summary["record"],
      "attack":summary["attack"],"defense":summary["defense"],"phases":phase_rows,
      "kpe_integration":summary["kpe_integration"],"outputs":str(OUT)},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
