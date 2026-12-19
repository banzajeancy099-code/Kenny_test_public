from __future__ import annotations
import csv, json, os
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(os.environ.get("KPE_RAW_DIR","data/raw")).resolve()
OUT=Path(os.environ.get("KPE_AUDIT_OUT","data/audit")).resolve()
TEAM_ID=495

def load(name): return json.loads((ROOT/name).read_text(encoding="utf-8"))
def stats(r):
    a=r.get("statistics") or []
    return a[0] if a and isinstance(a[0],dict) else {}
def get(d,*ks):
    for k in ks:
        if not isinstance(d,dict): return None
        d=d.get(k)
    return d
def write_csv(name, rows):
    rows=list(rows)
    if not rows: return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    capture=load("collection_audit.json")
    fixtures=load("fixtures_genoa.json")
    all_rows=load("player_match_stats_raw.json")
    rows=[r for r in all_rows if r.get("source_team_id")==TEAM_ID]
    fids=[f.get("fixture_id") for f in fixtures]
    dup_fids=[k for k,v in Counter(fids).items() if v>1]
    by_fixture=defaultdict(set)
    names=defaultdict(Counter); name_ids=defaultdict(set); pos_by_id=defaultdict(Counter)
    identity=[]; minutes=[]; positions=[]; anomalies=[]
    metrics={
      "minutes":("games","minutes"),"rating":("games","rating"),
      "shots_total":("shots","total"),"shots_on":("shots","on"),
      "goals":("goals","total"),"assists":("goals","assists"),
      "passes_total":("passes","total"),"key_passes":("passes","key"),
      "pass_accuracy":("passes","accuracy"),"tackles_total":("tackles","total"),
      "blocks":("tackles","blocks"),"interceptions":("tackles","interceptions"),
      "duels_total":("duels","total"),"duels_won":("duels","won"),
      "dribbles_attempts":("dribbles","attempts"),"dribbles_success":("dribbles","success"),
      "dribbles_past":("dribbles","past"),"offsides":("offsides",),
      "yellow_cards":("cards","yellow"),"red_cards":("cards","red"),
      "fouls_drawn":("fouls","drawn"),"fouls_committed":("fouls","committed"),
    }
    vals=defaultdict(list)
    for r in rows:
        s=stats(r); g=s.get("games") or {}; pid=r.get("source_player_id"); name=r.get("player_name")
        by_fixture[r.get("source_fixture_id")].add(pid)
        if pid is not None: names[pid][name]+=1
        if name: name_ids[name].add(pid)
        pos=g.get("position")
        if pid is not None and pos is not None: pos_by_id[pid][pos]+=1
        m=g.get("minutes"); sub=g.get("substitute")
        minutes.append({"fixture_id":r.get("source_fixture_id"),"date":r.get("fixture_date"),"player_id":pid,"player_name":name,"minutes":m,"substitute":sub,"position_code":pos,"rating":g.get("rating"),"minutes_status":"NULL_UNUSED_BENCH" if m is None and sub is True else ("NULL_UNRESOLVED" if m is None else ("OUT_OF_RANGE" if not isinstance(m,(int,float)) or m<0 or m>130 else ("ZERO_MINUTES_REVIEW" if m==0 else "PRESENT")))})
        positions.append({"player_id":pid,"player_name":name,"fixture_id":r.get("source_fixture_id"),"position_code":pos,"position_group":{"G":"GK","D":"DEF","M":"MID","F":"FWD"}.get(pos,"UNKNOWN"),"substitute":sub,"minutes":m})
        for key,path in metrics.items():
            v=get(s,*path)
            if v is not None and key!="position_code":
                try: vals[key].append(float(v))
                except (ValueError,TypeError): anomalies.append({"fixture_id":r.get("source_fixture_id"),"player_id":pid,"metric":key,"value":str(v),"issue":"NON_NUMERIC"})
        for label,a,b in [("shots_on_le_shots_total",get(s,"shots","on"),get(s,"shots","total")),("duels_won_le_total",get(s,"duels","won"),get(s,"duels","total")),("dribbles_success_le_attempts",get(s,"dribbles","success"),get(s,"dribbles","attempts"))]:
            if a is not None and b is not None and float(a)>float(b):
                anomalies.append({"fixture_id":r.get("source_fixture_id"),"player_id":pid,"metric":label,"value":f"{a}>{b}","issue":"LOGICAL_CONTRADICTION"})
        for key,path in metrics.items():
            v=get(s,*path)
            if v is None: continue
            try: n=float(v)
            except (ValueError,TypeError): continue
            if key=="minutes" and not 0<=n<=130: anomalies.append({"fixture_id":r.get("source_fixture_id"),"player_id":pid,"metric":key,"value":v,"issue":"OUT_OF_RANGE"})
            if key in {"shots_total","shots_on","goals","assists","passes_total","key_passes","tackles_total","blocks","interceptions","duels_total","duels_won","dribbles_attempts","dribbles_success","dribbles_past","offsides","yellow_cards","red_cards"} and n<0:
                anomalies.append({"fixture_id":r.get("source_fixture_id"),"player_id":pid,"metric":key,"value":v,"issue":"NEGATIVE_COUNT"})
    for pid,c in names.items():
        identity.append({"player_id":pid,"observed_names":" | ".join(f"{n} ({v})" for n,v in c.items()),"name_variant_count":len(c),"row_count":sum(c.values()),"status":"REVIEW_NAME_VARIANTS" if len(c)>1 else "ID_STABLE"})
    duplicate_names=[{"player_name":n,"player_ids":" | ".join(map(str,ids)),"id_count":len(ids)} for n,ids in name_ids.items() if len(ids)>1]
    position_conflicts=[{"player_id":pid,"positions":" | ".join(f"{p}:{n}" for p,n in c.items()),"position_count":len(c)} for pid,c in pos_by_id.items() if len(c)>1]
    coverage=[]
    for key,path in metrics.items():
        vs=[get(stats(r),*path) for r in rows]; nn=sum(v is not None for v in vs)
        numeric=vals[key]
        coverage.append({"metric":key,"rows":len(vs),"nonnull":nn,"null":len(vs)-nn,"coverage_pct":round(100*nn/len(vs),2) if vs else 0,"min":min(numeric) if numeric else None,"max":max(numeric) if numeric else None})
    missing=sorted(set(fids)-set(by_fixture))
    null_min=sum(get(stats(r),"games","minutes") is None for r in rows)
    null_unused=sum(get(stats(r),"games","minutes") is None and get(stats(r),"games","substitute") is True for r in rows)
    total_min=sum(get(stats(r),"games","minutes") for r in rows if isinstance(get(stats(r),"games","minutes"),(int,float)))
    summary={
      "provider":"API-Football","team":"Genoa","team_id":TEAM_ID,"league_id":135,"season":2023,
      "capture_status":capture.get("status"),"fixtures":len(fixtures),"unique_fixture_ids":len(set(fids)),"duplicate_fixture_ids":dup_fids,"missing_fixture_player_blocks":missing,
      "raw_player_rows_both_teams":len(all_rows),"genoa_player_match_rows":len(rows),"distinct_player_ids":len(names),"null_player_ids":sum(r.get("source_player_id") is None for r in rows),
      "minutes":{"nonnull":len(rows)-null_min,"null":null_min,"null_marked_unused_substitute":null_unused,"null_unresolved":null_min-null_unused,"sum_nonnull_minutes":total_min,"nulls_never_imputed_to_zero":True},
      "identity":{"ids_with_multiple_names":sum(len(c)>1 for c in names.values()),"names_shared_by_multiple_ids":len(duplicate_names)},
      "positions":{"code_counts":dict(Counter(get(stats(r),"games","position") for r in rows)),"players_with_multiple_codes":len(position_conflicts),"mapping":{"G":"GK","D":"DEF","M":"MID","F":"FWD"}},
      "metric_anomaly_count":len(anomalies),"metric_coverage":coverage,
      "status":"AUDIT_REQUIRES_REVIEW" if (null_min or anomalies or dup_fids or missing or duplicate_names or position_conflicts) else "AUDIT_INITIAL_CHECKS_PASS_REQUIRES_EXTERNAL_VALIDATION",
      "limitations":["No independent player-ID crosswalk; IDs stable only within API-Football.","Position is broad per-match code, not tactical sub-role.","Null metrics are not zero.","No xG/xA fields in this endpoint schema.","No independent lineup/minute source joined yet.","Not a certification or player quality score.","Bzzoiro excluded; no odds, H2H, database writes or training."]
    }
    write_csv("player_identity_audit.csv",identity); write_csv("duplicate_name_ids.csv",duplicate_names)
    write_csv("minutes_audit.csv",minutes); write_csv("positions_audit.csv",positions)
    write_csv("position_conflicts.csv",position_conflicts); write_csv("metric_coverage.csv",coverage); write_csv("metric_anomalies.csv",anomalies)
    (OUT/"audit_report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()

# Audit policy: source nulls remain null; no training or database writes.

# Workflow trigger after artifact authentication correction.
