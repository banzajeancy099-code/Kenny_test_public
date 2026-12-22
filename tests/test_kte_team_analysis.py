import unittest

from kte.identity import KTEScope
from kte.progressive_engine import KTEProgressiveEngine


def scope():
    return KTEScope("IT1", "Italy Serie A", "SERIE_A", "league", "2023-24",
                    "2023/24", "59", "Genoa", "bzzoiro")


def match(event_id, kickoff, home_id, away_id, hg, ag):
    return {
        "championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24",
        "event_id": event_id, "home_team_id": home_id, "away_team_id": away_id,
        "home_team_name": "Genoa" if home_id == "59" else f"Opponent {home_id}",
        "away_team_name": "Genoa" if away_id == "59" else f"Opponent {away_id}",
        "home_goals": hg, "away_goals": ag, "kickoff_utc": kickoff,
    }


class KTETeamAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.engine = KTEProgressiveEngine()
        self.scope = scope()
        self.rows = [
            match("m1", "2023-08-19T16:30:00Z", "59", "10", 1, 0),
            match("m2", "2023-08-26T16:30:00Z", "11", "59", 2, 2),
            match("m3", "2023-09-03T16:30:00Z", "59", "12", 0, 1),
            match("m4", "2023-09-10T16:30:00Z", "13", "59", 0, 2),
        ]
        self.engine.prepare_team_batch(self.rows, self.scope)

    def test_offensive_identity_uses_team_perspective(self):
        result = self.engine.analyze_team_profile(self.scope)["offensive_identity"]
        self.assertEqual(result["goals_for"], 5)
        self.assertEqual(result["matches_scored"], 3)
        self.assertEqual(result["matches_with_known_scores"], 4)

    def test_defensive_identity_and_clean_sheets(self):
        result = self.engine.analyze_team_profile(self.scope)["defensive_identity"]
        self.assertEqual(result["goals_against"], 3)
        self.assertEqual(result["clean_sheets"], 2)

    def test_collective_home_away_splits(self):
        result = self.engine.analyze_team_profile(self.scope)["collective_behavior"]
        self.assertEqual(result["home"]["matches"], 2)
        self.assertEqual(result["home"]["points"], 3)
        self.assertEqual(result["away"]["matches"], 2)
        self.assertEqual(result["away"]["points"], 4)
        self.assertEqual(result["opponents_observed"], 4)

    def test_unknown_score_is_not_imputed_or_counted_as_a_result(self):
        unknown = match("m5", "2023-09-17T16:30:00Z", "59", "14", None, None)
        self.engine.prepare_team_batch([unknown], self.scope)
        result = self.engine.analyze_team_profile(self.scope)
        self.assertEqual(result["matches_observed"], 5)
        self.assertEqual(result["offensive_identity"]["matches_with_known_scores"], 4)
        self.assertEqual(result["collective_behavior"]["home"]["matches_with_known_scores"], 2)

    def test_unknown_score_breaks_result_streak(self):
        unknown = match("m5", "2023-09-17T16:30:00Z", "59", "14", None, None)
        self.engine.prepare_team_batch([unknown], self.scope)
        result = self.engine.analyze_team_profile(self.scope)["collective_behavior"]
        self.assertEqual(result["longest_result_streak"]["length"], 1)

    def test_empty_profile_returns_no_data(self):
        result = KTEProgressiveEngine().analyze_team_profile(self.scope)
        self.assertEqual(result, {"status": "NO_DATA", "matches_observed": 0})

    def test_analysis_does_not_train_or_persist(self):
        result = self.engine.analyze_team_profile(self.scope)
        self.assertFalse(result["training_started"])
        self.assertFalse(result["validation_or_certification_performed"])
        self.assertFalse(result["neon_written"])
        self.assertFalse(result["deployment"])


    def test_tactical_evolution_uses_only_explicit_formation_evidence(self):
        rows = [
            match("t1", "2023-08-19T16:30:00Z", "59", "10", 1, 0),
            match("t2", "2023-08-26T16:30:00Z", "11", "59", 2, 2),
        ]
        rows[0]["formation"] = "3-5-2"
        rows[1]["formation"] = "4-3-3"
        engine = KTEProgressiveEngine()
        engine.prepare_team_batch(rows, self.scope)
        result = engine.analyze_team_profile(self.scope)["tactical_evolution"]
        self.assertEqual(result["matches_with_formation"], 2)
        self.assertEqual(result["observed_formation_changes"][0]["from"], "3-5-2")
        self.assertEqual(result["observed_formation_changes"][0]["to"], "4-3-3")

    def test_kpe_rows_without_publication_proof_are_excluded(self):
        rows = [
            match("k1", "2023-09-17T16:30:00Z", "59", "14", 1, 0),
            match("k2", "2023-09-24T16:30:00Z", "15", "59", 0, 1),
        ]
        rows[0]["kpe_metrics"] = {"passes_completed_per90": 42.0}
        rows[0]["kpe_publication_verified_before_cutoff"] = True
        rows[1]["kpe_metrics"] = {"passes_completed_per90": 55.0}
        rows[1]["kpe_publication_verified_before_cutoff"] = False
        self.engine.prepare_team_batch(rows, self.scope)
        result = self.engine.analyze_team_profile(self.scope)["kpe_contribution"]
        self.assertEqual(result["eligible_metric_count"], 1)
        self.assertEqual(result["metrics"]["passes_completed_per90"]["observations"], 1)
        self.assertEqual(result["rows_excluded_without_t_minus_3h_publication_proof"], 1)
        self.assertFalse(result["training_features_enabled"])

    def test_club_trajectory_has_six_chronological_phases(self):
        rows = [
            match(f"p{i}", f"2023-{8 + (i // 4):02d}-{(i % 4) * 6 + 1:02d}T16:30:00Z",
                  "59", str(100 + i), 1, 0)
            for i in range(10)
        ]
        engine = KTEProgressiveEngine()
        engine.prepare_team_batch(rows, self.scope)
        result = engine.analyze_team_profile(self.scope)["club_trajectory"]
        self.assertEqual(len(result["phases"]), 6)
        self.assertEqual(sum(p["matches_observed"] for p in result["phases"]), 10)
        self.assertEqual(result["season_points"], 30)


    def test_ingestion_preserves_explicit_tactical_and_kpe_metadata(self):
        row = match("meta1", "2023-10-01T16:30:00Z", "59", "20", 1, 0)
        row["formation"] = "3-4-2-1"
        row["tactical_style"] = "high_press"
        row["kpe_metrics"] = {"passes_completed_per90": 48.0}
        row["kpe_publication_verified_before_cutoff"] = True
        self.engine.prepare_team_batch([row], self.scope)
        stored = next(row for row in self.engine.profiles.rows(self.scope) if row["event_id"] == "meta1")
        self.assertEqual(stored["formation"], "3-4-2-1")
        self.assertEqual(stored["tactical_style"], "high_press")
        self.assertEqual(stored["kpe_metrics"]["passes_completed_per90"], 48.0)
        self.assertTrue(stored["kpe_publication_verified_before_cutoff"])


if __name__ == "__main__":
    unittest.main()
