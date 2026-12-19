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
    write_csv(args.output_dir/"appearances.csv",apps,["player_id","match_id","date","competition","opponent","minutes","started","source_url","observed_at"])
    metric_fields=["player_id","match_id","goals","assists","shots","interceptions","successful_dribbles","progressive_carries","progressive_passes","line_breaking_passes","shot_assists","crosses","aerial_duels_won","aerial_duels_total","ground_duels_won","ground_duels_total","passes_completed","passes_attempted","xg","xg_assisted"]
    write_csv(args.output_dir/"player_match_stats.csv",stats,metric_fields)
    audit={"provider":"Bzzoiro","team":team,"season":"2023/24","league_id":args.league_id,"matches_collected":len(matches),"players_with_minutes":len(players),"appearances_with_minutes":len(apps),"total_player_match_minutes":sum(float(x["minutes"]) for x in apps),"source":"GET /events/?team_id&league_id&date_from&date_to&status=finished then GET /events/{id}/player-stats/","minutes_field":"minutes_played","status":"RAW_SOURCE_EXPORT_NOT_YET_CROSS_VALIDATED","odds_requested":False,"h2h_requested":False}
    (args.output_dir/"collection_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
