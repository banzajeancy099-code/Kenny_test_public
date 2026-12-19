#!/usr/bin/env python3
"""Experimental, quarantined KPE cohort calibration for Genoa 2023/24.

This is an unsupervised descriptive reference calibration, NOT supervised prediction.
It never uses provider ratings/BSD ratings as input features, odds, H2H, friendlies,
or imputation of missing source values.
"""
from __future__ import annotations
import argparse, csv, json, math, statistics
from collections import defaultdict
from pathlib import Path

GROUPS = {
    "G": {"label": "goalkeeper", "dimensions": {"distribution": ["passes_completed", "pass_completion_pct", "long_balls_completed"], "shot_stopping": ["saves", "save_pct", "goals_conceded", "shots_on_target_faced"]}},
    "D": {"label": "defender", "dimensions": {
        "defense": ["tackles", "tackles_won", "interceptions", "clearances", "blocked_scoring_attempt", "outfielder_blocks", "errors_lead_to_goal"],
        "duels": ["duels_won", "duel_win_pct", "aerial_duels_won", "aerial_duel_win_pct"],
        "passes": ["passes_completed", "pass_completion_pct", "long_balls_completed"],
        "recoveries": ["ball_recoveries"],
        "creation": ["key_passes", "assists", "xa", "big_chances_created", "crosses", "shot_assists"],
    }},
    "M": {"label": "midfielder", "dimensions": {
        "defense": ["tackles", "tackles_won", "interceptions", "errors_lead_to_goal"],
        "duels": ["duels_won", "duel_win_pct", "aerial_duels_won", "aerial_duel_win_pct"],
        "passes": ["passes_completed", "pass_completion_pct", "long_balls_completed"],
        "recoveries": ["ball_recoveries"],
        "creation": ["key_passes", "assists", "xa", "big_chances_created", "crosses", "shot_assists"],
    }},
    "F": {"label": "forward", "dimensions": {
        "duels": ["duels_won", "duel_win_pct", "aerial_duels_won", "aerial_duel_win_pct"],
        "recoveries": ["ball_recoveries"],
        "creation": ["assists", "key_passes", "xa", "big_chances_created", "shot_assists"],
        "finishing": ["goals", "shots", "shots_on_target", "xg", "xgot"],
    }},
}
LOWER_IS_BETTER = {"dispossessed", "possession_lost", "errors_lead_to_goal", "errors_lead_to_shot"}
COUNT_FIELDS = {
    "goals","shots","shots_on_target","xgot","assists","key_passes","big_chances_created","crosses","shot_assists",
    "passes_completed","passes_total","long_balls_completed","long_balls_total",
    "tackles","tackles_won","interceptions","clearances","blocked_scoring_attempt",
    "outfielder_blocks","ball_recoveries","duels_won","duels_total","aerial_duels_won",
    "aerial_duels_total","dispossessed","possession_lost","errors_lead_to_goal","errors_lead_to_shot"
}
RATE_FIELDS = {"xg","xa"}

