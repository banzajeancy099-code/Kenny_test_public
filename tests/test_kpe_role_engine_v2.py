import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kenny_player_evaluation.engine import build_report, normalize_role, ratio


class KPERoleEngineV2Tests(unittest.TestCase):
    def make_input(self, root, players, appearances, stats):
        for name, rows in (
            ("players.csv", players),
            ("appearances.csv", appearances),
            ("player_match_stats.csv", stats),
        ):
            with (root / name).open("w", encoding="utf-8", newline="") as handle:
                if not rows:
                    handle.write("player_id,match_id\n")
                    continue
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

    def test_role_aliases_include_goalkeeper_and_tactical_roles(self):
        self.assertEqual(normalize_role("GK"), "goalkeeper")
        self.assertEqual(normalize_role("milieu défensif"), "defensive_midfielder")
        self.assertEqual(normalize_role("ailier"), "winger")
        self.assertEqual(normalize_role("unknown"), "unclassified")

    def test_missing_metrics_are_not_zero_and_coverage_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_input(root,
                [{"player_id": "1", "name": "Player", "position": "ST"}],
                [{"player_id": "1", "match_id": "m1", "minutes": "90", "role": "striker"}],
                [{"player_id": "1", "match_id": "m1", "goals": "1"}])
            player = build_report("Test", "2023/24", root)["players"][0]
            self.assertEqual(player["season_observed_totals"]["goals"], 1.0)
            self.assertNotIn("xg", player["season_observed_totals"])
            self.assertEqual(player["data_coverage"]["xg"]["observed_matches"], 0)
            self.assertEqual(player["data_coverage"]["xg"]["coverage_pct"], 0.0)

    def test_match_level_role_overrides_broad_listed_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_input(root,
                [{"player_id": "1", "name": "Player", "position": "M"}],
                [{"player_id": "1", "match_id": "m1", "minutes": "90", "role": "defensive_midfielder"}],
                [{"player_id": "1", "match_id": "m1", "interceptions": "3"}])
            player = build_report("Test", "2023/24", root)["players"][0]
            self.assertEqual(player["per_match"][0]["role"], "defensive_midfielder")
            self.assertEqual(player["per_match"][0]["role_source"], "MATCH_LEVEL_ROLE")
            self.assertEqual(player["dominant_role_group"], "defensive_midfielder")

    def test_duplicate_appearance_blocks_clean_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = {"player_id": "1", "match_id": "m1", "minutes": "90"}
            self.make_input(root,
                [{"player_id": "1", "name": "Player", "position": "ST"}],
                [app, app],
                [{"player_id": "1", "match_id": "m1", "goals": "1"}])
            report = build_report("Test", "2023/24", root)
            self.assertEqual(report["status"], "DATA_QUALITY_REVIEW_REQUIRED")
            self.assertEqual(len(report["quality"]["duplicate_player_match_pairs"]), 1)

    def test_per90_and_consistency_require_observed_minutes_and_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apps = [{"player_id": "1", "match_id": f"m{i}", "minutes": "90", "role": "striker"} for i in range(5)]
            stats = [{"player_id": "1", "match_id": f"m{i}", "shots": str(i + 1)} for i in range(5)]
            self.make_input(root, [{"player_id": "1", "name": "Player", "position": "ST"}], apps, stats)
            player = build_report("Test", "2023/24", root)["players"][0]
            self.assertEqual(player["per90"]["shots"], 3.0)
            self.assertEqual(player["match_to_match_consistency"]["shots"]["observations"], 5)
            self.assertEqual(player["match_to_match_consistency"]["shots"]["status"], "DESCRIPTIVE_CONSISTENCY_ONLY")

    def test_ratio_never_divides_by_missing_or_zero_denominator(self):
        self.assertIsNone(ratio(2, None))
        self.assertIsNone(ratio(2, 0))
        self.assertEqual(ratio(2, 4), 50.0)


if __name__ == "__main__":
    unittest.main()
