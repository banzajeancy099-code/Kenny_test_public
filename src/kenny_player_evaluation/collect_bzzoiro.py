from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from .bzzoiro_client import BzzoiroClient, collect_genoa_season

def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer=csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader(); writer.writerows(rows)

def main():
    parser=argparse.ArgumentParser(description="Collecte KPE Genoa 2023/24 depuis Bzzoiro v2")
    parser.add_argument("--team", default="Genoa")
    parser.add_argument("--league-id", type=int, default=4, help="Serie A Bzzoiro competition id")
    parser.add_argument("--output-dir", type=Path, default=Path("data/player_evaluation/input/genoa_2023_24"))
    args=parser.parse_args()
    client=BzzoiroClient()
    team,matches,players,apps,stats=collect_genoa_season(client,args.team,args.league_id)
    write_csv(args.output_dir/"players.csv",players,["player_id","name","position"])
    write_csv(args.output_dir/"appearances.csv",apps,["player_id","match_id","date","competition","team_id","opponent","minutes","started","started_source","source_url","observed_at"])
    metric_fields=["player_id","match_id","team_id","goals","assists","shots","interceptions","successful_dribbles","progressive_carries","progressive_passes","line_breaking_passes","shot_assists","crosses","aerial_duels_won","aerial_duels_total","ground_duels_won","ground_duels_total","passes_completed","passes_attempted","xg","xg_assisted"]
    write_csv(args.output_dir/"player_match_stats.csv",stats,metric_fields)
    audit={"provider":"Bzzoiro","team":team,"season":"2023/24","league_id":args.league_id,"matches_collected":len(matches),"expected_matches":38,"match_count_valid":len(matches)==38,"players_with_minutes":len(players),"appearances_with_minutes":len(apps),"total_player_match_minutes":sum(float(x["minutes"]) for x in apps),
        "team_id":team.get("id"),"team_filter_applied":True,
        "team_ids_in_appearances":sorted({str(x["team_id"]) for x in apps}),
        "confirmed_lineup_coverage":sum(x.get("started") is not None for x in apps),
        "starter_count":sum(x.get("started") is True for x in apps),
        "metric_coverage":{field:sum(x.get(field) not in (None,"") for x in stats) for field in ["goals","assists","shots","interceptions","successful_dribbles","progressive_carries","progressive_passes","line_breaking_passes","shot_assists","crosses","aerial_duels_won","aerial_duels_total","ground_duels_won","ground_duels_total","passes_completed","passes_attempted","xg","xg_assisted"]},"source":"GET /events/?team_id&league_id&date_from&date_to&status=finished then GET /events/{id}/player-stats/","minutes_field":"minutes_played","status":"RAW_SOURCE_EXPORT_REQUIRES_INDEPENDENT_CROSS_VALIDATION" if len(matches)==38 and all(str(x["team_id"])==str(team["id"]) for x in apps) else "COLLECTION_QUALITY_REVIEW_REQUIRED","odds_requested":False,"h2h_requested":False}
    (args.output_dir/"collection_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