def num(v):
    if v is None or str(v).strip() == "": return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError): return None

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def percentile(value, peers, lower=False):
    # Mid-rank empirical percentile; peers exclude the evaluated player.
    better=sum(v > value for v in peers) if lower else sum(v < value for v in peers)
    equal=sum(v == value for v in peers)
    return 100.0*(better + 0.5*equal)/len(peers)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",required=True)
    ap.add_argument("--out",required=True)
    args=ap.parse_args()
    rows=read_csv(args.input)
    if len(rows)!=858: raise ValueError(f"Expected 858 source rows, got {len(rows)}")
    if len({r["event_id"] for r in rows})!=38: raise ValueError("Expected 38 matches")
    if any(r.get("league_id")!="4" or r.get("team_id")!="59" for r in rows):
        raise ValueError("Unexpected competition/team")
    if any((r.get("status") or "").casefold()!="finished" for r in rows):
        raise ValueError("Non-finished event in source")
    if any((r.get("lineup_status") or "").casefold()!="confirmed" for r in rows):
        raise ValueError("Unconfirmed lineup")
    seen=set()
    grouped={}
    for r in rows:
        key=(str(r["player_id"]),str(r["event_id"]))
        if key in seen: raise ValueError(f"Duplicate player-match {key}")
        seen.add(key)
        pid=str(r["player_id"])
        g=(r.get("position_code") or "").upper()
        if g not in GROUPS: g="UNKNOWN"
        p=grouped.setdefault(pid,{"player_id":pid,"name":r.get("player_name",""),"position_group":"UNKNOWN","rows":[]})
        p["rows"].append(r)
        minutes=num(r.get("minutes")) or 0
        if minutes>0:
            p.setdefault("position_group_counts",{}).setdefault(g,0)
            p["position_group_counts"][g]+=1
            p.setdefault("position_group_minutes",{}).setdefault(g,0.0)
            p["position_group_minutes"][g]+=minutes
    players=[]
    for p in grouped.values():
        played=[r for r in p["rows"] if (num(r.get("minutes")) or 0)>0]
        mins=sum(num(r.get("minutes")) or 0 for r in played)
        # Resolve broad position from actual playing time, not unused-sub lineup
        # labels. Require a unique >=60% minutes majority; otherwise quarantine
        # the player from positional cohorts instead of guessing.
        pos_minutes=p.get("position_group_minutes",{})
        total_pos_minutes=sum(pos_minutes.values())
        ranked=sorted(pos_minutes.items(),key=lambda kv:(-kv[1],kv[0]))
        if ranked and (len(ranked)==1 or ranked[0][1]>ranked[1][1]) and total_pos_minutes>0 and ranked[0][1]/total_pos_minutes>=0.50:
            p["position_group"]=ranked[0][0]
        else:
            p["position_group"]="AMBIGUOUS"
        p["position_resolution_confidence_pct"]=round((ranked[0][1]/total_pos_minutes)*100,2) if ranked and total_pos_minutes else None
        p["position_resolution_method"]="STRICT_MINUTE_MAJORITY_50_PERCENT" if p["position_group"]!="AMBIGUOUS" else "AMBIGUOUS_MINUTE_DISTRIBUTION"
        if mins<=0:
            listed={str(r.get("position_code") or "").upper() for r in p["rows"] if str(r.get("position_code") or "").upper() in GROUPS}
            if len(listed)==1:
                p["position_group"]=next(iter(listed))
                p["position_resolution_method"]="CONFIRMED_LINEUP_LISTING_ONLY_NO_MINUTES"
                p["position_resolution_confidence_pct"]=None
        features={}
        coverage={}
        for metric in COUNT_FIELDS | RATE_FIELDS:
            observed=[num(r.get(metric)) for r in played]
            present=[v for v in observed if v is not None]
            coverage[metric]=len(present)/len(played) if played else 0.0
            if mins>0 and present and coverage[metric]>=0.5:
                # Sum event counters and rate metrics; normalize all to 90 minutes.
                features[metric]=sum(present)*90.0/mins
            else:
                features[metric]=None
        # Derived efficiencies retain their observed denominators; no imputation.
        for name, numerator, denominator in (
            ("pass_completion_pct", "passes_completed", "passes_total"),
            ("duel_win_pct", "duels_won", "duels_total"),
            ("aerial_duel_win_pct", "aerial_duels_won", "aerial_duels_total"),
        ):
            n_values=[num(r.get(numerator)) for r in played]
            d_values=[num(r.get(denominator)) for r in played]
            pairs=[(n,d) for n,d in zip(n_values,d_values) if n is not None and d is not None]
            features[name]=(100.0*sum(n for n,d in pairs)/sum(d for n,d in pairs)) if pairs and sum(d for n,d in pairs)>0 else None
            coverage[name]=len(pairs)/len(played) if played else 0.0
        players.append({**{k:p[k] for k in ("player_id","name","position_group")},
                        "matches":len(played),"minutes":round(mins,1),
                        "position_group_counts":p.get("position_group_counts",{}),
                        "position_group_minutes":{k:round(v,1) for k,v in p.get("position_group_minutes",{}).items()},
                        "position_resolution_confidence_pct":p.get("position_resolution_confidence_pct"),
                        "position_resolution_method":p.get("position_resolution_method"),
                        "features_per90":features,"coverage":coverage})
    group_members=defaultdict(list)
    for p in players:
        if p["position_group"] in GROUPS and p["minutes"]>0:
            group_members[p["position_group"]].append(p)
    # Leave-one-player-out percentiles avoid self-inclusion in each reference.
    player_results=[]
    for p in players:
        spec=GROUPS.get(p["position_group"],{"label":"unclassified","dimensions":{}})
        dimension_results={}
        for dim,metrics in spec["dimensions"].items():
            scored=[]
            metric_details={}
            for metric in metrics:
                val=p["features_per90"].get(metric)
                peers=[q["features_per90"].get(metric) for q in group_members[p["position_group"]]
                       if q["player_id"]!=p["player_id"] and q["features_per90"].get(metric) is not None]
                if val is None or len(peers)<4: continue
                score=percentile(val,peers,lower=metric in LOWER_IS_BETTER)
                scored.append(score)
                metric_details[metric]={"per90":round(val,4),"peer_count":len(peers),
                                        "percentile":round(score,2),"coverage_pct":round(100*p["coverage"][metric],1)}
            dimension_results[dim]={
                "score":round(statistics.mean(scored),2) if len(scored)>=(1 if dim=="recoveries" else 2) else None,
                "metrics_scored":len(scored),"metrics":metric_details,
                "minimum_metrics_required":1 if dim=="recoveries" else 2,
                "status":"EXPERIMENTAL_COHORT_REFERENCE_SINGLE_INDICATOR" if dim=="recoveries" and len(scored)==1 else ("EXPERIMENTAL_COHORT_REFERENCE" if len(scored)>=(1 if dim=="recoveries" else 2) else "INSUFFICIENT_COMPARABLE_METRICS")
            }
        valid=[d["score"] for d in dimension_results.values() if d["score"] is not None]
        player_results.append({
            "player_id":p["player_id"],"name":p["name"],"position_group":p["position_group"],
            "position_group_label":spec["label"],"matches":p["matches"],"minutes":p["minutes"],
            "dimension_scores":dimension_results,
            "experimental_index":round(statistics.mean(valid),2) if len(valid)>=2 else None,
            "scored_dimensions":len(valid),
            "status":"EXPERIMENTAL_NOT_CERTIFIED" if len(valid)>=2 else "INSUFFICIENT_DATA_OR_COHORT"
        })
    group_summary={}
    for code,members in group_members.items():
        group_summary[code]={"label":GROUPS[code]["label"],"players":len(members),
                             "minimum_peer_rule":"4 other players per metric",
                             "dimensions":list(GROUPS[code]["dimensions"])}
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    payload={
        "engine":"KPE experimental cohort calibration","version":"0.1.0",
        "status":"EXPERIMENTAL_QUARANTINED_NOT_CERTIFIED",
        "source_approval":{"provider":"Bzzoiro","status":"APPROVED_BY_PROJECT_OWNER_FOR_EXPERIMENTAL_KPE_TRAINING","semantic_certification":"PENDING_FOR_PROVIDER_EVENT_RULES_AND_HISTORICAL_MODEL_PROVENANCE"},
        "dataset":{"team":"Genoa","team_id":59,"competition":"Serie A","league_id":4,
                   "season":"2023/24","source_rows":len(rows),"matches":38,
                   "players":len(players),"positive_minute_players":sum(p["minutes"]>0 for p in players),
            "players_with_multiple_provider_position_groups":sum(len(p.get("position_group_counts",{}))>1 for p in grouped.values()),
            "players_with_ambiguous_position_group":sum(p["position_group"]=="AMBIGUOUS" for p in players),
                   "positive_minute_appearances":sum(1 for r in rows if (num(r.get("minutes")) or 0)>0),
                   "zero_minute_rows":sum(1 for r in rows if (num(r.get("minutes")) or 0)==0)},
        "method":{"type":"unsupervised_leave_one_player_out_empirical_percentile_calibration",
                  "unit":"per 90 minutes","position_resolution":"provider broad groups G/D/M/F only; dominant positive-minute position requires a unique strict majority >=50%; zero-minute roster labels are display-only and excluded from peer cohorts; ambiguous distributions remain excluded",
                  "minimum_peer_count":4,"minimum_metrics_per_dimension":2,
                  "single_indicator_dimension":"recoveries; shown with an explicit single-indicator warning",
                  "ratings_excluded":["rating","bsd_rating","bsd_rating_breakdown"],
                  "null_policy":"null values are omitted; no imputation",
                  "limitations":["Not supervised ML: no independent ground-truth target exists.",
                    "No tactical roles can be inferred from broad G/D/M/F labels.",
                    "Goalkeeper shot-stopping scores are unavailable because saves, shots faced and goals conceded are absent; distribution percentiles require at least five goalkeepers and are not produced by this single-team cohort.",
                    "Cohort is one team/one season; scores are internal exploratory comparisons only.",
                    "Recoveries is a single-indicator dimension and is less robust than multi-indicator dimensions.",
                    "Scores are relative percentiles, not absolute football grades or probabilities.",
                    "Small cohorts can make percentiles unstable.",
                    "Provider event semantics and source certification remain pending."],
                  "odds_used":False,"h2h_used":False,"friendlies_included":False,
                  "api_calls":False,"neon_writes":False,"production_model":False},
        "cohorts":group_summary,"players":player_results
    }
    (out/"kpe_experimental_training_report.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    with (out/"kpe_experimental_player_scores.csv").open("w",encoding="utf-8",newline="") as f:
        fields=["player_id","name","position_group","position_group_label","matches","minutes","experimental_index","scored_dimensions","status"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for p in player_results:
            w.writerow({k:p.get(k) for k in fields})
    print(json.dumps({"status":payload["status"],"players":len(players),
        "scored_players":sum(p["experimental_index"] is not None for p in player_results),
        "cohorts":group_summary,"report":"kpe_experimental_training_report.json"},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
