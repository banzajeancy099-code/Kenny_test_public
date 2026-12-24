#!/usr/bin/env python3
"""Build three-season descriptive KTE memory from the immutable Serie A results reference."""
# Triggered build: results-only retrospective memory; no predictive model fitting.
from __future__ import annotations
import argparse, hashlib, json, re, unicodedata
from collections import defaultdict
from pathlib import Path
from kenny.kte.seasonal_character_engine import build_season_character_memory

SEASONS = ("2023-24", "2024-25", "2025-26")
SEASON_LABEL = {"2023-24":"2023/24","2024-25":"2024/25","2025-26":"2025/26"}

def slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii","ignore").decode().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value

def phase_for_round(round_number: int) -> int:
    if 1 <= round_number <= 3: return 1
    if 4 <= round_number <= 9: return 2
    if 10 <= round_number <= 19: return 3
    if 20 <= round_number <= 24: return 4
    if 25 <= round_number <= 34: return 5
    if 35 <= round_number <= 38: return 6
    raise ValueError(f"round_out_of_range:{round_number}")

def convert_season(rows: list[dict], season: str) -> list[dict]:
    converted=[]
    for index, row in enumerate(rows, 1):
        if row.get("result_status") not in ("SOURCE_FT","RECOVERED_FROM_UPSTREAM_OPENFOOTBALL_TXT"):
            raise ValueError("unaccepted_result_status")
        round_match=re.search(r"(\\d+)", str(row.get("round","")))
        if not round_match: raise ValueError("round_number_missing")
        rnd=int(round_match.group(1))
        home, away = row["home_team"].strip(), row["away_team"].strip()
        date, time = row["date"], row.get("time") or "00:00"
        converted.append({
            "event_id": f"{season}:{rnd:02d}:{slug(home)}:{slug(away)}",
            "competition_id":"ITA_SERIE_A", "competition_kind":"league",
            "season":season.replace("-","/"), "kickoff_utc":f"{date}T{time}",
            "phase_6":phase_for_round(rnd),
            "home_team_id":slug(home), "home_team_name":home,
            "away_team_id":slug(away), "away_team_name":away,
            "target_home_goals":row["home_goals"], "target_away_goals":row["away_goals"],
        })
    return converted

