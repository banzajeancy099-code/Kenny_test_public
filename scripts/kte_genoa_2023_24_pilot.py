#!/usr/bin/env python3
"""Genoa 2023/24 KTE pilot: chronological reconstruction and descriptive audit only.
No model fitting, database writes, odds, H2H, or friendly matches.
"""
import argparse, csv, json, hashlib
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
PHASES = [(0, .10, "0–<10%"), (.10, .25, "10–<25%"),
          (.25, .50, "25–<50%"), (.50, .65, "50–<65%"),
          (.65, .90, "65–<90%"), (.90, 1.01, "90–100%")]
KPE_CANDIDATES = [
 "kpe_genoa_season_goals_per90", "kpe_genoa_season_assists_per90",
 "kpe_genoa_season_passes_completed_per90", "kpe_genoa_season_tackles_won_per90",
 "kpe_genoa_season_clearances_per90", "kpe_genoa_recent5_goals_per90",
 "kpe_genoa_recent5_tackles_won_per90"
]
REQUIRED = ["date","opponent","venue","home_team","away_team","home_goals",
 "away_goals","genoa_goals_for","genoa_goals_against","goal_difference","points","result"]

def phase_for(index, total):
    progress = (index - 1) / total
    for lo, hi, label in PHASES:
        if lo <= progress < hi:
            return label
    return PHASES[-1][2]

