import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kenny_player_evaluation.engine import build_report

class KPEBzzoiroMetricIntegrationTests(unittest.TestCase):
    def write(self, root, name, rows):
        with (root / name).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_bzzoiro_metric_names_and_decimal_xa_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, "players.csv", [
                {"player_id":"59-1","name":"Player","position":"M"}
            ])
            self.write(root, "appearances.csv", [
                {"player_id":"59-1","match_id":"e1","minutes":"90","started":"true","role":""}
            ])
            self.write(root, "player_match_stats.csv", [
                {"player_id":"59-1","match_id":"e1","goals":"1","assists":"1",
                 "xa":"0.13759","tackles":"4","tackles_won":"2","interceptions":"3",
                 "duels_won":"5","duels_total":"9","passes_completed":"32",
                 "passes_attempted":"40","blocked_scoring_attempt":"1",
                 "outfielder_blocks":"2"}
            ])
            report = build_report("Genoa", "2023/24", root)
            player = report["players"][0]
            self.assertEqual(player["season_observed_totals"]["tackles"], 4.0)
            self.assertEqual(player["season_observed_totals"]["interceptions"], 3.0)
            self.assertEqual(player["season_observed_totals"]["xa"], 0.13759)
            self.assertEqual(player["season_observed_totals"]["blocked_scoring_attempt"], 1.0)
            self.assertEqual(player["season_observed_totals"]["outfielder_blocks"], 2.0)
            self.assertEqual(player["dominant_role_group"], "unclassified")
            self.assertEqual(report["status"], "DESCRIPTIVE_ONLY_NOT_CERTIFIED")

    def test_missing_xa_and_tackles_stay_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, "players.csv", [{"player_id":"1","name":"P","position":"F"}])
            self.write(root, "appearances.csv", [{"player_id":"1","match_id":"m","minutes":"90","role":""}])
            self.write(root, "player_match_stats.csv", [{"player_id":"1","match_id":"m","goals":"0"}])
            p = build_report("Genoa","2023/24",root)["players"][0]
            self.assertNotIn("xa", p["season_observed_totals"])
            self.assertNotIn("tackles", p["season_observed_totals"])
            self.assertEqual(p["data_coverage"]["xa"]["observed_matches"], 0)

if __name__ == "__main__":
    unittest.main()