def standings(memory: dict) -> list[dict]:
    rows=[]
    for club in memory["club_memories"]:
        p=club["season_profile"]
        rows.append({"club_id":club["club_id"],"club_name":club["club_name"],
                     "matches":p["matches"],"points":p["points"],
                     "goals_for":p["goals_for"],"goals_against":p["goals_against"],
                     "goal_difference":p["goal_difference"],
                     "points_per_match":p["points_per_match"],
                     "goals_for_per_match":p["goals_for_per_match"],
                     "goals_against_per_match":p["goals_against_per_match"]})
    rows.sort(key=lambda x:(-x["points"],-x["goal_difference"],-x["goals_for"],x["club_id"]))
    for pos,row in enumerate(rows,1): row["final_position"]=pos
    return rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    args=ap.parse_args()
    raw=args.input.read_bytes(); source=json.loads(raw)
    if source.get("dataset_kind")!="RESULTS_ONLY_REFERENCE_NOT_TRAINING_DATA":
        raise ValueError("unexpected_source_dataset_kind")
    if source.get("controls",{}).get("odds_included") or source.get("controls",{}).get("h2h_included"):
        raise ValueError("forbidden_input_fields_present")
    all_rows=source["matches"]
    memories=[]; season_rows={}; standings_by_season={}
    for season in SEASONS:
        selected=[r for r in all_rows if r.get("season")==season]
        converted=convert_season(selected,season)
        if len(converted)!=380: raise ValueError(f"{season}:expected_380_matches_got_{len(converted)}")
        if len({r["event_id"] for r in converted})!=380: raise ValueError(f"{season}:duplicate_match")
        clubs={r["home_team_id"] for r in converted}|{r["away_team_id"] for r in converted}
        rounds={int(re.search(r"(\\d+)",r["round"]).group(1)) for r in selected}
        if len(clubs)!=20 or rounds!=set(range(1,39)): raise ValueError(f"{season}:coverage_invalid")
        memory=build_season_character_memory(converted)
        memory["source"]={"dataset_path":str(args.input),"dataset_sha256":hashlib.sha256(raw).hexdigest(),
                          "source_rows":len(converted),"result_status_counts":{
                              status:sum(r.get("result_status")==status for r in selected)
                              for status in sorted({r.get("result_status") for r in selected})}}
        memories.append(memory); season_rows[SEASON_LABEL[season]]=memory
        standings_by_season[SEASON_LABEL[season]]=standings(memory)
    club_seasons=defaultdict(list)
    for season_label, table in standings_by_season.items():
        for row in table: club_seasons[row["club_id"]].append({"season":season_label,**row})
    longitudinal=[]
    for club_id, snapshots in sorted(club_seasons.items()):
        snapshots.sort(key=lambda x:SEASONS.index(x["season"].replace("/","-")))
        transitions=[]
        for before,after in zip(snapshots,snapshots[1:]):
            transitions.append({
                "from_season":before["season"],"to_season":after["season"],
                "points_per_match_change":round(after["points_per_match"]-before["points_per_match"],6),
                "goals_for_per_match_change":round(after["goals_for_per_match"]-before["goals_for_per_match"],6),
                "goals_against_per_match_change":round(after["goals_against_per_match"]-before["goals_against_per_match"],6),
                "position_change":before["final_position"]-after["final_position"],
                "status":"descriptive_completed_season_comparison"})
        longitudinal.append({"club_id":club_id,"club_name":snapshots[0]["club_name"],
                             "seasons_present":[x["season"] for x in snapshots],
                             "season_snapshots":snapshots,"transitions":transitions,
                             "identity_rule":"normalized_source_team_name_exact_match_only"})
    output={
        "engine":"KTE_SERIE_A_THREE_SEASON_DESCRIPTIVE_MEMORY","engine_version":"1.0.0",
        "status":"EXPERIMENTAL_DESCRIPTIVE_MEMORY_NOT_CERTIFIED",
        "competition":"Italy Serie A","seasons":{k:{
            "matches_processed":v["matches_processed"],"clubs_processed":v["clubs_processed"],
            "championship_memory":v["championship_memory"],"club_memories":v["club_memories"],
            "source":v["source"]} for k,v in season_rows.items()},
        "final_standings":standings_by_season,"longitudinal_club_memories":longitudinal,
        "coverage":{"total_matches":sum(v["matches_processed"] for v in memories),
                    "season_count":len(memories),"club_season_records":sum(v["clubs_processed"] for v in memories),
                    "rounds_per_season":38,"cross_season_identity":"exact normalized team-name match only",
                    "postponed_fixtures":"ordered by played date/time from source; no original schedule inferred"},
        "safety":{"descriptive_only":True,"odds_used":False,"h2h_used":False,"friendlies_used":False,
                  "cups_mixed":False,"imputation":False,"predictive_training":False,
                  "temporal_h3_certification":False,"neon_written":False,"deployment":False,
                  "retrospective_trajectories":True}
    }
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"kte_serie_a_three_season_descriptive_memory.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    report={"status":output["status"],"matches":output["coverage"]["total_matches"],
            "seasons":{k:{"matches":v["matches_processed"],"clubs":v["clubs_processed"],
                          "goals":v["championship_memory"]["season_profile"]["goals"]}
                       for k,v in season_rows.items()},
            "club_season_records":output["coverage"]["club_season_records"],
            "longitudinal_club_count":len(longitudinal),
            "cross_season_transitions":sum(len(x["transitions"]) for x in longitudinal),
            "safety":output["safety"]}
    (args.output_dir/"kte_serie_a_three_season_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
