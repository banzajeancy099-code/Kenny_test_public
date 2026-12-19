import json
import tempfile
import unittest
from pathlib import Path

from kenny_player_evaluation.training_integration import attach_training_scores


class TrainingIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "training.json"
        payload = {
            "engine": "KPE experimental cohort calibration",
            "version": "0.2.0",
            "status": "EXPERIMENTAL_QUARANTINED_NOT_CERTIFIED",
            "dataset": {"team": "Genoa", "season": "2023/24"},
            "method": {"minimum_peer_count": 4},
            "players": [{
                "player_id": "p1", "position_group": "D", "matches": 20, "minutes": 1600,
                "dimension_scores": {
                    "defense": {"score": 91.0, "metrics_scored": 4, "minimum_metrics_required": 2,
                                "status": "EXPERIMENTAL_COHORT_REFERENCE", "metrics": {"interceptions": {"peer_count": 5}}},
                    "duels": {"score": 86.0, "metrics_scored": 2, "minimum_metrics_required": 2,
                              "status": "EXPERIMENTAL_COHORT_REFERENCE", "metrics": {}},
                    "passes": {"score": 82.0, "metrics_scored": 2, "minimum_metrics_required": 2,
                               "status": "EXPERIMENTAL_COHORT_REFERENCE", "metrics": {}},
                    "recoveries": {"score": 88.0, "metrics_scored": 1, "minimum_metrics_required": 1,
                                   "status": "EXPERIMENTAL_COHORT_REFERENCE_SINGLE_INDICATOR", "metrics": {}},
                    "creation": {"score": 69.0, "metrics_scored": 2, "minimum_metrics_required": 2,
                                 "status": "EXPERIMENTAL_COHORT_REFERENCE", "metrics": {}},
                },
            }],
        }
        self.path.write_text(json.dumps(payload), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scores_are_joined_and_conclusion_is_evidence_based(self):
        report = {"team": "Genoa", "season": "2023/24", "players": [
            {"player_id": "p1", "position_family": "defender"}
        ]}
        result = attach_training_scores(report, self.path)
        player = result["players"][0]
        self.assertEqual(player["performance_dimensions"]["defense"]["score_0_100"], 91.0)
        self.assertEqual(player["performance_dimensions"]["recoveries"]["score_0_100"], 88.0)
        self.assertIn("Profil défensif solide", player["performance_profile_conclusion"])
        self.assertEqual(result["collective_calibration"]["players_with_scores_attached"], 1)

    def test_position_mismatch_never_receives_scores(self):
        report = {"team": "Genoa", "season": "2023/24", "players": [
            {"player_id": "p1", "position_family": "midfielder"}
        ]}
        result = attach_training_scores(report, self.path)
        self.assertEqual(result["players"][0]["performance_scoring_status"],
                         "POSITION_FAMILY_MISMATCH_OR_UNRESOLVED")
        self.assertEqual(result["players"][0]["performance_dimensions"], {})

    def test_dataset_mismatch_is_rejected(self):
        report = {"team": "Juventus", "season": "2023/24", "players": []}
        with self.assertRaises(ValueError):
            attach_training_scores(report, self.path)


if __name__ == "__main__":
    unittest.main()
