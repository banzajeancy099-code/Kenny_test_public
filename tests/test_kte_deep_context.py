import unittest

from kte.deep_context import analyze_match_states, analyze_player_tactical_roles, analyze_club_events
from kte.identity import KTEScope
from kte.progressive_engine import KTEProgressiveEngine


SCOPE = KTEScope("IT1", "Italy Serie A", "SERIE_A", "league", "2023-24",
                 "2023/24", "59", "Genoa", "bzzoiro")


def row(event_id="m1"):
    return {
        "championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24",
        "event_id": event_id, "home_team_id": "59", "away_team_id": "10",
        "home_team_name": "Genoa", "away_team_name": "Opponent",
        "home_goals": 2, "away_goals": 1, "kickoff_utc": "2023-08-19T18:45:00Z",
    }


class KTEDeepContextTests(unittest.TestCase):
    def test_match_state_transitions_reconstructed_from_explicit_goals(self):
        item = row()
        item["match_events"] = [
            {"type": "goal", "minute": 12, "team_side": "opponent", "event_id": "g1"},
            {"type": "goal", "minute": 31, "team_side": "team", "event_id": "g2"},
            {"type": "goal", "minute": 78, "team_side": "team", "event_id": "g3"},
        ]
        result = analyze_match_states([item])
        self.assertEqual(result["matches_with_reconstructable_goal_timeline"], 1)
        self.assertEqual(result["state_transitions"]["drawing_to_trailing"], 1)
        self.assertEqual(result["state_transitions"]["trailing_to_drawing"], 1)
        self.assertEqual(result["state_transitions"]["drawing_to_leading"], 1)
        self.assertEqual(result["matches"][0]["final_state_from_events"], "leading")

    def test_match_state_is_not_invented_without_event_timeline(self):
        result = analyze_match_states([row()])
        self.assertEqual(result["status"], "INSUFFICIENT_MATCH_EVENT_EVIDENCE")
        self.assertEqual(result["matches"], [])

    def test_player_roles_only_use_explicit_role_labels_and_metrics(self):
        item = row()
        item["lineup_players"] = [
            {"player_id": "7", "name": "Player A", "lineup_status": "starter",
             "source_position_code": "M", "tactical_role": "holding_midfielder"}
        ]
        item["kpe_player_match_rows"] = [
            {"player_id": "7", "minutes_played": 90,
             "role_metrics": {"recoveries": 8, "progressive_passes": 4}}
        ]
        result = analyze_player_tactical_roles([item])
        player = result["players"][0]
        self.assertEqual(player["explicit_role_observations"], {"holding_midfielder": 1})
        self.assertEqual(player["minutes_observed"], 90)
        self.assertEqual(player["explicit_metric_totals"]["recoveries"], 8)
        self.assertEqual(result["explicit_role_counts"], {"holding_midfielder": 1})

    def test_no_tactical_role_inferred_from_source_position(self):
        item = row()
        item["lineup_players"] = [{"player_id": "8", "name": "Player B",
                                   "lineup_status": "starter", "source_position_code": "M"}]
        result = analyze_player_tactical_roles([item])
        self.assertEqual(result["explicit_role_counts"], {})
        self.assertEqual(result["players"][0]["source_position_codes"], {"M": 1})

    def test_club_events_are_dated_and_linked_without_causal_claims(self):
        item = row()
        item["club_events"] = [
            {"id": "coach-1", "date": "2023-10-01", "type": "coach_change",
             "label": "New head coach", "source": "club announcement"},
            {"id": "transfer-1", "date": "2024-01-10", "type": "transfer_in",
             "label": "Player X", "person_or_player_id": "99"},
        ]
        result = analyze_club_events([item])
        self.assertEqual(result["club_event_count"], 2)
        self.assertEqual(result["event_type_counts"]["coach_change"], 1)
        self.assertEqual(result["evidence_match_event_ids"], ["m1"])
        self.assertTrue(any("does not establish" in text for text in result["limitations"]))

    def test_engine_exposes_deep_context_and_keeps_safety_flags(self):
        item = row()
        item["match_events"] = [{"type": "goal", "minute": 10, "team_side": "team"}]
        item["lineup_players"] = [{"player_id": "7", "name": "Player A",
                                   "lineup_status": "starter", "tactical_role": "wing_back"}]
        item["club_events"] = [{"id": "inj-1", "date": "2023-08-20",
                                "type": "injury_start", "label": "Player injury"}]
        engine = KTEProgressiveEngine()
        engine.prepare_team_batch([item], SCOPE)
        report = engine.analyze_team_profile(SCOPE)
        deep = report["deep_context"]
        self.assertEqual(deep["match_state_analysis"]["matches_with_reconstructable_goal_timeline"], 1)
        self.assertEqual(deep["player_tactical_role_analysis"]["explicit_role_counts"], {"wing_back": 1})
        self.assertEqual(deep["club_evolution_events"]["club_event_count"], 1)
        self.assertFalse(deep["training_started"])
        self.assertFalse(report["validation_or_certification_performed"])
        self.assertFalse(report["neon_written"])
        self.assertFalse(report["deployment"])


if __name__ == "__main__":
    unittest.main()
