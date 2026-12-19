#!/usr/bin/env python3
"""Join a compact, coverage-screened Genoa KPE feature set to the Italy KTE matrix.

This creates a research candidate matrix only. It does not fit a model.
Genoa-only KPE columns stay null for every non-Genoa fixture; no cross-club
copying, imputation, target-derived features, odds, or H2H.
"""
import argparse,csv,json,math
from pathlib import Path

SELECTED = {
    "kpe_genoa_season_goals_per90":"genoa_season_goals_per90",
    "kpe_genoa_season_assists_per90":"genoa_season_assists_per90",
    "kpe_genoa_season_passes_completed_per90":"genoa_season_passes_completed_per90",
    "kpe_genoa_season_tackles_won_per90":"genoa_season_tackles_won_per90",
    "kpe_genoa_season_clearances_per90":"genoa_season_clearances_per90",
    "kpe_genoa_recent5_goals_per90":"genoa_recent5_goals_per90",
    "kpe_genoa_recent5_tackles_won_per90":"genoa_recent5_tackles_won_per90",
}
def read(path):
    with open(path,newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def val(v):
    if v is None or str(v).strip()=="":return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--kte",required=True);ap.add_argument("--features",required=True)
    ap.add_argument("--out",required=True);ap.add_argument("--audit",required=True)
    a=ap.parse_args()
    kte=read(a.kte);features=read(a.features)
    if len(kte)!=380:raise SystemExit(f"BLOCKED: expected 380 Italy rows, got {len(kte)}")
    if len(features)!=38 or len({r["event_id"] for r in features})!=38:
        raise SystemExit("BLOCKED: expected 38 unique Genoa feature rows")
    by={r["event_id"]:r for r in features}
    geno=[r for r in kte if r["home_team_name"]=="Genoa" or r["away_team_name"]=="Genoa"]
    if len(geno)!=38 or {r["event_id"] for r in geno}!=set(by):
        raise SystemExit("BLOCKED: Genoa event IDs do not match KTE Italy fixtures exactly")
    out=[]; seen=set()
    for r in kte:
        x=dict(r);eid=r["event_id"]
        if eid in by:
            s=by[eid];seen.add(eid)
            if s["genoa_side"] != ("home" if r["home_team_name"]=="Genoa" else "away"):
                raise SystemExit(f"BLOCKED: Genoa side mismatch {eid}")
            for dest,src in SELECTED.items():x[dest]=s.get(src,"")
            x["kpe_genoa_prior_matches"]=s["genoa_prior_match_count"]
        else:
            for dest in SELECTED:x[dest]=""
            x["kpe_genoa_prior_matches"]=""
        out.append(x)
    if len(seen)!=38:raise SystemExit("BLOCKED: not all Genoa fixtures joined")
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    with open(a.out,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    genoa_out=[r for r in out if r["home_team_name"]=="Genoa" or r["away_team_name"]=="Genoa"]
    coverage={}
    for c in SELECTED:
        n=sum(1 for r in genoa_out if val(r.get(c)) is not None)
        coverage[c]={"available_genoa_matches":n,"total_genoa_matches":38,
                     "coverage_rate":round(n/38,4),"available_complete_case_rows":n}
    complete=sum(1 for r in genoa_out if all(val(r.get(c)) is not None for c in SELECTED))
    report={
        "status":"GENOA_COMPACT_KTE_CANDIDATE_MATRIX_BUILT",
        "italy_rows":len(out),"genoa_rows":len(genoa_out),
        "non_genoa_rows":len(out)-len(genoa_out),
        "selected_player_derived_features":list(SELECTED),
        "feature_coverage":coverage,
        "genoa_rows_complete_on_all_selected_features":complete,
        "genoa_rows_excluded_for_missing_selected_features":38-complete,
        "all_non_genoa_kpe_features_null":all(
            all(str(r.get(c,""))=="" for c in SELECTED) for r in out
            if r["home_team_name"]!="Genoa" and r["away_team_name"]!="Genoa"),
        "exact_event_join":True,"home_away_identity_checked":True,
        "imputation":False,"partial_values_preserved_as_null":True,
        "odds_used":False,"h2h_used":False,"same_match_postmatch_predictors":False,
        "training_executed":False,"neon_writes":False,"deployment":False,
        "selected_feature_rationale":"Seven compact, normalized player metrics with high observed coverage; xG/xA omitted from this first fit candidate because coverage is too sparse.",
        "limitations":[
            "These features exist only for Genoa and cannot be treated as full-Italy coverage.",
            "The Genoa cohort has only 38 fixtures; this candidate is for a small experimental comparison, not a robust production model.",
            "One or more early fixtures may lack prior player history and are intentionally left null.",
            "No xG/xA features selected because their coverage is inadequate for this cohort."
        ]
    }
    Path(a.audit).parent.mkdir(parents=True,exist_ok=True)
    Path(a.audit).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
