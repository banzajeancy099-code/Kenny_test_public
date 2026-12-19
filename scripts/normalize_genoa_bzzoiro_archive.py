#!/usr/bin/env python3
"""Offline, reproducible normalizer for archived Genoa 2023/24 Bzzoiro capture."""
import argparse, csv, json, zipfile
from pathlib import Path

TEAM_ID = 59
EXPECTED_MATCHES = 38
METRICS = {
    "minutes":"minutes_played",
    "rating":"rating",
    "bsd_rating":"bsd_rating",
    "goals":"goals","assists":"goal_assist",
    "xg":"expected_goals","xa":"expected_assists",
    "xgot":"expected_goals_on_target",
    "shots":"total_shots","shots_on_target":"shots_on_target",
    "key_passes":"key_pass",
    "passes_total":"total_pass","passes_completed":"accurate_pass",
    "long_balls_total":"total_long_balls","long_balls_completed":"accurate_long_balls",
    "crosses_total":"total_cross","crosses_completed":"accurate_cross",
    "duels_won":"duel_won","duels_lost":"duel_lost",
    "aerial_duels_won":"aerial_won","aerial_duels_lost":"aerial_lost",
    "tackles":"total_tackle","tackles_won":"won_tackle",
    "interceptions":"interception",
    "blocked_scoring_attempt":"blocked_scoring_attempt",
    "outfielder_blocks":"outfielder_block",
    "fouls_committed":"fouls","fouls_drawn":"was_fouled",
    "yellow_cards":"yellow_card","red_cards":"red_card",
    "big_chances_created":"big_chance_created",
    "big_chances_missed":"big_chance_missed",
    "total_contests":"total_contest","contests_won":"won_contest",
    "clearances":"total_clearance","ball_recoveries":"ball_recovery",
    "dispossessed":"dispossessed","possession_lost":"possession_lost",
    "offsides":"total_offside",
    "errors_lead_to_goal":"error_lead_to_a_goal",
    "errors_lead_to_shot":"error_lead_to_a_shot"
}
BSD_BREAKDOWN_FIELDS = (
    "baseline","passing","attacking","duels","defending",
    "goalkeeping","possession","discipline","team"
)
def read_json(z, name):
    return json.loads(z.read(name))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default="audit_output")
    args=ap.parse_args()
    out=Path(args.out); out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.input) as z:
        player_packs=read_json(z,"bzzoiro_player_stats_raw.json")
        lineup_packs=read_json(z,"bzzoiro_lineups_raw.json")
        match_packs=read_json(z,"bzzoiro_match_stats_shotmap_raw.json")
    assert len(player_packs)==len(lineup_packs)==len(match_packs)==EXPECTED_MATCHES
    lineups={str(x["event_id"]):x for x in lineup_packs}
    shot_totals={}; shot_count=0
    for pack in match_packs:
        eid=str(pack["event_id"])
        for shot in pack.get("payload",{}).get("shotmap") or []:
            if str(shot.get("sit","")).casefold()=="shootout" or shot.get("player_id") is None:
                continue
            shot_count+=1
            key=(eid,str(shot["player_id"]))
            values=shot_totals.setdefault(key,{"xg_measured":None,"xg_estimated":None,"shotmap_xgot":None})
            xg_dest=("xg_measured" if shot.get("xg_estimated") is False else
                     "xg_estimated" if shot.get("xg_estimated") is True else None)
            for source,dest in (("xg",xg_dest),("xgot","shotmap_xgot")):
                value=shot.get(source)
                if value is not None and dest:
                    values[dest]=(values[dest] or 0.0)+float(value)
    rows=[]; unmatched=[]
    for pack in player_packs:
        eid=str(pack["event_id"]); lineup=lineups[eid]["payload"]
        assert lineup.get("lineup_status")=="confirmed"
        identities={}
        for side in ("home","away"):
            team=lineup.get("lineups",{}).get(side,{})
            for kind in ("players","substitutes"):
                for player in team.get(kind,[]):
                    if player.get("id") is not None:
                        identities[str(player["id"])]={
                            **player,"team_id":team.get("team_id"),
                            "is_starter":kind=="players","lineup_side":side
                        }
        for raw in pack.get("payload",{}).get("player_stats",[]):
            if str(raw.get("team_id"))!=str(TEAM_ID):
                continue
            pid=str(raw["player_id"]) if raw.get("player_id") is not None else None
            identity=identities.get(pid)
            if not identity:
                unmatched.append({"event_id":eid,"player_id":pid,"reason":"not_found_in_confirmed_lineup"})
                continue
            row={k:pack.get(k) for k in ("event_id","date","league_id","status","home_team","away_team")}
            row.update({
                "player_id":int(pid),"player_name":identity.get("name"),"team_id":TEAM_ID,
                "position_code":identity.get("position"),"is_starter":identity["is_starter"],
                "lineup_status":lineup.get("lineup_status"),
                "participation_status":"played" if (raw.get("minutes_played") or 0)>0 else
                    "unused_substitute" if not identity["is_starter"] else "starter_zero_minutes"
            })
            for target,source in METRICS.items():
                row[target]=raw.get(source)
            breakdown=raw.get("bsd_rating_breakdown") or {}
            for component in BSD_BREAKDOWN_FIELDS:
                row["bsd_rating_"+component]=breakdown.get(component)
            row["duels_total"]=(raw.get("duel_won")+raw.get("duel_lost")) if isinstance(raw.get("duel_won"),(int,float)) and isinstance(raw.get("duel_lost"),(int,float)) else None
            row["aerial_duels_total"]=(raw.get("aerial_won")+raw.get("aerial_lost")) if isinstance(raw.get("aerial_won"),(int,float)) and isinstance(raw.get("aerial_lost"),(int,float)) else None
            row.update(shot_totals.get((eid,pid),{"xg_measured":None,"xg_estimated":None,"shotmap_xgot":None}))
            rows.append(row)
    keys=[(str(r["event_id"]),str(r["player_id"])) for r in rows]
    assert len(keys)==len(set(keys)), "Duplicate event/player keys"
    assert len(rows)==858, f"Expected 858 rows, got {len(rows)}"
    assert not unmatched, f"Unmatched player rows: {len(unmatched)}"
    assert all(r["player_name"] for r in rows)
    assert sum(r["minutes"]==0 for r in rows)==280
    assert sum(r["assists"] is not None for r in rows)==858
    assert sum(r["key_passes"] is not None for r in rows)==858
    assert sum(r["tackles"] is not None for r in rows)==858
    # Preserve source numeric precision: never cast ratings/xG/xA to int or round them.
    assert any(isinstance(r["xa"],float) and not r["xa"].is_integer() for r in rows if r["xa"] is not None)
    fields=list(rows[0].keys())
    with (out/"player_match_metrics_corrected.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    (out/"player_match_metrics_corrected.json").write_text(
        json.dumps(rows,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    role_audit={}
    for role in sorted({r["position_code"] or "UNKNOWN" for r in rows}):
        subset=[r for r in rows if (r["position_code"] or "UNKNOWN")==role]
        role_audit[role]={
            "rows":len(subset),"distinct_players":len({r["player_id"] for r in subset}),
            "positive_minutes":sum((r["minutes"] or 0)>0 for r in subset),
            "metric_non_null":{m:sum(r.get(m) is not None for r in subset) for m in METRICS}
        }
    coverage={m:sum(r.get(m) is not None for r in rows) for m in METRICS}
    report={
        "status":"SOURCE_APPROVED_FOR_EXPERIMENTAL_KPE_TRAINING","source_approval":{"provider":"Bzzoiro","status":"APPROVED_BY_PROJECT_OWNER_FOR_EXPERIMENTAL_KPE_TRAINING","scope":"Genoa Serie A 2023/24 archived player-match dataset"},"semantic_status":"PARTIALLY_RESOLVED_OFFICIAL_DOCS_AND_RAW_SCHEMA; PROVIDER_EVENT_RULES_PENDING","team":"Genoa","team_id":TEAM_ID,
        "league_id":4,"season":"2023/24","matches":len(player_packs),
        "confirmed_lineups":sum(x.get("payload",{}).get("lineup_status")=="confirmed" for x in lineup_packs),
        "player_match_rows":len(rows),"distinct_players":len({r["player_id"] for r in rows}),
        "unmatched_rows":len(unmatched),"zero_minute_rows":sum(r["minutes"]==0 for r in rows),
        "duplicate_keys":len(keys)-len(set(keys)),"shotmap_shots_excluding_shootouts":shot_count,
        "shotmap_player_match_pairs":len(shot_totals),"coverage":coverage,"coverage_by_position_code":role_audit,
        "decimal_preservation":"Original numeric int/float values retained; no integer coercion or rounding",
        "null_policy":"Provider nulls remain null; no missing values filled with zero",
        "definitions":{
            "duels_total":"duel_won + duel_lost when both numeric",
            "aerial_duels_total":"aerial_won + aerial_lost when both numeric",
            "xg":"player-stats expected_goals; distinct from shotmap xg_measured/xg_estimated",
            "dribbles":"Not present as player-level raw metrics; not inferred from contests",
            "blocks":"blocked_scoring_attempt and outfielder_block retained separately; never summed",
            "rating":"provider rating retained separately from bsd_rating",
            "bsd_rating":"provider BSD positional rating retained separately; breakdown components flattened without recomputation",
            "xgot":"expected_goals_on_target retained separately from player xg and shotmap xgot",
            "possession":"dispossessed and possession_lost retained as distinct provider counters",
            "errors":"error_lead_to_a_goal and error_lead_to_a_shot retained separately",
            "position_code":"Provider lineup category only (G/D/M/F), not a granular tactical role"
        },
        "unmatched_players":unmatched,"api_calls":False,"training":False,"neon_writes":False
    }
    (out/"normalization_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
