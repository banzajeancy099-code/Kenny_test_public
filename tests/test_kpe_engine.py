import csv
from kenny_player_evaluation.engine import build_report, normalize_role

def write(path, rows):
 with path.open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def test_role_aliases():
 assert normalize_role("milieu défensif")=="defensive_midfielder"
 assert normalize_role("centre-back")=="centre_back"
 assert normalize_role("unknown")=="unclassified"

def test_match_minutes_and_role_metrics(tmp_path):
 write(tmp_path/"players.csv",[{"player_id":"p1","name":"Player One","position":"centre-back"}])
 write(tmp_path/"appearances.csv",[
  {"player_id":"p1","match_id":"m1","date":"2023-08-01","competition":"League","opponent":"A","minutes":"90","started":"true","source_url":"https://fbref.com/m1","observed_at":"2023-08-02T00:00:00Z"},
  {"player_id":"p1","match_id":"m2","date":"2023-08-08","competition":"League","opponent":"B","minutes":"30","started":"false","source_url":"https://fbref.com/m2","observed_at":"2023-08-09T00:00:00Z"}])
 write(tmp_path/"player_match_stats.csv",[
  {"player_id":"p1","match_id":"m1","aerial_duels_won":"4","aerial_duels_total":"5","interceptions":"2"},
  {"player_id":"p1","match_id":"m2","aerial_duels_won":"1","aerial_duels_total":"2","interceptions":"1"}])
 r=build_report("Team","2023/24",tmp_path); p=r["players"][0]
 assert p["matches_played"]==2 and p["total_minutes"]==120
 assert p["role_profile"]["aerial_duels_won_pct"]==71.43
 assert p["per_90"]["interceptions"]==2.25
 assert r["quality"]["integrity"]["odds_used"] is False

def test_absent_stats_not_zero(tmp_path):
 write(tmp_path/"players.csv",[{"player_id":"p1","name":"Player One","position":"striker"}])
 write(tmp_path/"appearances.csv",[{"player_id":"p1","match_id":"m1","date":"2023-08-01","competition":"League","opponent":"A","minutes":"20","started":"false","source_url":"x","observed_at":"2023-08-02T00:00:00Z"}])
 r=build_report("Team","2023/24",tmp_path)
 player = r["players"][0]
 totals = player["season_totals"]
 assert totals
 assert all(value is None for value in totals.values())
 # The role profile contains striker-relevant indicators only.
 assert player["role_profile"]
 assert all(value is None for value in player["role_profile"].values())
 assert "passes_completed_pct" not in player["role_profile"]


def test_unknown_starter_status_is_not_false(tmp_path):
 write(tmp_path/"players.csv",[{"player_id":"p1","name":"Player One","position":"striker"}])
 write(tmp_path/"appearances.csv",[{"player_id":"p1","match_id":"m1","date":"2023-08-01","competition":"Serie A","team_id":"10","opponent":"A","minutes":"20","started":"","source_url":"x","observed_at":"2023-08-02T00:00:00Z"}])
 r=build_report("Team","2023/24",tmp_path)
 p=r["players"][0]
 assert p["starts"]==0 and p["starts_known"]==0
 assert r["quality"]["confirmed_lineup_appearances"]==0
