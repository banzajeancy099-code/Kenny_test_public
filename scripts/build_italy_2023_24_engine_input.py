#!/usr/bin/env python3
"""Italy Serie A 2023/24 KTE adapter. Builds prior-match features only; never trains."""
import argparse,csv,hashlib,io,json,statistics,zipfile
from collections import defaultdict,deque
from itertools import groupby
from pathlib import Path

TEAM=("duels fouls passes tackles offsides clearances recoveries big_chances total_saves total_shots corner_kicks interceptions expected_goals accurate_passes ball_possession shots_on_target goalkeeper_saves final_third_entries red_cards yellow_cards").split()
PLAYER=("minutes_played goals goal_assist expected_goals expected_assists total_shots shots_on_target key_pass total_pass duel_won total_tackle interception ball_recovery big_chance_created big_chance_missed").split()
META=set("season season_id competition_id competition_kind event_id kickoff_utc round_number home_team_id home_team_name away_team_id away_team_name target_home_goals target_away_goals target_result target_over_2_5 phase_6 phase_6_name".split())

def num(v):
    try: return None if v is None or v=="" else float(v)
    except (TypeError,ValueError): return None

def phase(r):
    p=r/38
    return 1 if p<.10 else 2 if p<.25 else 3 if p<.50 else 4 if p<.65 else 5 if p<.90 else 6

