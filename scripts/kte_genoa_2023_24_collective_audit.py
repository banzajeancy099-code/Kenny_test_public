#!/usr/bin/env python3
"""Genoa 2023/24 collective audit with gated KPE historical features.
Descriptive only: no model fit, database write, or deployment.
"""
import csv, json, hashlib
from collections import Counter
from datetime import date
from pathlib import Path

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
RAW_DIR = Path("artifacts/input/kpe")
BRIDGE_DIR = Path("artifacts/input/bridge")
RAW_CSV = RAW_DIR / "player_match_metrics.csv"
RAW_SUMMARY = RAW_DIR / "collection_summary.json"
BRIDGE_CSV = BRIDGE_DIR / "kte_genoa_kpe_match_bridge.csv"
COMPACT_CSV = BRIDGE_DIR / "kte_genoa_kte_compact_candidate.csv"
BRIDGE_AUDIT = BRIDGE_DIR / "kte_genoa_kpe_bridge_audit.json"
COMPACT_AUDIT = BRIDGE_DIR / "kte_genoa_kte_compact_candidate_audit.json"
OUT = Path("artifacts/kte_genoa_2023_24_collective_audit")
MIN_COVERAGE = 0.90
PHASES = [(0.00,0.10,"0–<10%"),(0.10,0.25,"10–<25%"),(0.25,0.50,"25–<50%"),
          (0.50,0.65,"50–<65%"),(0.65,0.90,"65–<90%"),(0.90,1.01,"90–100%")]
KPE_FEATURES = [
    "kpe_genoa_season_goals_per90",
    "kpe_genoa_season_assists_per90",
    "kpe_genoa_season_passes_completed_per90",
    "kpe_genoa_season_tackles_won_per90",
    "kpe_genoa_season_clearances_per90",
    "kpe_genoa_recent5_goals_per90",
    "kpe_genoa_recent5_tackles_won_per90",
]
FORBIDDEN = ("odds","cote","bookmaker","h2h","head_to_head")

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def number(value):
    if value is None or value == "":
        return None
    return float(value)

def phase_for(match_no,total):
    progress=(match_no-1)/total
    for i,(lo,hi,label) in enumerate(PHASES,1):
        if lo <= progress < hi:
            return i,label
    return 6,PHASES[-1][2]

def write_csv(path,rows):
    if not rows:
        path.write_text("",encoding="utf-8")
        return
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

