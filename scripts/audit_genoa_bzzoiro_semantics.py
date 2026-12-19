#!/usr/bin/env python3
"""Independent, offline semantic consistency audit for the archived Genoa Bzzoiro capture.

This audit distinguishes:
- structural/schema checks,
- arithmetic and domain consistency checks,
- provider-definition certification (which cannot be inferred from field names).
It never calls an API, writes a database, or trains a model.
"""
from __future__ import annotations
import argparse, csv, json, math, zipfile
from collections import Counter, defaultdict
from pathlib import Path

TEAM_ID = 59
LEAGUE_ID = 4
EXPECTED_MATCHES = 38
EXPECTED_ROWS = 858
EXPECTED_ZERO_MINUTES = 280
FIELD_MAP = {
    "minutes":"minutes_played", "rating":"rating", "goals":"goals",
    "assists":"goal_assist", "xg":"expected_goals", "xa":"expected_assists",
    "shots":"total_shots", "shots_on_target":"shots_on_target",
    "key_passes":"key_pass", "passes_total":"total_pass",
    "passes_completed":"accurate_pass", "duels_won":"duel_won",
    "duels_lost":"duel_lost", "aerial_duels_won":"aerial_won",
    "aerial_duels_lost":"aerial_lost", "tackles":"total_tackle",
    "tackles_won":"won_tackle", "interceptions":"interception",
    "blocked_scoring_attempt":"blocked_scoring_attempt",
    "outfielder_blocks":"outfielder_block", "fouls_committed":"fouls",
    "fouls_drawn":"was_fouled", "yellow_cards":"yellow_card",
    "red_cards":"red_card", "big_chances_created":"big_chance_created",
    "total_contests":"total_contest", "contests_won":"won_contest",
    "clearances":"total_clearance", "ball_recoveries":"ball_recovery",
    "dispossessed":"dispossessed", "possession_lost":"possession_lost",
    "offsides":"total_offside", "errors_lead_to_goal":"error_lead_to_a_goal",
}
NONNEGATIVE = set(FIELD_MAP) - {"rating"}
INTEGER = {
    "minutes","goals","assists","shots","shots_on_target","key_passes",
    "passes_total","passes_completed","duels_won","duels_lost",
    "aerial_duels_won","aerial_duels_lost","tackles","tackles_won",
    "interceptions","blocked_scoring_attempt","outfielder_blocks",
    "fouls_committed","fouls_drawn","yellow_cards","red_cards",
    "big_chances_created","total_contests","contests_won","clearances",
    "ball_recoveries","dispossessed","possession_lost","offsides",
    "errors_lead_to_goal",
}
def num(v):
    if v is None or isinstance(v,bool): return None
    try:
        result=float(v)
    except (TypeError,ValueError):
        return None
    return result if math.isfinite(result) else None

def same_source_value(raw, normalized):
    # CSV serializes numeric values as text and nulls as empty cells.
    if raw is None:
        return normalized in (None, "")
    if isinstance(raw, bool):
        return str(normalized).strip().lower() == str(raw).lower()
    if isinstance(raw, (int, float)):
        parsed=num(normalized)
        return parsed is not None and parsed == float(raw)
    return str(normalized) == str(raw)
