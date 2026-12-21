#!/usr/bin/env python3
"""Genoa 2023/24 chronological collective audit with gated KPE sidecar.
Descriptive only: no model fitting, database writes, odds, H2H or imputation.
"""
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path
from datetime import datetime

PHASES = [
    (1, 0.00, 0.10, "0–<10%"),
    (2, 0.10, 0.25, "10–<25%"),
    (3, 0.25, 0.50, "25–<50%"),
    (4, 0.50, 0.65, "50–<65%"),
    (5, 0.65, 0.90, "65–<90%"),
    (6, 0.90, 1.01, "90–100%"),
]
# Exact value-level mappings only; non-equivalent new fields remain excluded.
KPE_CANDIDATES = [
    "genoa_season_goals_per90",
    "genoa_season_assists_per90",
    "genoa_recent5_goals_per90",
]
MIN_COVERAGE = 0.90

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def number(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def phase_for(index_zero_based, total):
    progress=index_zero_based/total
    for n,lo,hi,label in PHASES:
        if lo <= progress < hi:
            return n,label
    return 6,PHASES[-1][3]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--match-log",required=True)
    ap.add_argument("--kte",required=True)
    ap.add_argument("--kpe-features",required=True)
    ap.add_argument("--kpe-bridge-audit",required=True)
    ap.add_argument("--kpe-coverage-audit",required=True)
    ap.add_argument("--out",required=True)
    a=ap.parse_args()
    matchlog=read_csv(a.match_log); kte=read_csv(a.kte); kpe=read_csv(a.kpe_features)
    bridge=json.loads(Path(a.kpe_bridge_audit).read_text())
    cov=json.loads(Path(a.kpe_coverage_audit).read_text())
    if len(matchlog)!=38 or len({r["date"] for r in matchlog})!=38:
        raise SystemExit("BLOCKED: Genoa match log must contain 38 unique dated fixtures")
    if len(kte)!=380 or len({r["event_id"] for r in kte})!=380:
        raise SystemExit("BLOCKED: Italy KTE matrix must contain 380 unique fixtures")
    if len(kpe)!=38 or len({r["event_id"] for r in kpe})!=38:
        raise SystemExit("BLOCKED: KPE sidecar must contain 38 unique Genoa fixtures")
    if bridge.get("event_id_exact_match") is not True or bridge.get("home_away_identity_match") is not True:
        raise SystemExit("BLOCKED: KPE bridge exact event/venue identity audit did not pass")
    if bridge.get("overlap_value_match_rate") != 1.0 or bridge.get("overlap_mismatches") != 0:
        raise SystemExit("BLOCKED: KPE overlap value comparison did not pass")
    if bridge.get("odds_used") or bridge.get("h2h_used") or bridge.get("same_match_postmatch_features_used"):
        raise SystemExit("BLOCKED: forbidden/leaking source flag in KPE bridge audit")

    kte_by_id={r["event_id"]:r for r in kte}
    kpe_by_id={r["event_id"]:r for r in kpe}
    # Map fixture identity by date, Genoa side and opponent; never by row order alone.
    match_by_key={(r["date"],r["venue"]):r for r in matchlog}
    aliases={"SSC Napoli":"Napoli","AC Milan":"Milan","Hellas Verona":"Verona",
             "AS Roma":"Roma","FC Internazionale Milano":"Inter"}
    rows=[]
    ordered=sorted(kte, key=lambda r:(r["kickoff_utc"],r["event_id"]))
    geno=[r for r in ordered if r["home_team_name"]=="Genoa" or r["away_team_name"]=="Genoa"]
    if len(geno)!=38:
        raise SystemExit(f"BLOCKED: expected 38 Genoa fixtures in KTE matrix, got {len(geno)}")
    for i,k in enumerate(geno):
        eid=k["event_id"]; side="home" if k["home_team_name"]=="Genoa" else "away"
        opponent=k["away_team_name"] if side=="home" else k["home_team_name"]
        date=k["kickoff_utc"][:10]
        key=(date,side)
        m=match_by_key.get(key)
        if not m:
            matches=[x for x in matchlog if x["venue"]==side and aliases.get(x["opponent"],x["opponent"])==opponent]
            if len(matches)!=1: raise SystemExit(f"BLOCKED: fixture identity unresolved for {eid} {date} {opponent}")
            m=matches[0]
        if aliases.get(m["opponent"],m["opponent"]) != aliases.get(opponent,opponent):
            raise SystemExit(f"BLOCKED: opponent identity mismatch for {eid}: log={m['opponent']} KTE={opponent}")
        if aliases.get(m["home_team"],m["home_team"])!=aliases.get(k["home_team_name"],k["home_team_name"]) or aliases.get(m["away_team"],m["away_team"])!=aliases.get(k["away_team_name"],k["away_team_name"]):
            raise SystemExit(f"BLOCKED: home/away mismatch for event {eid}")
        if int(m["home_goals"])!=int(k["target_home_goals"]) or int(m["away_goals"])!=int(k["target_away_goals"]):
            raise SystemExit(f"BLOCKED: score mismatch for event {eid}")
        pno,plabel=phase_for(i,38)
        kp=kpe_by_id[eid]
        if kp.get("genoa_side")!=side:
            raise SystemExit(f"BLOCKED: KPE side mismatch for event {eid}")
        row={
            "matchday_index":i+1,"event_id":eid,"date":date,"opponent":opponent,"venue":side,
            "phase":pno,"phase_name":plabel,"goals_for":int(m["genoa_goals_for"]),
            "goals_against":int(m["genoa_goals_against"]),"goal_difference":int(m["goal_difference"]),
            "points":int(m["points"]),"result":m["result"],
            "clean_sheet":int(int(m["genoa_goals_against"])==0),
            "scored":int(int(m["genoa_goals_for"])>0),
            "kpe_prior_matches":int(kp["genoa_prior_match_count"]),
        }
        for f in KPE_CANDIDATES:
            row[f]=number(kp.get(f))
        rows.append(row)
    if len({r["event_id"] for r in rows})!=38:
        raise SystemExit("BLOCKED: duplicate or missing event mapping")

    # Retrospective collective indicators, strictly separated from pre-match features.
    n=len(rows); wins=sum(r["result"]=="W" for r in rows); draws=sum(r["result"]=="D" for r in rows); losses=sum(r["result"]=="L" for r in rows)
    gf=sum(r["goals_for"] for r in rows); ga=sum(r["goals_against"] for r in rows); pts=sum(r["points"] for r in rows)
    overall={
        "matches":n,"wins":wins,"draws":draws,"losses":losses,"points":pts,"points_per_match":round(pts/n,3),
        "goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,
        "goals_for_per_match":round(gf/n,3),"goals_against_per_match":round(ga/n,3),
        "clean_sheets":sum(r["clean_sheet"] for r in rows),"matches_scored":sum(r["scored"] for r in rows),
        "points_efficiency_pct":round(pts/(3*n)*100,2),"win_rate_pct":round(wins/n*100,2),
        "scoring_match_rate_pct":round(sum(r["scored"] for r in rows)/n*100,2),
    }
    phase_rows=[]
    for p,_,_,label in PHASES:
        g=[r for r in rows if r["phase"]==p]
        if not g: continue
        c=len(g); pg=sum(r["points"] for r in g); pfg=sum(r["goals_for"] for r in g); pag=sum(r["goals_against"] for r in g)
        item={"phase":p,"phase_name":label,"matches":c,"wins":sum(r["result"]=="W" for r in g),
              "draws":sum(r["result"]=="D" for r in g),"losses":sum(r["result"]=="L" for r in g),
              "points":pg,"points_per_match":round(pg/c,3),"goals_for":pfg,"goals_against":pag,
              "goal_difference":pfg-pag,"goals_for_per_match":round(pfg/c,3),
              "goals_against_per_match":round(pag/c,3),"clean_sheets":sum(r["clean_sheet"] for r in g)}
        for f in KPE_CANDIDATES:
            vals=[r[f] for r in g if r[f] is not None]
            item[f+"_mean"]=round(sum(vals)/len(vals),6) if vals else None
            item[f+"_coverage"]=f"{len(vals)}/{c}"
        phase_rows.append(item)

    kpe_coverage={}
    selected=[]
    for f in KPE_CANDIDATES:
        vals=[r[f] for r in rows if r[f] is not None]
        rate=len(vals)/n
        verified=(rate>=MIN_COVERAGE and bridge.get("overlap_mismatches")==0 and bridge.get("event_id_exact_match") is True)
        kpe_coverage[f]={"available_matches":len(vals),"total_matches":n,"coverage_rate":round(rate,4),
                         "overlap_comparison_match_rate":bridge.get("overlap_value_match_rate"),
                         "value_level_verification":"PASS_SOURCE_VALUE_CROSSCHECK_PROVIDER_GLOSSARY_PENDING" if verified else "INSUFFICIENT",
                         "provider_glossary":"NOT_INDEPENDENTLY_DOCUMENTED",
                         "h3_temporal_certification":"NOT_CERTIFIED",
                         "eligible_for_descriptive_history":verified,
                         "eligible_for_pre_match_model_training":False}
        if verified:selected.append(f)
    report={
        "status":"GENOA_2023_24_COLLECTIVE_RECONSTRUCTION_COMPLETE_DESCRIPTIVE_ONLY",
        "club":"Genoa","competition":"Italy Serie A","season":"2023/24","team_id":59,
        "chronology":{"matches":n,"unique_event_ids":len({r["event_id"] for r in rows}),
                      "date_ordered":True,"home_away_identity_checked":True,"score_identity_checked":True,
                      "phase_progress_rule":"phase determined by completed-season fraction before each match: (matchday_index-1)/38"},
        "overall":overall,"phase_summaries":phase_rows,
        "kpe_integration":{"source_run_id":bridge.get("source_run_id"),"source_player_match_rows":bridge.get("source_rows"),
          "player_snapshots":bridge.get("player_level_rows"),"distinct_players":bridge.get("distinct_players"),
          "exact_overlap_values":bridge.get("exact_overlap_values"),"overlap_metric_comparisons":bridge.get("overlap_metric_comparisons"),
          "selected_metrics":selected,"coverage":kpe_coverage,
          "excluded_non_equivalent_metrics":["genoa_season_passes_completed_per90","genoa_season_tackles_won_per90","genoa_season_clearances_per90","genoa_recent5_tackles_won_per90"],
          "xg_xa_decision":"EXCLUDED_FROM_SELECTED_FEATURES_LOW_COVERAGE",
          "h3_temporal_certification":"NOT_CERTIFIED; strict prior calendar dates used, but independent H-3 source timestamps absent",
          "provider_glossary":"NOT_INDEPENDENTLY_DOCUMENTED"},
        "integrity":{"odds_used":False,"h2h_used":False,"friendlies_included":False,"imputation":False,
          "same_match_postmatch_predictors":False,"model_training":False,"neon_writes":False,"deployment":False},
        "limitations":["KPE values are descriptive historical context, not H-3-certified model predictors.",
          "KPE player metrics are aggregated over players and depend on source coverage; nulls are retained.",
          "No shots/total attempts denominator in the club match log, so shot-conversion rate is not calculated.",
          "Phase comparisons are descriptive and not adjusted for opponent strength, venue mix or red cards.",
          "No causal effect is attributed to transfers, coaching or injuries."]
    }
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    def write(path, data):
        if not data:return
        with open(path,"w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    write(out/"genoa_2023_24_match_by_match.csv",rows)
    write(out/"genoa_2023_24_collective_by_phase.csv",phase_rows)
    (out/"genoa_2023_24_collective_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md=["# Genoa 2023/24 — reconstruction collective chronologique","",
        "**Statut : descriptif rétrospectif, pas un entraînement KTE.**","",
        f"- Matchs contrôlés : {n}/38",f"- Bilan : {wins} V – {draws} N – {losses} D",
        f"- Points : {pts}/114 ({overall['points_efficiency_pct']} % des points possibles)",
        f"- Buts : {gf} marqués, {ga} encaissés (différence {gf-ga:+d})",
        f"- Clean sheets : {overall['clean_sheets']}/38",
        f"- KPE : {len(selected)} variables retenues en descriptif avec couverture ≥ {int(MIN_COVERAGE*100)} % et comparaison exacte avec les agrégats KTE.",
        "- Certification H-3 : aucune variable KPE certifiée pour l'entraînement pré-match.","",
        "## Évolution par phase","",
        "| Phase | Matchs | V-N-D | Points/match | Buts marqués/match | Buts encaissés/match | Clean sheets |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for x in phase_rows:md.append(f"| {x['phase_name']} | {x['matches']} | {x['wins']}-{x['draws']}-{x['losses']} | {x['points_per_match']} | {x['goals_for_per_match']} | {x['goals_against_per_match']} | {x['clean_sheets']} |")
    md += ["","## Variables KPE retenues en descriptif","",
        "| Variable | Couverture | Concordance | H-3 |",
        "|---|---:|---|---|"]
    for f in KPE_CANDIDATES:
        x=kpe_coverage[f];md.append(f"| {f} | {x['available_matches']}/38 ({x['coverage_rate']*100:.1f} %) | {x['value_level_verification']} | Non certifié |")
    md += ["","Les xG et xA sont exclus en raison de leur couverture insuffisante. Les passes complétées, tacles gagnés et dégagements sont aussi exclus : aucune équivalence exacte avec les agrégats KTE n'a été démontrée. Le glossaire fournisseur reste à documenter. Aucune variable KPE n'est utilisée comme prédicteur d'entraînement, faute de preuve H-3 indépendante.","",
        "## Contrôles","- Ordre chronologique et correspondance exacte des 38 fixtures contrôlés.",
        "- Scores et identité domicile/extérieur rapprochés avec la matrice KTE.",
        "- Valeurs manquantes conservées; aucune imputation.",
        "- Aucun odds/cotes, H2H ou friendly.",
        "- Aucun entraînement, aucune écriture Neon, aucun déploiement.",""]
    (out/"genoa_2023_24_collective_report.md").write_text("\n".join(md))
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
