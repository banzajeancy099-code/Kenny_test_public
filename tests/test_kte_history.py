import unittest

from kte.identity import KTEScope
from kte.progressive_engine import KTEProgressiveEngine


class KTEHistoryTests(unittest.TestCase):
    def setUp(self):
        self.scope = KTEScope("IT1", "Italy Serie A", "SERIE_A", "league",
                              "2023-24", "2023/24", "59", "Genoa", "bzzoiro")
        self.rows = []
        for i in range(20):
            home = i % 2 == 0
            self.rows.append({
                "championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24",
                "event_id": f"e{i+1}", "home_team_id": "59" if home else str(100+i),
                "away_team_id": str(100+i) if home else "59",
                "home_team_name": "Genoa" if home else f"Opponent {i}",
                "away_team_name": f"Opponent {i}" if home else "Genoa",
                "home_goals": 2 if i % 3 else 0, "away_goals": 1 if i % 3 else 2,
                "kickoff_utc": f"2023-{8+i//4:02d}-{(i%4)*5+1:02d}T16:00:00Z",
                "formation": "3-5-2" if i < 12 else "4-3-3",
                "team_roles": ["wingback", "central_midfielder"] if i == 2 else None,
            })
        self.engine = KTEProgressiveEngine()
        self.engine.prepare_team_batch(self.rows, self.scope)
        self.analysis = self.engine.analyze_team_profile(self.scope)

    def test_timeline_is_chronological_and_has_six_phases(self):
        timeline = self.analysis["historical_timeline"]
        self.assertEqual(len(timeline["chronology"]), 20)
        self.assertEqual(len(timeline["six_phases"]), 6)
        self.assertEqual(timeline["chronology"][0]["event_id"], "e1")
        self.assertEqual(timeline["chronology"][-1]["event_id"], "e20")
        self.assertEqual(sum(p["matches"] for p in timeline["six_phases"]), 20)

    def test_narrative_claims_link_to_match_ids(self):
        narrative = self.analysis["historical_narrative"]
        self.assertTrue(narrative["all_claims_have_event_ids"])
        self.assertFalse(narrative["causal_claims_made"])
        for phase in narrative["phase_narratives"]:
            self.assertTrue(phase["evidence_event_ids"])

    def test_opponent_records_and_explicit_situations(self):
        context = self.analysis["match_context"]
        self.assertEqual(len(context["opponent_records"]), 20)
        self.assertEqual(context["explicit_match_situations"], {})
        self.assertIn("Only explicit", context["situation_evidence_policy"])

    def test_formation_and_role_evidence_are_separate(self):
        tactical = self.analysis["tactical_evidence"]
        self.assertEqual(tactical["formation_evidence"]["3-5-2"]["matches"], 12)
        self.assertEqual(tactical["formation_evidence"]["4-3-3"]["matches"], 8)
        self.assertEqual(tactical["role_evidence"]["wingback"]["observations"], 1)

    def test_opponent_records_include_venue_and_goal_difference(self):
        context = self.analysis["match_context"]
        record = context["opponent_records"]["Opponent 1"]
        self.assertEqual(record["matches"], 1)
        self.assertIn("home_matches", record)
        self.assertIn("away_matches", record)
        self.assertIn("goal_difference", record)

    def test_narrative_contains_opponent_and_tactical_chapters(self):
        narrative = self.analysis["historical_narrative"]
        self.assertEqual(len(narrative["opponent_chapter"]), 20)
        self.assertIn("formation_counts", narrative["tactical_chapter"])
        self.assertFalse(narrative["causal_claims_made"])

    def test_engine_remains_exploratory(self):
        self.assertFalse(self.analysis["training_started"])
        self.assertFalse(self.analysis["validation_or_certification_performed"])
        self.assertFalse(self.analysis["neon_written"])
        self.assertFalse(self.analysis["deployment"])

    def test_lineup_player_minutes_accept_numeric_strings_without_inference(self):
        row = {
            "event_id": "lineup-1", "kickoff_utc": "2024-01-01T12:00:00Z",
            "lineup_players": [
                {"player_id": "p1", "name": "Starter", "source_position_code": "D", "lineup_status": "starter"},
                {"player_id": "p2", "name": "Bench", "source_position_code": "M", "lineup_status": "substitute"},
            ],
            "kpe_player_match_rows": [
                {"player_id": "p1", "minutes": "90"},
                {"player_id": "p2", "minutes": "0"},
            ],
        }
        tactical = self.engine.analyze_team_profile(self.scope)["tactical_evidence"]
        from kte.history import analyze_tactical_evidence
        result = analyze_tactical_evidence([row])
        players = {p["player_id"]: p for p in result["player_usage_evidence"]}
        self.assertEqual(players["p1"]["minutes_observed"], 90)
        self.assertEqual(players["p1"]["appearances_with_minutes"], 1)
        self.assertEqual(players["p2"]["appearances_with_minutes"], 0)
        self.assertEqual(players["p1"]["observed_position_categories"], ["defender"])


if __name__ == "__main__":
    unittest.main()
