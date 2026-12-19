#!/usr/bin/env python3
"""Build Genoa-only prior-five KPE sidecar and compare overlaps with KTE (v2.1).

Uses only Genoa Serie A fixtures from the archived KPE dataset. No API calls,
database writes, odds, H2H, or imputation. Calendar-date cutoff excludes same-day
matches because source data does not provide kickoff/whistle timestamps.
"""
import argparse, csv, io, json, math, zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

METRICS = {
    "minutes": "minutes",
    "goals": "goals",
    "assists": "assists",
    "shots": "shots",
    "shots_on_target": "shots_on_target",
    "key_passes": "key_passes",
    "passes_total": "passes_total",
    "passes_completed": "passes_completed",
    "duels_won": "duels_won",
    "tackles": "tackles",
    "tackles_won": "tackles_won",
    "interceptions": "interceptions",
    "clearances": "clearances",
    "ball_recoveries": "ball_recoveries",
    "big_chances_created": "big_chances_created",
    "big_chances_missed": "big_chances_missed",
    "xg": "xg",
    "xa": "xa",
}
KTE_MAP = {
    "minutes": "player_minutes_played_sum",
    "goals": "player_goals_sum",
    "assists": "player_goal_assist_sum",
    "shots": "player_total_shots_sum",
    "shots_on_target": "player_shots_on_target_sum",
    "key_passes": "player_key_pass_sum",
    "passes_total": "player_total_pass_sum",
    "duels_won": "player_duel_won_sum",
    "tackles": "player_total_tackle_sum",
    "interceptions": "player_interception_sum",
    "ball_recoveries": "player_ball_recovery_sum",
    "big_chances_created": "player_big_chance_created_sum",
    "big_chances_missed": "player_big_chance_missed_sum",
    "xg": "player_expected_goals_sum",
    "xa": "player_expected_assists_sum",
}
NEW_METRICS = ["passes_completed", "tackles_won", "clearances"]

def read_csv_text(s):
    return list(csv.DictReader(io.StringIO(s)))

