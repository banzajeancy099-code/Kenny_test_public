import csv, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from kenny_player_evaluation.adapt_apifootball_raw import adapt

def sample(team="495", substitute=False):
    return {"source_fixture_id":1001,"fixture_date":"2023-08-19T16:30:00+00:00","competition":"Serie A","opponent":"Fiorentina","source_team_id":team,"source_player_id":77,"player_name":"Test Player","source_url":"https://example.invalid/1001","observed_at":"2026-12-19T10:00:00Z","statistics":[{"games":{"minutes":90,"position":"M","substitute":substitute},"shots":{"total":2,"on":1},"goals":{"total":1,"assists":None},"passes":{"key":3,"accuracy":"84%"},"tackles":{"interceptions":4,"total":5},"dribbles":{"attempts":2,"success":1}}]}

class AdapterTests(unittest.TestCase):
    def run_adapter(self, data, root):
        src=root/"raw.json"; src.write_text(json.dumps(data),encoding="utf-8")
        return adapt(src,root/"out"),root/"out"
    def test_team_filter_and_semantic_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            audit,out=self.run_adapter([sample(),sample("999")],Path(d))
            self.assertEqual(audit["output_players"],1); self.assertEqual(audit["output_appearances"],1)
            self.assertEqual(audit["source_rows_excluded_other_teams"],{"999":1})
            with (out/"player_match_stats.csv").open() as f: row=next(csv.DictReader(f))
            self.assertEqual(row["goals"],"1"); self.assertEqual(row["key_passes"],"3")
            self.assertEqual(row["interceptions"],"4"); self.assertEqual(row["successful_dribbles"],"1")
            self.assertEqual(row["assists"],""); self.assertNotIn("xg",row)
    def test_no_tactical_role_or_missing_to_zero(self):
        with tempfile.TemporaryDirectory() as d:
            audit,out=self.run_adapter([sample()],Path(d))
            with (out/"appearances.csv").open() as f: app=next(csv.DictReader(f))
            with (out/"players.csv").open() as f: player=next(csv.DictReader(f))
            self.assertEqual(app["role"],""); self.assertEqual(player["position"],"M")
            self.assertEqual(audit["tactical_roles_assigned"],0)
    def test_duplicate_pair_excluded_and_reported(self):
        with tempfile.TemporaryDirectory() as d:
            audit,out=self.run_adapter([sample(),sample()],Path(d))
            self.assertEqual(audit["output_appearances"],1)
            self.assertEqual(len(audit["duplicate_player_fixture_rows_excluded"]),1)

if __name__=="__main__": unittest.main()