def load(z,n): return json.loads(z.read(n))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",required=True)
    ap.add_argument("--normalized",required=True)
    ap.add_argument("--out",required=True)
    a=ap.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.archive) as z:
        raw_players=load(z,"bzzoiro_player_stats_raw.json")
        raw_lineups=load(z,"bzzoiro_lineups_raw.json")
        raw_matches=load(z,"bzzoiro_match_stats_shotmap_raw.json")
    with Path(a.normalized).open(encoding="utf-8-sig",newline="") as f:
        normalized=list(csv.DictReader(f))
    errors=[]; warnings=[]; checks={}
    def check(name,ok,detail):
        checks[name]={"passed":bool(ok),"detail":detail}
        if not ok: errors.append({"check":name,"detail":detail})
    ids=lambda packs:[str(x.get("event_id")) for x in packs]
    match_ids=ids(raw_players)
    check("three_archives_same_38_match_ids",
          len(match_ids)==38 and len(set(match_ids))==38 and set(match_ids)==set(ids(raw_lineups))==set(ids(raw_matches)),
          {"player_stats":len(match_ids),"lineups":len(raw_lineups),"match_stats":len(raw_matches)})
    lineup_map={str(x["event_id"]):x.get("payload") or {} for x in raw_lineups}
    raw_map={}
    for pack in raw_players:
        eid=str(pack["event_id"])
        if pack.get("league_id")!=LEAGUE_ID: errors.append({"check":"league_id","event_id":eid,"value":pack.get("league_id")})
        if str(pack.get("status","")).casefold() not in {"finished","ft","full time","full_time"}:
            errors.append({"check":"finished_match","event_id":eid,"value":pack.get("status")})
        payload=pack.get("payload") or {}
        for r in payload.get("player_stats") or []:
            if str(r.get("team_id"))==str(TEAM_ID):
                key=(eid,str(r.get("player_id")))
                if key in raw_map: errors.append({"check":"raw_duplicate_player_match","key":key})
                raw_map[key]=r
    normalized_map={}
    for r in normalized:
        key=(str(r.get("event_id")),str(r.get("player_id")))
        if key in normalized_map: errors.append({"check":"normalized_duplicate_player_match","key":key})
        normalized_map[key]=r
    check("858_rows_and_exact_raw_key_set",
          len(normalized)==EXPECTED_ROWS and set(normalized_map)==set(raw_map),
          {"normalized_rows":len(normalized),"raw_genoa_rows":len(raw_map),
           "missing_normalized":len(set(raw_map)-set(normalized_map)),
           "unexpected_normalized":len(set(normalized_map)-set(raw_map))})
    check("lineups_confirmed_all_matches",
          all(lineup_map.get(eid,{}).get("lineup_status")=="confirmed" for eid in match_ids),
          {"confirmed":sum(lineup_map.get(eid,{}).get("lineup_status")=="confirmed" for eid in match_ids)})
    identity_map={}
    for eid,payload in lineup_map.items():
        for side in ("home","away"):
            team=payload.get("lineups",{}).get(side,{})
            for kind in ("players","substitutes"):
                for p in team.get(kind,[]) or []:
                    if p.get("id") is not None:
                        identity_map[(eid,str(p["id"]))]=(p,kind=="players",team.get("team_id"))
    identity_mismatch=[]
    field_mismatch=[]
    domain_issues=[]
    missing_source_fields=Counter()
    coverage=Counter()
    zero=0; starters=0; unused=0; played=0
    for key,raw in raw_map.items():
        row=normalized_map.get(key)
        if row is None: continue
        ident=identity_map.get(key)
        if not ident:
            identity_mismatch.append({"key":key,"reason":"not_in_confirmed_lineup"})
        else:
            p,is_starter,tid=ident
            if str(row.get("player_name"))!=str(p.get("name")) or str(row.get("is_starter")).lower()!=str(is_starter).lower():
                identity_mismatch.append({"key":key,"row_name":row.get("player_name"),"lineup_name":p.get("name"),
                                          "row_starter":row.get("is_starter"),"lineup_starter":is_starter})
            if str(tid)!=str(TEAM_ID): identity_mismatch.append({"key":key,"lineup_team_id":tid})
        for dest,src in FIELD_MAP.items():
            if src not in raw: missing_source_fields[src]+=1
            rv=raw.get(src)
            if not same_source_value(rv, row.get(dest)):
                field_mismatch.append({"key":key,"normalized":dest,"source":src,"raw":rv,"normalized_value":row.get(dest)})
            if rv is not None: coverage[dest]+=1
            v=num(rv)
            if rv is not None and v is None:
                domain_issues.append({"key":key,"metric":dest,"value":rv,"reason":"not_finite_numeric"})
            elif v is not None and dest in NONNEGATIVE and v<0:
                domain_issues.append({"key":key,"metric":dest,"value":v,"reason":"negative"})
            elif v is not None and dest in INTEGER and not v.is_integer():
                domain_issues.append({"key":key,"metric":dest,"value":v,"reason":"non_integer_count"})
        mins=num(raw.get("minutes_played"))
        if mins is None or mins<0 or mins>130:
            domain_issues.append({"key":key,"metric":"minutes","value":raw.get("minutes_played"),"reason":"outside_0_130"})
        if mins==0:
            zero+=1
            if not ident or ident[1] is True: starters+=1
            else: unused+=1
        else: played+=1
        pairs=[
          ("shots_on_target","total_shots"),("passes_completed","total_pass"),
          ("tackles_won","total_tackle"),("won_contest","total_contest"),
          ("won_tackle","total_tackle"),
        ]
        for left,right in pairs:
            x,y=num(raw.get(left)),num(raw.get(right))
            if x is not None and y is not None and x>y:
                domain_issues.append({"key":key,"metric":left,"value":x,"reason":"greater_than_"+right,"other":y})
        for akey,bkey in (("duel_won","duel_lost"),("aerial_won","aerial_lost")):
            x,y=num(raw.get(akey)),num(raw.get(bkey))
            derived=row.get("duels_total" if akey=="duel_won" else "aerial_duels_total")
            expected=x+y if x is not None and y is not None else None
            got=num(derived)
            if (expected is None and derived not in (None,"")) or (expected is not None and got!=expected):
                field_mismatch.append({"key":key,"derived_metric":derived,"expected":expected})
    check("lineup_player_identity_and_starter_status",not identity_mismatch,identity_mismatch[:25])
    check("every_metric_is_exact_raw_field_copy",not field_mismatch,field_mismatch[:25])
    check("numeric_domain_and_basic_inequalities",not domain_issues,domain_issues[:30])
    check("zero_minute_substitutes_reconciled",zero==EXPECTED_ZERO_MINUTES and unused==EXPECTED_ZERO_MINUTES and starters==0,
          {"zero_minute":zero,"unused_substitutes":unused,"zero_minute_starters":starters,
           "positive_minute_rows":played})
    # Metric coverage is a measurement, not a completeness score. Provider nulls stay missing.
    coverage_report={m:{"non_null":coverage[m],"null":len(normalized)-coverage[m],
                        "coverage_pct":round(100*coverage[m]/len(normalized),2)} for m in FIELD_MAP}
    # Cross-source shotmap totals are deliberately not compared with player expected_goals:
    # the source/model definitions differ and must remain separate.
    shotmap_semantics={
      "player_expected_goals":"retained as player_stats.expected_goals",
      "shotmap_xg_measured":"separate shotmap sum where xg_estimated is false",
      "shotmap_xg_estimated":"separate shotmap sum where xg_estimated is true",
      "shotmap_xgot":"separate shotmap xgot sum",
      "cross_source_equality_test":"not performed; not semantically interchangeable"
    }
    provider_definitions={
      "status":"NOT_INDEPENDENTLY_DOCUMENTED",
      "explanation":"This archive contains API payloads, not the provider's authoritative metric glossary. Field-name and arithmetic checks cannot prove the provider's operational definitions, event attribution rules, or corrections policy.",
      "fields_requiring_provider_glossary":[
        "rating","expected_goals","expected_assists","total_pass","accurate_pass",
        "total_tackle","won_tackle","duel_won","duel_lost","aerial_won","aerial_lost",
        "blocked_scoring_attempt","outfielder_block","total_contest","won_contest",
        "ball_recovery","possession_lost","error_lead_to_a_goal"
      ]
    }
    report={
      "audit":"GENOA_BZZOIRO_SEMANTIC_CONSISTENCY_AUDIT",
      "team":"Genoa","team_id":TEAM_ID,"league_id":LEAGUE_ID,"season":"2023/24",
      "status":"STRUCTURAL_AND_INTERNAL_CONSISTENCY_PASSED_PROVIDER_GLOSSARY_PENDING" if not errors else "FAILED",
      "certification_scope":"schema, exact mapping, identity, lineup, domain and arithmetic consistency; not provider glossary certification",
      "counts":{"matches":len(match_ids),"raw_player_rows":len(raw_map),"normalized_rows":len(normalized),
                "players":len({k[1] for k in normalized_map}),"zero_minute":zero,
                "unused_substitutes":unused,"positive_minute_rows":played},
      "checks":checks,"errors":errors,"warnings":warnings,
      "metric_coverage":coverage_report,"missing_raw_field_occurrences":dict(missing_source_fields),
      "shotmap_semantics":shotmap_semantics,"provider_definitions":provider_definitions,
      "derived_metrics":{
        "duels_total":"duel_won + duel_lost, only when both source values are numeric",
        "aerial_duels_total":"aerial_won + aerial_lost, only when both source values are numeric"
      },
      "not_inferred":{"dribbles":"not present as player-level metric","tactical_roles":"not inferred from G/D/M/F"},
      "safety":{"odds":False,"h2h":False,"friendlies":False,"api_calls":False,
                "neon_writes":False,"training":False,"deployment":False,
                "missing_values_imputed":False,"decimal_rounding":False}
    }
    (out/"semantic_consistency_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":report["status"],"counts":report["counts"],
                      "failed_checks":[x for x,v in checks.items() if not v["passed"]],
                      "provider_definitions":provider_definitions["status"]},ensure_ascii=False,indent=2))
    if errors: raise SystemExit(2)
if __name__=="__main__": main()