def num(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def write_csv(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise SystemExit("BLOCKED: no rows to write")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--kte", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audit", required=True)
    args=ap.parse_args()

    archive_path=Path(args.archive)
    member="normalized/player_match_metrics_corrected.csv"
    if archive_path.is_dir():
        source_path=archive_path / member
        if not source_path.exists():
            raise SystemExit(f"BLOCKED: normalized KPE CSV missing at {source_path}")
        source_text=source_path.read_text(encoding="utf-8-sig")
    else:
        with zipfile.ZipFile(archive_path) as z:
            if member not in z.namelist():
                raise SystemExit("BLOCKED: normalized KPE CSV missing in archive")
            source_text=z.read(member).decode("utf-8-sig")
    source=read_csv_text(source_text)
    with open(args.kte, newline="", encoding="utf-8-sig") as f:
        kte=list(csv.DictReader(f))
    if not source or not kte:
        raise SystemExit("BLOCKED: empty input")

    geno_source=[r for r in source if r["home_team"]=="Genoa" or r["away_team"]=="Genoa"]
    source_events={r["event_id"] for r in geno_source}
    geno_kte=[r for r in kte if r["home_team_name"]=="Genoa" or r["away_team_name"]=="Genoa"]
    kte_events={r["event_id"] for r in geno_kte}
    if len(source_events)!=38 or len(geno_kte)!=38 or source_events!=kte_events:
        raise SystemExit(f"BLOCKED: Genoa event mapping mismatch source={len(source_events)} KTE={len(geno_kte)} shared={len(source_events & kte_events)}")

    by_event=defaultdict(list)
    meta={}
    for r in geno_source:
        by_event[r["event_id"]].append(r)
        meta[r["event_id"]]={"date":date.fromisoformat(r["date"][:10]),
          "home":r["home_team"],"away":r["away_team"],"status":r["status"]}
        if str(r["team_id"])!="59":
            raise SystemExit(f"BLOCKED: unexpected team_id in Genoa source event {r['event_id']}")
    for k in geno_kte:
        m=meta[k["event_id"]]
        if m["home"]!=k["home_team_name"] or m["away"]!=k["away_team_name"]:
            raise SystemExit(f"BLOCKED: home/away mismatch for {k['event_id']}")

    sidecar=[]
    comparisons=[]
    for k in sorted(geno_kte,key=lambda x:x["kickoff_utc"]):
        eid=k["event_id"]
        cutoff=date.fromisoformat(k["kickoff_utc"][:10])
        prior=[pid for pid,m in meta.items()
          if m["date"]<cutoff and m["status"].lower() in ("finished","ft","ended")]
        prior.sort(key=lambda pid:(meta[pid]["date"],pid))
        prior=prior[-5:]
        player_rows=[r for pid in prior for r in by_event[pid]]
        side="home" if k["home_team_name"]=="Genoa" else "away"
        row={"event_id":eid,"kickoff_utc":k["kickoff_utc"],"genoa_side":side,
          "genoa_prior_match_count":len(prior),"genoa_prior_event_ids":";".join(prior),
          "lookback_rule":"last_up_to_5_Genoa_Serie_A_matches_on_strictly_earlier_calendar_dates",
          "source_run_id":"50544970909","kpe_player_rows":len(player_rows)}
        for metric,col in METRICS.items():
            vals=[num(r.get(col)) for r in player_rows]
            row[f"kpe_prior5_{metric}_sum"]="" if not vals or any(v is None for v in vals) else round(sum(vals),8)
        sidecar.append(row)

        comp={"event_id":eid,"genoa_side":side,"compared_metrics":0,"exact_matches":0,"mismatches":[],"unavailable":[]}
        for metric,kte_suffix in KTE_MAP.items():
            feature=f"{side}_prior5_{kte_suffix}"
            a=num(row[f"kpe_prior5_{metric}_sum"])
            b=num(k.get(feature))
            if a is None or b is None:
                comp["unavailable"].append(metric)
                continue
            comp["compared_metrics"]+=1
            if abs(a-b)<=1e-6:
                comp["exact_matches"]+=1
            else:
                comp["mismatches"].append({"metric":metric,"kpe":a,"kte":b,"difference":round(a-b,8)})
        comparisons.append(comp)

    write_csv(args.out,sidecar)
    total=sum(x["compared_metrics"] for x in comparisons)
    exact=sum(x["exact_matches"] for x in comparisons)
    mismatches=[{"event_id":x["event_id"],**m} for x in comparisons for m in x["mismatches"]]
    report={
      "status":"GENOA_SIDECAR_BUILT_AND_VALUE_COMPARISON_COMPLETE",
      "source_run_id":50544970909,"source_rows":len(source),"genoa_source_events":len(source_events),
      "kte_italy_rows":len(kte),"genoa_kte_fixtures":len(geno_kte),
      "event_id_exact_match":True,"home_away_identity_match":True,
      "sidecar_rows":len(sidecar),"prior_matches_are_genoa_only":True,
      "lookback":"up to five prior Genoa Serie A matches; strictly earlier calendar dates; same-day fixtures excluded",
      "overlap_metric_comparisons":total,"exact_overlap_values":exact,
      "overlap_value_match_rate":round(exact/total,6) if total else None,
      "overlap_mismatches":len(mismatches),"mismatch_examples":mismatches[:100],
      "new_player_level_metrics":NEW_METRICS,
      "nulls_preserved":True,"imputation":False,
      "odds_used":False,"h2h_used":False,"same_match_postmatch_features_used":False,
      "provider_api_calls":False,"neon_writes":False,
      "limitations":[
        "Only Genoa's 38 Serie A fixtures are covered by this KPE archive; other Italian clubs are not enriched by it.",
        "Calendar-date ordering is used; matches on the same date are excluded from one another's lookback.",
        "A missing metric in any player row leaves that aggregate null.",
        "The three new metrics are not available for non-Genoa fixtures and cannot be used in a full-Italy complete-case model without broader coverage."
      ]
    }
    Path(args.audit).parent.mkdir(parents=True,exist_ok=True)
    Path(args.audit).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
