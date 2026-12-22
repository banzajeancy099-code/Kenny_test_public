import unittest
from kte.identity import IdentityError, KTEScope, KTEProgressiveRegistry

def scope(team_id="59", team_name="Genoa", championship_id="IT1", competition_id="SERIE_A", season_id="2023-24"):
    return KTEScope(championship_id, "Italy Serie A", competition_id, "league", season_id, season_id, team_id, team_name, "bzzoiro")

class ProgressiveIdentityTests(unittest.TestCase):
    def test_register_one_team_without_complete_championship(self):
        registry = KTEProgressiveRegistry()
        result = registry.add_team_batch(scope(), ["m1", "m2"])
        self.assertEqual(result["events_registered"], 2)
        self.assertFalse(result["championship_complete_required"])
        self.assertFalse(result["training_started"])

    def test_profiles_are_separate_by_team(self):
        registry = KTEProgressiveRegistry()
        a, b = scope(), scope("Inter-10", "Inter")
        registry.register_team(a); registry.register_team(b)
        self.assertNotEqual(a.team_profile_key, b.team_profile_key)
        self.assertEqual(registry.team_count(a), 2)

    def test_championship_and_competition_are_separate(self):
        a = scope(); b = scope(championship_id="US_MLS", competition_id="MLS"); c = scope(competition_id="COPPA_ITALIA")
        self.assertNotEqual(a.championship_model_key, b.championship_model_key)
        self.assertNotEqual(a.championship_model_key, c.championship_model_key)

    def test_seasons_have_distinct_profiles(self):
        self.assertNotEqual(scope().team_profile_key, scope(season_id="2024-25").team_profile_key)

    def test_duplicate_event_is_rejected(self):
        registry = KTEProgressiveRegistry(); a = scope(); registry.register_team(a); registry.register_event(a, "m1")
        with self.assertRaisesRegex(IdentityError, "duplicate_event"): registry.register_event(a, "m1")

    def test_same_fixture_can_belong_to_both_team_profiles(self):
        registry = KTEProgressiveRegistry()
        home, away = scope(), scope("Inter-10", "Inter")
        registry.register_team(home); registry.register_team(away)
        registry.register_event(home, "fixture-1")
        registry.register_event(away, "fixture-1")

    def test_rows_are_filtered_by_exact_team_scope(self):
        registry = KTEProgressiveRegistry(); target = scope()
        rows = [
            {"championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24", "team_id": "59", "event_id": "m1"},
            {"championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24", "team_id": "Inter-10", "event_id": "m2"},
        ]
        selected = registry.select_team_rows(rows, target)
        self.assertEqual([row["event_id"] for row in selected], ["m1"])
    def test_missing_identity_is_rejected(self):
        with self.assertRaisesRegex(IdentityError, "missing_identity"): scope(team_id=" ")

    def test_event_requires_registered_team(self):
        with self.assertRaisesRegex(IdentityError, "team_must_be_registered"): KTEProgressiveRegistry().register_event(scope(), "m1")

if __name__ == "__main__": unittest.main()
