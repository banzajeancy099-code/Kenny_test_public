#!/usr/bin/env python3
"""Genoa KPE temporal provenance audit. It never trains or writes to a database."""
import csv, json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

RAW_DIR=Path("artifacts/input/kpe")
BRIDGE_DIR=Path("artifacts/input/bridge")
OUT=Path("artifacts/kte_genoa_2023_24_temporal_audit")
FEATURES=[
 "kpe_genoa_season_goals_per90","kpe_genoa_season_assists_per90",
 "kpe_genoa_season_passes_completed_per90","kpe_genoa_season_tackles_won_per90",
 "kpe_genoa_season_clearances_per90","kpe_genoa_recent5_goals_per90",
 "kpe_genoa_recent5_tackles_won_per90"
]

def csv_rows(z,n):
 with z.open(n) as f: return list(csv.DictReader(f))

def parse_dt(s):
 return datetime.fromisoformat(s.replace("Z","+00:00"))

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 required=[RAW_DIR/"collection_summary.json",RAW_DIR/"bzzoiro_player_stats_raw.json",RAW_DIR/"player_match_metrics.csv",
           BRIDGE_DIR/"kte_genoa_kpe_match_bridge.csv",BRIDGE_DIR/"kte_genoa_kte_compact_candidate.csv",
           BRIDGE_DIR/"kte_genoa_kpe_bridge_audit.json",BRIDGE_DIR/"kte_genoa_kte_compact_candidate_audit.json"]
 for p in required:
  if not p.is_file(): raise SystemExit("Missing downloaded artifact file: "+str(p))
 summary=json.loads((RAW_DIR/"collection_summary.json").read_text(encoding="utf-8"))
 raw=json.loads((RAW_DIR/"bzzoiro_player_stats_raw.json").read_text(encoding="utf-8"))
 with (RAW_DIR/"player_match_metrics.csv").open(encoding="utf-8-sig",newline="") as f:
  metrics=list(csv.DictReader(f))
 with (BRIDGE_DIR/"kte_genoa_kpe_match_bridge.csv").open(encoding="utf-8-sig",newline="") as f:
  bridge=list(csv.DictReader(f))
 with (BRIDGE_DIR/"kte_genoa_kte_compact_candidate.csv").open(encoding="utf-8-sig",newline="") as f:
  candidate=list(csv.DictReader(f))
 bridge_audit=json.loads((BRIDGE_DIR/"kte_genoa_kpe_bridge_audit.json").read_text(encoding="utf-8"))
 compact_audit=json.loads((BRIDGE_DIR/"kte_genoa_kte_compact_candidate_audit.json").read_text(encoding="utf-8"))

 raw_by_id={str(x["event_id"]):x for x in raw}
 metric_ids={str(x["event_id"]) for x in metrics}
 bridge_by_id={str(x["event_id"]):x for x in bridge}
 candidate_by_id={str(x["event_id"]):x for x in candidate}
 if len(bridge)!=38 or len(bridge_by_id)!=38: raise SystemExit("Expected 38 unique Genoa bridge rows")
 if summary.get("matches_found")!=38 or summary.get("player_match_rows")!=858: raise SystemExit("Bzzoiro capture baseline mismatch")
 if len(raw_by_id)!=38 or len(metric_ids)!=38: raise SystemExit("Raw archive does not contain 38 distinct match IDs")
 if bridge_audit.get("event_id_exact_match") is not True or bridge_audit.get("home_away_identity_match") is not True: raise SystemExit("Bridge identity audit not passed")
 if bridge_audit.get("overlap_metric_comparisons")!=504 or bridge_audit.get("overlap_mismatches")!=0: raise SystemExit("Bridge overlap comparisons failed")
 if compact_audit.get("exact_event_join") is not True or compact_audit.get("imputation") is not False: raise SystemExit("Compact candidate join/null audit failed")

 raw_dates={eid:raw_by_id[eid]["date"] for eid in raw_by_id}
 rows=[]
 all_chrono=True
 for eid,b in sorted(bridge_by_id.items(),key=lambda kv:parse_dt(kv[1]["kickoff_utc"])):
  kickoff=parse_dt(b["kickoff_utc"])
  prior=[x for x in (b.get("genoa_prior_event_ids") or "").split(";") if x]
  if len(prior)!=int(b["genoa_prior_match_count"]): raise SystemExit(f"Prior count mismatch for {eid}")
  if eid in prior: raise SystemExit(f"Target event leaks into its own prior history: {eid}")
  missing=[x for x in prior if x not in raw_by_id]
  if missing: raise SystemExit(f"Prior event IDs missing from raw archive for {eid}: {missing}")
  not_before=[x for x in prior if raw_dates[x]>=kickoff.date().isoformat()]
  if not_before: all_chrono=False
  prev=[parse_dt(bridge_by_id[x]["kickoff_utc"]) for x in prior if x in bridge_by_id]
  last_prior=max(prev) if prev else None
  day_gap=(kickoff.date()-last_prior.date()).days if last_prior else None
  c=candidate_by_id.get(eid)
  if c is None: raise SystemExit(f"Candidate row missing event {eid}")
  row={"event_id":eid,"kickoff_utc":b["kickoff_utc"],"genoa_side":b["genoa_side"],
       "prior_match_count":len(prior),"prior_event_ids": ";".join(prior),
       "prior_ids_all_in_raw_archive":not bool(missing),"target_excluded_from_history":eid not in prior,
       "prior_raw_dates_strictly_before_target":not bool(not_before),
       "last_prior_kickoff_utc":last_prior.isoformat() if last_prior else "",
       "calendar_days_since_last_prior_kickoff":day_gap if day_gap is not None else "",
       "source_published_at_present":False,"source_updated_at_present":False,
       "t_minus_3h_availability":"NOT_VERIFIABLE_NO_HISTORICAL_PUBLICATION_TIMESTAMP"}
  for f in FEATURES:
   row[f+"_value_present"]=bool(c.get(f))
  rows.append(row)

 # Seven metrics are snapshots built from previous Genoa matches, but provider publication timestamps are absent.
 feature_rows=[]
 for f in FEATURES:
  covered=sum(bool(candidate_by_id[eid].get(f)) for eid in bridge_by_id)
  feature_rows.append({"feature":f,"covered_matches":covered,"total_matches":38,
   "coverage_rate":round(covered/38,4),"chronological_prior_only":"PASS" if all_chrono else "FAIL",
   "source_publication_timestamp":"MISSING","t_minus_3h_status":"NOT_VERIFIABLE",
   "training_eligible":False})
 if not all_chrono: raise SystemExit("Chronological prior-only validation failed")
 report={
  "status":"TEMPORAL_AUDIT_CHRONOLOGY_PASS_T_MINUS_3H_NOT_VERIFIABLE",
  "club":"Genoa","season":"2023/24","competition":"Italy Serie A",
  "matches_checked":len(rows),"chronological_prior_only":"PASS",
  "same_match_postmatch_leakage":"NOT_DETECTED",
  "kpe_features_checked":len(FEATURES),"features":feature_rows,
  "source_provenance":{"provider":"Bzzoiro API v2","raw_capture_started_at_utc":summary.get("started_at_utc"),
    "raw_capture_finished_at_utc":summary.get("finished_at_utc"),
    "raw_capture_is_historical_fetch":True,
    "raw_player_stats_payload_has_published_at":False,
    "raw_player_stats_payload_has_updated_at":False,
    "lineup_payload_updated_at_is_not_metric_publication_evidence":True},
  "t_minus_3h_certification":{"status":"NOT_CERTIFIED","reason":"The raw historical player-stat payloads expose event date and metric values, but no source published_at/updated_at timestamp or archived observation proving the metrics were available by kickoff minus three hours. The collection itself occurred in December 2026, after the 2023/24 season."},
  "training_decision":"BLOCKED_FOR_KTE_TRAINING",
  "neon_writes":False,"model_training":False,"deployment":False,
  "odds_used":False,"h2h_used":False,"imputation":False,
  "limitations":["A strictly earlier match date proves chronology, not publication time.",
    "Kickoff timestamps of prior matches are not final-whistle or statistics-publication timestamps.",
    "The API retrieval timestamp in 2026 cannot establish what was visible before historical kickoffs.",
    "No feature may be promoted to T-3h-certified without independent timestamped source evidence."]
 }
 with (OUT/"genoa_temporal_match_ledger.csv").open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 with (OUT/"genoa_temporal_feature_gate.csv").open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(feature_rows[0]));w.writeheader();w.writerows(feature_rows)
 (OUT/"temporal_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 md=["# Genoa 2023/24 — certification temporelle KPE","",
 "**Statut : CHRONOLOGIE PASSÉE ; disponibilité T-3h NON VÉRIFIABLE.**","",
 f"- Matchs vérifiés : {len(rows)}/38.",
 "- Historique strictement antérieur à la rencontre cible : PASS.",
 "- Fuite du match cible vers ses propres variables KPE : non détectée.",
 "- Horodatages source de publication/mise à jour des statistiques : absents.",
 f"- Collecte Bzzoiro effectuée du {summary.get('started_at_utc')} au {summary.get('finished_at_utc')}, donc après la saison 2023/24.",
 "- Le timestamp de collecte en 2026 ne prouve pas une disponibilité avant les coups d'envoi de 2023/24.","",
 "## Contrôle par variable","",
 "| Variable | Couverture | Chronologie | Publication source | T-3h |",
 "|---|---:|---|---|---|"]
 for x in feature_rows:
  md.append(f"| {x['feature']} | {x['covered_matches']}/38 ({x['coverage_rate']:.1%}) | PASS | absente | NON VÉRIFIABLE |")
 md += ["","## Décision","",
 "**Les sept variables restent bloquées pour l'entraînement KTE.** Une date de match antérieure ne prouve pas à elle seule que les statistiques étaient publiées trois heures avant le match suivant. Il faut une archive horodatée du fournisseur ou une source indépendante qui documente la date/heure de publication.",
 "","Aucune écriture Neon, aucun entraînement, aucun déploiement. Pas de cotes ni H2H.",""]
 (OUT/"temporal_audit.md").write_text("\n".join(md),encoding="utf-8")
 print(json.dumps({"status":report["status"],"matches_checked":len(rows),"chronological_prior_only":all_chrono,
   "features":feature_rows,"t_minus_3h":report["t_minus_3h_certification"],"outputs":str(OUT)},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