def mean(values):
    vals=[float(v) for v in values if v is not None]
    return round(sum(vals)/len(vals),4) if vals else None

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    required=[SOURCE,RAW_CSV,RAW_SUMMARY,BRIDGE_CSV,COMPACT_CSV,BRIDGE_AUDIT,COMPACT_AUDIT]
    missing=[str(p) for p in required if not p.is_file()]
    if missing:
        raise SystemExit("Missing required input(s): "+", ".join(missing))

    raw=read_csv(SOURCE)
    if len(raw)!=38:
        raise SystemExit(f"Expected 38 Genoa Serie A fixtures, found {len(raw)}")
    raw.sort(key=lambda r:(r["date"],r["opponent"]))
    seen=set(); matches=[]
    for n,r in enumerate(raw,1):
        date.fromisoformat(r["date"])
        key=(r["date"],r["opponent"],r["venue"])
        if key in seen: raise SystemExit(f"Duplicate fixture: {key}")
        seen.add(key)
        gf=int(r["genoa_goals_for"]); ga=int(r["genoa_goals_against"])
        expected_gf=int(r["home_goals"] if r["venue"]=="home" else r["away_goals"])
        expected_ga=int(r["away_goals"] if r["venue"]=="home" else r["home_goals"])
        pts=3 if gf>ga else (1 if gf==ga else 0)
        result="W" if gf>ga else ("D" if gf==ga else "L")
        if (gf,ga)!=(expected_gf,expected_ga) or int(r["points"])!=pts or r["result"]!=result:
            raise SystemExit(f"Score/result/points consistency failure: {key}")
        phase,phase_name=phase_for(n,len(raw))
        matches.append({"match_no":n,"date":r["date"],"opponent":r["opponent"],"venue":r["venue"],
          "home_team":r["home_team"],"away_team":r["away_team"],"goals_for":gf,"goals_against":ga,
          "goal_difference":gf-ga,"points":pts,"result":result,"clean_sheet":int(ga==0),
          "failed_to_score":int(gf==0),"phase":phase,"phase_name":phase_name,"source":r["source"]})

    raw_summary=read_json(RAW_SUMMARY)
    bridge_audit=read_json(BRIDGE_AUDIT)
    compact_audit=read_json(COMPACT_AUDIT)
    player_rows=read_csv(RAW_CSV)
    bridge=read_csv(BRIDGE_CSV)
    compact=read_csv(COMPACT_CSV)

    raw_event_ids={r["event_id"] for r in player_rows}
    bridge_by_date={r["kickoff_utc"][:10]:r for r in bridge}
    compact_by_id={r["event_id"]:r for r in compact}
    if len(bridge)!=38 or len(bridge_by_date)!=38:
        raise SystemExit("KPE bridge must contain 38 unique dated Genoa fixtures")
    if raw_summary.get("matches_found")!=38 or raw_summary.get("player_match_rows")!=858:
        raise SystemExit("Bzzoiro raw capture summary does not match the audited 38-match/858-row baseline")
    if len(player_rows)!=858 or len({r["player_id"] for r in player_rows})!=41:
        raise SystemExit("Bzzoiro player-match raw rows/player identity check failed")
    if len(raw_event_ids)!=38:
        raise SystemExit("Expected 38 distinct event IDs in the KPE player archive")
    if bridge_audit.get("event_id_exact_match") is not True or bridge_audit.get("home_away_identity_match") is not True:
        raise SystemExit("KPE bridge event or home/away identity audit did not pass")
    if bridge_audit.get("overlap_metric_comparisons")!=504 or bridge_audit.get("overlap_mismatches")!=0:
        raise SystemExit("KPE overlap comparison audit did not pass")
    if compact_audit.get("exact_event_join") is not True or compact_audit.get("home_away_identity_checked") is not True:
        raise SystemExit("Compact KPE candidate event join audit did not pass")
    if compact_audit.get("imputation") is not False or compact_audit.get("partial_values_preserved_as_null") is not True:
        raise SystemExit("KPE null-preservation/no-imputation audit did not pass")
    if compact_audit.get("odds_used") or compact_audit.get("h2h_used"):
        raise SystemExit("Forbidden odds/H2H usage detected in KPE candidate audit")

    # Bind the match log to the bridge and candidate matrix using date, event ID and venue identity.
    kpe_by_date={}
    for r in matches:
        b=bridge_by_date.get(r["date"])
        if not b: raise SystemExit(f"No KPE bridge row for {r['date']}")
        event_id=b["event_id"]
        c=compact_by_id.get(event_id)
        if not c: raise SystemExit(f"No exact event_id candidate row for {event_id}")
        aliases = {"Napoli":"SSC Napoli","Roma":"AS Roma","Milan":"AC Milan","Verona":"Hellas Verona"}
        if c["home_team_name"]!=aliases.get(r["home_team"],r["home_team"]) or c["away_team_name"]!=aliases.get(r["away_team"],r["away_team"]):
            raise SystemExit(f"Home/away identity mismatch on {r['date']}")
        if b["genoa_side"]!=r["venue"]:
            raise SystemExit(f"Genoa venue mismatch on {r['date']}")
        kpe_by_date[r["date"]]=c

    coverage=[]
    eligible=[]
    for feature in KPE_FEATURES:
        present=sum(1 for r in matches if number(kpe_by_date[r["date"]].get(feature)) is not None)
        rate=present/len(matches)
        audit_rate=compact_audit.get("feature_coverage",{}).get(feature,{}).get("coverage_rate")
        passed=rate>=MIN_COVERAGE and audit_rate is not None and abs(float(audit_rate)-rate)<0.0001
        coverage.append({"feature":feature,"observed_matches":present,"total_matches":38,
          "coverage_rate":round(rate,4),"minimum_required":MIN_COVERAGE,
          "coverage_audit_rate":audit_rate,"coverage_gate":"PASS" if passed else "FAIL",
          "temporal_3h_status":"NOT_CERTIFIED"})
        if passed: eligible.append(feature)
    if len(eligible)!=len(KPE_FEATURES):
        raise SystemExit("At least one selected KPE feature failed the coverage gate")

    # Integrate only gated KPE fields; blanks remain null. Values are historical snapshots before the target fixture.
    for r in matches:
        c=kpe_by_date[r["date"]]
        b=bridge_by_date[r["date"]]
        r["event_id"]=b["event_id"]
        r["kpe_prior_match_count"]=b["genoa_prior_match_count"]
        for feature in eligible:
            r[feature]=c.get(feature) or ""
        r["kpe_feature_status"]="CANDIDATE_PREMATCH_HISTORY_NOT_3H_CERTIFIED"

    phase_rows=[]
    for phase,(_,__,phase_name) in enumerate(PHASES,1):
        group=[r for r in matches if r["phase"]==phase]
        if not group: continue
        n=len(group); gf=sum(x["goals_for"] for x in group); ga=sum(x["goals_against"] for x in group)
        pts=sum(x["points"] for x in group); wins=sum(x["result"]=="W" for x in group)
        draws=sum(x["result"]=="D" for x in group); losses=sum(x["result"]=="L" for x in group)
        row={"phase":phase,"phase_name":phase_name,"match_from":group[0]["match_no"],
          "match_to":group[-1]["match_no"],"matches":n,"points":pts,"points_per_match":round(pts/n,3),
          "wins":wins,"draws":draws,"losses":losses,"win_rate":round(wins/n,3),
          "goals_for":gf,"goals_against":ga,"goal_difference":gf-ga,
          "goals_for_per_match":round(gf/n,3),"goals_against_per_match":round(ga/n,3),
          "clean_sheets":sum(x["clean_sheet"] for x in group),
          "failed_to_score":sum(x["failed_to_score"] for x in group)}
        for feature in eligible:
            row[feature+"_mean"]=mean([number(x[feature]) for x in group])
            row[feature+"_coverage_matches"]=sum(number(x[feature]) is not None for x in group)
        phase_rows.append(row)

    n=len(matches); gf=sum(x["goals_for"] for x in matches); ga=sum(x["goals_against"] for x in matches)
    pts=sum(x["points"] for x in matches); wins=sum(x["result"]=="W" for x in matches)
    draws=sum(x["result"]=="D" for x in matches); losses=sum(x["result"]=="L" for x in matches)
    home=[x for x in matches if x["venue"]=="home"]; away=[x for x in matches if x["venue"]=="away"]
    def venue_summary(rows):
        k=len(rows)
        return {"matches":k,"points":sum(x["points"] for x in rows),
          "points_per_match":round(sum(x["points"] for x in rows)/k,3),
          "goals_for":sum(x["goals_for"] for x in rows),"goals_against":sum(x["goals_against"] for x in rows),
          "wins":sum(x["result"]=="W" for x in rows),"draws":sum(x["result"]=="D" for x in rows),
          "losses":sum(x["result"]=="L" for x in rows)}
    summary={"status":"GENOA_DESCRIPTIVE_COLLECTIVE_AND_KPE_CANDIDATE_AUDIT_NOT_TRAINING",
      "club":"Genoa","team_id":59,"competition":"Italy Serie A","league_id":4,"season":"2023/24",
      "matches":n,"home_matches":len(home),"away_matches":len(away),
      "record":{"wins":wins,"draws":draws,"losses":losses,"points":pts,"points_per_match":round(pts/n,3)},
      "attack":{"goals_for":gf,"goals_for_per_match":round(gf/n,3),"failed_to_score":sum(x["failed_to_score"] for x in matches)},
      "defense":{"goals_against":ga,"goals_against_per_match":round(ga/n,3),
        "goal_difference":gf-ga,"clean_sheets":sum(x["clean_sheet"] for x in matches)},
      "efficiency":{"win_rate":round(wins/n,3),"points_per_match":round(pts/n,3),
        "goals_for_per_match":round(gf/n,3),"shots_conversion":"NOT_COMPUTABLE_NO_VERIFIED_SHOT_DENOMINATOR"},
      "venue":{"home":venue_summary(home),"away":venue_summary(away)},
      "phase_definition":"six bands by chronological fixture index; match 1 has progress 0/38",
      "phases":phase_rows,
      "kpe_integration":{"status":"CANDIDATE_FEATURES_INTEGRATED_DESCRIPTIVELY",
        "features_integrated":eligible,"features_passing_coverage_gate":len(eligible),
        "minimum_coverage":MIN_COVERAGE,"feature_coverage":coverage,
        "source_run_id":bridge_audit.get("source_run_id"),
        "overlap_comparisons":bridge_audit.get("overlap_metric_comparisons"),
        "overlap_exact_matches":bridge_audit.get("exact_overlap_values"),
        "overlap_match_rate":bridge_audit.get("overlap_value_match_rate"),
        "temporal_3h_certification":"NOT_CERTIFIED",
        "training_eligibility":"EXCLUDED_UNTIL_INDEPENDENT_PREKICKOFF_AVAILABILITY_EVIDENCE",
        "null_policy":"Preserve nulls; no imputation; first fixture has no prior KPE history."},
      "integrity":{"chronological":True,"unique_fixtures":len(seen)==38,
        "score_points_consistency":"PASS","raw_player_rows":len(player_rows),
        "distinct_players":len({r["player_id"] for r in player_rows}),
        "distinct_event_ids":len(raw_event_ids),"bridge_exact_event_join":True,
        "home_away_identity":"PASS","kpe_overlap_exact_matches":bridge_audit.get("exact_overlap_values"),
        "kpe_overlap_mismatches":bridge_audit.get("overlap_mismatches"),
        "odds_used":False,"h2h_used":False,"friendlies_included":False,
        "neon_writes":False,"model_training":False,"deployment":False},
      "limitations":["KPE features are retrospective pre-target snapshots, not independently certified as available at least three hours before kickoff.",
        "First fixture has no prior Genoa match history and KPE candidate values remain null.",
        "Shot conversion is not calculated because a verified shot denominator was not included in the selected compact feature set.",
        "Phase comparisons are descriptive and not adjusted for opponent strength.",
        "This is one club and 38 fixtures; it is not sufficient to train a robust general KTE model."]}
    write_csv(OUT/"genoa_38_matches_chronological.csv",matches)
    write_csv(OUT/"genoa_collective_by_phase.csv",phase_rows)
    write_csv(OUT/"genoa_kpe_feature_coverage.csv",coverage)
    (OUT/"audit_report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md=["# Genoa 2023/24 — audit collectif chronologique + intégration KPE candidate","",
      "**Statut : GENOA_DESCRIPTIVE_COLLECTIVE_AND_KPE_CANDIDATE_AUDIT_NOT_TRAINING**","",
      f"- Matchs reconstitués : {n}/38 ; domicile : {len(home)} ; extérieur : {len(away)}",
      f"- Bilan : {wins} V, {draws} N, {losses} D ; {pts} points ({pts/n:.3f}/match)",
      f"- Attaque : {gf} buts ({gf/n:.3f}/match), {summary['attack']['failed_to_score']} match(s) sans marquer",
      f"- Défense : {ga} buts encaissés ({ga/n:.3f}/match), {summary['defense']['clean_sheets']} clean sheets",
      f"- Différence de buts : {gf-ga:+d}",
      f"- KPE : {len(eligible)}/{len(KPE_FEATURES)} variables retenues, chacune avec au moins {MIN_COVERAGE:.0%} de couverture et les contrôles de jointure/recoupement réussis.",
      "- Attention : variables candidates descriptives; disponibilité indépendante à T-3h non certifiée; exclusion de l'entraînement.","",
      "## Évolution par phase","",
      "| Phase | Matchs | Points | Pts/match | V-N-D | BP | BC | Diff. | Clean sheets |",
      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in phase_rows:
        md.append(f"| {p['phase_name']} | {p['matches']} | {p['points']} | {p['points_per_match']:.3f} | {p['wins']}-{p['draws']}-{p['losses']} | {p['goals_for']} | {p['goals_against']} | {p['goal_difference']:+d} | {p['clean_sheets']} |")
    md += ["","## Variables KPE intégrées (candidates)","",
      "| Variable | Matchs couverts | Couverture | T-3h |",
      "|---|---:|---:|---|"]
    for c in coverage:
        md.append(f"| {c['feature']} | {c['observed_matches']}/38 | {c['coverage_rate']:.1%} | Non certifié |")
    md += ["","## Contrôles","",
      "- Archive Bzzoiro : 38 matchs, 858 lignes joueur-match, 41 joueurs distincts.",
      "- Pont KPE : jointure exacte par event_id, domicile/extérieur contrôlé; 504/504 comparaisons communes exactes.",
      "- Les KPE sont des snapshots construits à partir de matchs antérieurs; le match cible n'est pas utilisé.",
      "- Les valeurs absentes restent nulles; aucune imputation.",
      "- Pas de cotes, H2H, amicaux, écriture Neon, entraînement ni déploiement.",
      "- Les résultats de match sont des labels rétrospectifs, jamais des prédicteurs du même match.","",
      "## Décision","",
      "**Intégration descriptive acceptée pour les sept variables candidates; certification pré-match T-3h et autorisation d'entraînement refusées en attente de preuves temporelles indépendantes.**",
      ""]
    (OUT/"audit_report.md").write_text("\n".join(md),encoding="utf-8")
    print(json.dumps({"status":summary["status"],"matches":n,"record":summary["record"],
      "attack":summary["attack"],"defense":summary["defense"],"kpe_integration":summary["kpe_integration"],
      "outputs":str(OUT)},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