def build(archive,outdir):
    outdir.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        bad=z.testzip()
        if bad: raise ValueError("corrupt_zip_member:"+bad)
        paths=sorted(n for n in z.namelist() if n.startswith("data/training/italy_serie_a/2023_24/events/") and n.endswith(".json"))
        events={}; fx=[]
        for n in paths:
            e=json.loads(z.read(n)); d=e.get("event_detail") or {}
            if str(d.get("season_id"))!="356" or str(d.get("league_id"))!="4": continue
            if str(d.get("status","")).lower() not in {"finished","ft","after extra time","after penalties"} or d.get("home_score") is None or d.get("away_score") is None:
                raise ValueError("invalid_finished_event:"+str(e.get("event_id")))
            eid=str(e["event_id"]); events[eid]=e
            fx.append(dict(event_id=eid,kickoff=d["event_date"],round=int(d["round_number"]),
                hid=str(d["home_team_id"]),hn=d["home_team"],aid=str(d["away_team_id"]),an=d["away_team"],
                hg=int(d["home_score"]),ag=int(d["away_score"])))
        if len(fx)!=380 or len(events)!=380 or len({x["event_id"] for x in fx})!=380: raise ValueError("expected_380_unique_events")
        clubs={x[k] for x in fx for k in ("hid","aid")}
        rounds={x["round"] for x in fx}
        if len(clubs)!=20 or rounds!=set(range(1,39)): raise ValueError("invalid_club_or_round_coverage")
        players=list(csv.DictReader(io.StringIO(z.read("data/training/italy_serie_a/curated_tables/player_match.csv").decode("utf-8-sig"))))
        players=[p for p in players if p.get("season_id")=="356" and p.get("league_id")=="4"]
    by_event=defaultdict(list)
    for p in players: by_event[(str(p["event_id"]),str(p["team_id"]))].append(p)
    fx.sort(key=lambda x:(x["kickoff"],int(x["event_id"])))
    th=defaultdict(lambda:deque(maxlen=5)); ph=defaultdict(lambda:deque(maxlen=5)); rows=[]
    names={1:"start_lt_10pct",2:"first_journees_10_25pct",3:"before_midpoint_25_50pct",4:"after_midpoint_50_65pct",5:"before_end_65_90pct",6:"end_90_100pct"}
    for kickoff,grp in groupby(fx,key=lambda x:x["kickoff"]):
        same=list(grp)
        for x in same:
            h,a=x["hg"],x["ag"]; p=phase(x["round"])
            r=dict(season="2023_24",season_id="356",competition_id="4",competition_kind="league",event_id=x["event_id"],kickoff_utc=kickoff,round_number=str(x["round"]),home_team_id=x["hid"],home_team_name=x["hn"],away_team_id=x["aid"],away_team_name=x["an"],target_home_goals=str(h),target_away_goals=str(a),target_result="H" if h>a else "A" if h<a else "D",target_over_2_5="1" if h+a>2 else "0",phase_6=str(p),phase_6_name=names[p])
            for side,tid in (("home",x["hid"]),("away",x["aid"])):
                hist=list(th[tid]); r[side+"_prior_matches"]=str(len(hist))
                for label,fn in (("prior_points_avg",lambda q:q["pts"]),("prior_goals_for_avg",lambda q:q["gf"]),("prior_goals_against_avg",lambda q:q["ga"]),("prior_goal_diff_avg",lambda q:q["gf"]-q["ga"])):
                    v=[fn(q) for q in hist]; r[side+"_"+label]=str(statistics.mean(v)) if v else ""
                r[side+"_prior_win_rate"]=str(sum(q["pts"]==3 for q in hist)/len(hist)) if hist else ""
                r[side+"_prior_draw_rate"]=str(sum(q["pts"]==1 for q in hist)/len(hist)) if hist else ""
                for m in TEAM:
                    v=[q["stats"].get(m) for q in hist if q["stats"].get(m) is not None]; r[f"{side}_prior5_{m}_avg"]=str(statistics.mean(v)) if v else ""
                histp=list(ph[tid]); r[side+"_prior5_player_rows"]=str(sum(q["rows"] for q in histp))
                mins=[q["mins"] for q in histp if q["mins"] is not None]; r[side+"_prior5_player_minutes_avg"]=str(statistics.mean(mins)) if mins else ""
                for m in PLAYER:
                    v=[q["metrics"].get(m) for q in histp if q["metrics"].get(m) is not None]; r[f"{side}_prior5_player_{m}_sum"]=str(sum(v)) if v else ""
            rows.append(r)
        for x in same:
            e=events[x["event_id"]]; stats=(e.get("team_match_stats") or {}).get("stats") or {}
            for side,tid,gf,ga in (("home",x["hid"],x["hg"],x["ag"]),("away",x["aid"],x["ag"],x["hg"])):
                pts=3 if gf>ga else 1 if gf==ga else 0
                raw=stats.get(side) or {}; clean={k:num(v.get("value") if isinstance(v,dict) else v) for k,v in raw.items()}
                th[tid].append(dict(pts=pts,gf=gf,ga=ga,stats=clean))
                plist=by_event[(x["event_id"],tid)]; sums={m:0.0 for m in PLAYER}; valid={m:False for m in PLAYER}; mins=[]
                for q in plist:
                    for m in PLAYER:
                        v=num(q.get(m))
                        if v is not None: sums[m]+=v; valid[m]=True
                    v=num(q.get("minutes_played"))
                    if v is not None: mins.append(v)
                ph[tid].append(dict(rows=len(plist),mins=statistics.mean(mins) if mins else None,metrics={m:sums[m] if valid[m] else None for m in PLAYER}))
    fields=list(dict.fromkeys(k for r in rows for k in r))
    bad=[c for c in fields if any(t in c.lower() for t in ("odds","cote","h2h","market","bookmaker","fee_eur"))]
    if bad: raise ValueError("forbidden_features:"+repr(bad))
    buf=io.StringIO(newline=""); w=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n"); w.writeheader(); w.writerows(rows)
    data=buf.getvalue().encode(); (outdir/"training_dataset_model.csv").write_bytes(data)
    features=[c for c in fields if c not in META]
    phase_counts={str(p):sum(r["phase_6"]==str(p) for r in rows) for p in range(1,7)}
    result_counts={k:sum(r["target_result"]==k for r in rows) for k in ("H","D","A")}
    nulls={c:sum(not str(r.get(c,"")).strip() for r in rows) for c in features}
    report=dict(status="EXPLORATORY_NOT_CERTIFIED",competition="Italy Serie A",season="2023/24",season_id="356",league_id="4",rows=len(rows),unique_event_ids=len({r["event_id"] for r in rows}),unique_clubs=len(clubs),rounds=len(rounds),columns=len(fields),candidate_feature_columns=len(features),phase_counts=phase_counts,target_result_counts=result_counts,target_over_2_5_counts={k:sum(r["target_over_2_5"]==k for r in rows) for k in ("0","1")},player_match_rows=len(players),player_event_coverage=len({p["event_id"] for p in players}),fixture_source="raw event_detail; corrupt fixtures_index.csv rejected",chronology="same-kickoff fixtures snapshotted before any result at that kickoff is appended",same_target_postmatch_stats_used=False,odds_used=False,h2h_used=False,temporal_h3_certified=False,imputation_applied=False,nulls_preserved=True,feature_sha256=hashlib.sha256(data).hexdigest(),null_counts=nulls,training_started=False,model_fit_performed=False,neon_written=False,deployment=False)
    (outdir/"training_dataset_summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    (outdir/"feature_evidence_registry.json").write_text(json.dumps(dict(schema_version=1,expected_features=features,evidence=[],status="EMPTY_PENDING_INDEPENDENT_H3_EVIDENCE"),ensure_ascii=False,indent=2)+"\n")
    return report

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--archive",required=True,type=Path); ap.add_argument("--out-dir",required=True,type=Path); a=ap.parse_args()
    print(json.dumps(build(a.archive,a.out_dir),ensure_ascii=False,indent=2))
