#!/usr/bin/env python3
"""Genoa 2023/24 KTE descriptive pilot. No model fitting, no DB writes."""
import csv, json, hashlib
from collections import defaultdict
from pathlib import Path
from datetime import date

SOURCE=Path("data/research/genoa_2023_24_serie_a_match_log.csv")
OUT=Path("artifacts/kte_genoa_2023_24")
PHASES=[(1,3,"0–<10%"),(4,9,"10–<25%"),(10,18,"25–<50%"),(19,24,"50–<65%"),(25,34,"65–<90%"),(35,38,"90–100%")]
KPE_CANDIDATES=["kpe_genoa_season_goals_per90","kpe_genoa_season_assists_per90","kpe_genoa_season_passes_completed_per90","kpe_genoa_season_tackles_won_per90","kpe_genoa_season_clearances_per90","kpe_genoa_recent5_goals_per90","kpe_genoa_recent5_tackles_won_per90"]

def sha256(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""): h.update(b)
 return h.hexdigest()

def phase_for(md):
 for lo,hi,label in PHASES:
  if lo<=md<=hi:return label
 raise ValueError(f"Matchday outside 1..38: {md}")

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 with SOURCE.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 if len(rows)!=38: raise SystemExit(f"Expected 38 matches, got {len(rows)}")
 rows.sort(key=lambda r:(r["date"],r["opponent"]))
 seen=set()
 for i,r in enumerate(rows,1):
  d=date.fromisoformat(r["date"])
  if d.isoformat() in seen: raise SystemExit(f"Duplicate date: {d}")
  seen.add(d.isoformat())
  if r["venue"] not in ("home","away"): raise SystemExit("Invalid venue")
  gf,ga=int(r["genoa_goals_for"]),int(r["genoa_goals_against"]); pts=int(r["points"])
  expected=3 if gf>ga else (1 if gf==ga else 0); result="W" if gf>ga else ("D" if gf==ga else "L")
  if pts!=expected or r["result"]!=result or int(r["goal_difference"])!=gf-ga: raise SystemExit(f"Score/result inconsistency at {d}")
  r.update({"matchday":i,"phase":phase_for(i),"gf":gf,"ga":ga,"points":pts,"goal_difference":gf-ga,
   "clean_sheet":int(ga==0),"failed_to_score":int(gf==0),"two_plus_conceded":int(ga>=2),
   "source_status":"RESULT_SOURCE_LINK_RECORDED","pre_match_features_used":"NONE"})
 with (OUT/"genoa_38_matches_chronological.csv").open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
 phase_rows=[]
 for lo,hi,label in PHASES:
  s=[r for r in rows if lo<=r["matchday"]<=hi]
  if not s:continue
  n=len(s); pts=sum(r["points"] for r in s); gf=sum(r["gf"] for r in s); ga=sum(r["ga"] for r in s)
  wins=sum(r["result"]=="W" for r in s); draws=sum(r["result"]=="D" for r in s); losses=sum(r["result"]=="L" for r in s)
  cs=sum(r["clean_sheet"] for r in s); fts=sum(r["failed_to_score"] for r in s)
  phase_rows.append({"phase":label,"matchday_start":lo,"matchday_end":hi,"matches":n,"points":pts,
   "points_per_match":round(pts/n,3),"wins":wins,"draws":draws,"losses":losses,"win_rate":round(wins/n,3),
   "goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,"goals_for_per_match":round(gf/n,3),
   "goals_against_per_match":round(ga/n,3),"goal_difference_per_match":round((gf-ga)/n,3),
   "clean_sheets":cs,"clean_sheet_rate":round(cs/n,3),"failed_to_score":fts,"failed_to_score_rate":round(fts/n,3),
   "matches_conceding_2plus":sum(r["two_plus_conceded"] for r in s)})
 with (OUT/"genoa_indicators_by_phase.csv").open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=list(phase_rows[0].keys()));w.writeheader();w.writerows(phase_rows)
 n=len(rows); pts=sum(r["points"] for r in rows); gf=sum(r["gf"] for r in rows); ga=sum(r["ga"] for r in rows)
 wins=sum(r["result"]=="W" for r in rows); draws=sum(r["result"]=="D" for r in rows); losses=sum(r["result"]=="L" for r in rows)
 home=[r for r in rows if r["venue"]=="home"]; away=[r for r in rows if r["venue"]=="away"]
 def split_stats(a):
  k=len(a); return {"matches":k,"points":sum(x["points"] for x in a),"points_per_match":round(sum(x["points"] for x in a)/k,3),"goals_for":sum(x["gf"] for x in a),"goals_against":sum(x["ga"] for x in a)}
 summary={"status":"DESCRIPTIVE_AUDIT_COMPLETE_KPE_EXCLUDED_NOT_TRAINING","club":"Genoa","competition":"Italy Serie A","season":"2023/24",
  "matches":n,"unique_dates":len(seen),"home_matches":len(home),"away_matches":len(away),"points":pts,"points_per_match":round(pts/n,3),
  "wins":wins,"draws":draws,"losses":losses,"win_rate":round(wins/n,3),"goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,
  "goals_for_per_match":round(gf/n,3),"goals_against_per_match":round(ga/n,3),"goal_difference_per_match":round((gf-ga)/n,3),
  "clean_sheets":sum(r["clean_sheet"] for r in rows),"failed_to_score":sum(r["failed_to_score"] for r in rows),
  "home":split_stats(home),"away":split_stats(away),"phase_counts":{x["phase"]:x["matches"] for x in phase_rows},
  "kpe":{"candidate_variables":KPE_CANDIDATES,"candidate_count":len(KPE_CANDIDATES),"reported_historical_coverage":"37/38 per candidate, documented only",
   "raw_feature_values_in_public_repo":False,"independent_recomputation":False,"temporal_availability_verified":False,"included_in_collective_indicators":False,
   "decision":"EXCLUDED_NOT_CERTIFIED","reason":"Raw match-level KPE values and independent source-availability timestamps are absent from this public repo snapshot."},
  "integrity":{"duplicate_dates":False,"score_result_consistency":"PASS","odds_used":False,"h2h_used":False,"pre_match_claims_made":False,"model_training":False,"database_writes":False,"deployment":False},
  "source_file":str(SOURCE),"source_sha256":sha256(SOURCE),
  "limitations":["Descriptive outcomes only; no opponent-strength adjustment.","Goals per match are a scoring-output proxy, not shot conversion efficiency.","No xG, xA, shots, tactical-role or KPE metric is included.","No pre-match availability certification or KTE fitting authorization."]}
 (OUT/"audit_report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 md=["# Genoa 2023/24 — KTE pilote collectif","","**Statut : DESCRIPTIVE_AUDIT_COMPLETE_KPE_EXCLUDED_NOT_TRAINING**","",
  f"- Matchs reconstruits : {n}/38, ordre chronologique",f"- Bilan : {wins} victoires, {draws} nuls, {losses} défaites",
  f"- Points : {pts} ({summary['points_per_match']} par match)",f"- Buts : {gf} marqués, {ga} encaissés, différence {gf-ga:+d}",
  f"- Clean sheets : {summary['clean_sheets']}; matchs sans marquer : {summary['failed_to_score']}",
  f"- Domicile : {len(home)} matchs; extérieur : {len(away)} matchs",
  "- KPE : 7 variables candidates documentées, exclues faute de valeurs brutes et de preuve temporelle indépendante",
  "- Entraînement KTE : non lancé; Neon : aucune écriture; odds/H2H : non utilisés","","## Indicateurs par phase","",
  "| Phase | Matchs | Points/m | V-N-D | BP | BC | Diff. | Clean sheets |","|---|---:|---:|---:|---:|---:|---:|---:|"]
 for x in phase_rows: md.append(f"| {x['phase']} | {x['matches']} | {x['points_per_match']} | {x['wins']}-{x['draws']}-{x['losses']} | {x['goals_for']} | {x['goals_against']} | {x['goal_difference']:+d} | {x['clean_sheets']} |")
 md += ["","## Intégration KPE","","Les sept variables Genoa documentées dans le dossier chronologique sont conservées comme candidates, mais aucune n'entre dans les indicateurs ni dans un jeu d'entraînement. La couverture de 37/38 est une affirmation documentaire non recalculée ici. Le dépôt ne contient pas les valeurs brutes nécessaires ni les horodatages indépendants prouvant la disponibilité avant chaque coup d'envoi.","","## Limites","",
  "- Les buts par match mesurent la production offensive, pas l'efficacité tirs/buts.","- Pas de xG/xA, tirs, pressing, possession, rôles ou variables KPE.",
  "- Les phases sont descriptives et non corrigées de la force des adversaires.","- Aucun modèle entraîné, aucune écriture Neon, aucun déploiement."]
 (OUT/"audit_report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
 with (OUT/"kpe_candidate_exclusion_register.csv").open("w",encoding="utf-8",newline="") as f:
  fields=["variable","reported_coverage","raw_values_recomputed","temporal_availability_verified","included","decision","reason"]
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for v in KPE_CANDIDATES:w.writerow({"variable":v,"reported_coverage":"37/38 (documented only)","raw_values_recomputed":"no","temporal_availability_verified":"no","included":"no","decision":"EXCLUDED_NOT_CERTIFIED","reason":"Raw feature values and independent publication/retrieval timestamps absent from public repo snapshot."})
 print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