def read_matches(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("Match log is empty")
    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    for r in rows:
        r["date_obj"] = datetime.strptime(r["date"], "%Y-%m-%d").date()
        for c in ("home_goals","away_goals","genoa_goals_for","genoa_goals_against","goal_difference","points"):
            r[c] = int(r[c])
    rows.sort(key=lambda x: (x["date_obj"], x["opponent"]))
    if len(rows) != 38:
        raise ValueError(f"Expected 38 Serie A matches, found {len(rows)}")
    if len({(r["date"],r["opponent"]) for r in rows}) != 38:
        raise ValueError("Duplicate date/opponent match detected")
    if sum(r["venue"] == "home" for r in rows) != 19 or sum(r["venue"] == "away" for r in rows) != 19:
        raise ValueError("Expected 19 home and 19 away matches")
    for r in rows:
        gf, ga = r["genoa_goals_for"], r["genoa_goals_against"]
        expected_points = 3 if gf > ga else (1 if gf == ga else 0)
        expected_result = "W" if gf > ga else ("D" if gf == ga else "L")
        if (gf,ga,r["goal_difference"],r["points"],r["result"]) != (r["home_goals"] if r["venue"]=="home" else r["away_goals"],
            r["away_goals"] if r["venue"]=="home" else r["home_goals"], gf-ga, expected_points, expected_result):
            raise ValueError(f"Score/points/result inconsistency: {r['date']} vs {r['opponent']}")
    return rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input", default=str(SOURCE))
    ap.add_argument("--out", default="artifacts/kte_genoa_2023_24")
    args=ap.parse_args()
    src=Path(args.input); out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    rows=read_matches(src)
    cumulative={"played":0,"points":0,"gf":0,"ga":0,"wins":0,"draws":0,"losses":0,"clean_sheets":0}
    enriched=[]; phases=defaultdict(lambda: {"matches":0,"points":0,"gf":0,"ga":0,"wins":0,"draws":0,"losses":0,"clean_sheets":0,"home_matches":0,"away_matches":0})
    for i,r in enumerate(rows,1):
        phase=phase_for(i,len(rows))
        pre={f"pre_match_{k}":v for k,v in cumulative.items()}
        gf,ga=r["genoa_goals_for"],r["genoa_goals_against"]
        win,draw,loss=int(gf>ga),int(gf==ga),int(gf<ga)
        post={"played":1,"points":r["points"],"gf":gf,"ga":ga,"wins":win,"draws":draw,"losses":loss,"clean_sheets":int(ga==0)}
        p=dict(r); p.pop("date_obj")
        p.update({"matchday_chronological":i,"season_progress_pct":round((i-1)/38*100,2),"season_phase":phase,
                  **pre,"post_match_win":win,"post_match_draw":draw,"post_match_loss":loss,
                  "post_match_clean_sheet":int(ga==0),"post_match_goal_difference":gf-ga})
        # No KPE source table is checked into the repository; keep every KPE field explicitly missing.
        for col in KPE_CANDIDATES: p[col]=None
        enriched.append(p)
        b=phases[phase]; b["matches"]+=1
        for k in ("points","gf","ga","wins","draws","losses","clean_sheets"): b[k]+=post[k]
        b[r["venue"]+"_matches"]+=1
        for k,v in post.items(): cumulative[k]+=v
    with (out/"genoa_38_match_chronology.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(enriched[0].keys())); w.writeheader(); w.writerows(enriched)
    phase_rows=[]
    for label in [p[2] for p in PHASES]:
        b=phases[label]
        if not b["matches"]: continue
        n=b["matches"]
        phase_rows.append({"phase":label,**b,"points_per_match":round(b["points"]/n,3),
          "goals_for_per_match":round(b["gf"]/n,3),"goals_against_per_match":round(b["ga"]/n,3),
          "goal_difference_per_match":round((b["gf"]-b["ga"])/n,3),
          "win_rate":round(b["wins"]/n,3),"clean_sheet_rate":round(b["clean_sheets"]/n,3),
          "scoring_efficiency_proxy_goals_per_match":round(b["gf"]/n,3),
          "shot_conversion":"NOT_COMPUTABLE_NO_SHOT_DENOMINATOR"})
    with (out/"genoa_collective_by_phase.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(phase_rows[0].keys())); w.writeheader(); w.writerows(phase_rows)
    total=len(rows); wins=cumulative["wins"]; draws=cumulative["draws"]; losses=cumulative["losses"]
    report={"status":"DESCRIPTIVE_PILOT_NOT_TRAINING","club":"Genoa","league":"Italy Serie A",
      "season":"2023/24","matches":total,"home_matches":sum(r["venue"]=="home" for r in rows),
      "away_matches":sum(r["venue"]=="away" for r in rows),"first_match":rows[0]["date"],
      "last_match":rows[-1]["date"],"points":cumulative["points"],"wins":wins,"draws":draws,"losses":losses,
      "goals_for":cumulative["gf"],"goals_against":cumulative["ga"],"goal_difference":cumulative["gf"]-cumulative["ga"],
      "points_per_match":round(cumulative["points"]/total,3),"goals_for_per_match":round(cumulative["gf"]/total,3),
      "goals_against_per_match":round(cumulative["ga"]/total,3),"clean_sheets":cumulative["clean_sheets"],
      "kpe_integration":{"candidate_variables":KPE_CANDIDATES,"source_file_present":False,
        "integrated_variables":0,"status":"NOT_INTEGRATED_SOURCE_TABLE_NOT_AVAILABLE",
        "reason":"The repository has a narrative reference to seven candidate KPE fields, but no match-keyed KPE feature table was found. Do not infer values from prose."},
      "integrity":{"chronological":True,"score_points_consistency":True,"duplicate_matches":0,
        "odds_used":False,"h2h_used":False,"friendlies_included":False,
        "post_match_fields_used_as_pre_match_predictors":False,"model_training":False,
        "database_writes":False,"neon_writes":False,"deployment":False},
      "limitations":["Shot conversion cannot be computed without a verified shots denominator.",
        "Defensive indicators are goals-against and clean sheets only; tackles/blocks/interceptions require certified source coverage.",
        "KPE player metrics are not integrated because a match-keyed source table is absent.",
        "Pre-match rolling aggregates are constructed only from prior match outcomes in this descriptive file; source timestamp certification is still required."]}
    report["source_sha256"]=hashlib.sha256(src.read_bytes()).hexdigest()
    (out/"audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md=["# Genoa 2023/24 — KTE pilot audit","",
      "**Status: DESCRIPTIVE_PILOT_NOT_TRAINING**","",
      f"- Matches: {total} (19 home, 19 away)",f"- Record: {wins} wins, {draws} draws, {losses} losses",
      f"- Points: {cumulative['points']} ({report['points_per_match']} per match)",
      f"- Goals: {cumulative['gf']} for, {cumulative['ga']} against (GD {cumulative['gf']-cumulative['ga']})",
      f"- Clean sheets: {cumulative['clean_sheets']}","- KPE variables integrated: 0/7 (source table absent)",
      "- KTE fitting: not run; Neon writes: none; deployment: none","",
      "## Phase breakdown","",
      "| Phase | Matches | Points | GF | GA | GD/match | Pts/match | Clean sheets |",
      "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for x in phase_rows: md.append(f"| {x['phase']} | {x['matches']} | {x['points']} | {x['gf']} | {x['ga']} | {x['goal_difference_per_match']} | {x['points_per_match']} | {x['clean_sheets']} |")
    md += ["","## KPE integration","Seven candidate fields are documented in the historical notes, but no match-keyed feature table is present in the repository. They remain null and are not treated as zero.","",
      "## Limitations","- Goals against and clean sheets are the only defensive indicators calculated here.",
      "- Shot conversion is not computable without shots.","- The report is descriptive, not model training or temporal certification."]
    (out/"audit_report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
