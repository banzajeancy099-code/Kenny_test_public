import csv
import tempfile
import unittest
from pathlib import Path

from kenny_player_evaluation.engine import build_report


class GoalkeeperTemplateTests(unittest.TestCase):
    def test_broad_goalkeeper_family_gets_descriptive_template_without_role_invention(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (root / "players.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["player_id", "name", "position", "team_id"])
                w.writeheader()
                w.writerow({"player_id": "g1", "name": "Keeper", "position": "G", "team_id": "59"})
            with (root / "appearances.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["player_id", "match_id", "date", "competition", "opponent", "minutes", "started", "role", "tactical_role", "team_id", "team"])
                w.writeheader()
                w.writerow({"player_id": "g1", "match_id": "m1", "date": "2024-01-01", "competition": "Serie A", "opponent": "Opponent", "minutes": "90", "started": "true", "role": "", "tactical_role": "", "team_id": "59", "team": "Genoa"})
            with (root / "player_match_stats.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["player_id", "match_id", "passes_attempted", "passes_completed"])
                w.writeheader()
                w.writerow({"player_id": "g1", "match_id": "m1", "passes_attempted": "20", "passes_completed": "15"})
            report = build_report("Genoa", "2023/24", root)
            player = report["players"][0]
            self.assertEqual(player["position_family"], "goalkeeper")
            self.assertEqual(player["dominant_role_group"], "unclassified")
            self.assertEqual(player["evaluation_template_role"], "goalkeeper")
            self.assertEqual(player["evaluation_template_status"], "GOALKEEPER_FAMILY_TEMPLATE_ONLY")
            self.assertIn("distribution", player["role_profile"])
            self.assertIsNone(player["role_profile"]["shot_stopping"]["metrics"]["saves"]["season_total"])


if __name__ == "__main__":
    unittest.main()
