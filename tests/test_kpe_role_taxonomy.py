import unittest

from src.kenny_player_evaluation.role_taxonomy import (
    classify_position, normalize_role, normalize_tactical_role, resolve_dominant_role,
)

class PositionTaxonomyTests(unittest.TestCase):
    def test_specialised_positions_are_separate_from_family(self):
        self.assertEqual(classify_position("défenseur central")["specialised_position"], "centre_back")
        self.assertEqual(classify_position("milieu défensif")["position_family"], "midfielder")
        self.assertEqual(normalize_role("ailier"), "winger")
        self.assertEqual(normalize_role("avant-centre"), "striker")

    def test_broad_provider_codes_never_become_tactical_roles(self):
        for code, family in (("G", "goalkeeper"), ("D", "defender"), ("M", "midfielder"), ("F", "forward")):
            result = classify_position(code)
            self.assertEqual(result["position_family"], family)
            self.assertIsNone(result["specialised_position"])
            self.assertEqual(normalize_role(code), "unclassified")

    def test_dominant_role_uses_minutes_not_appearance_count(self):
        matches = [
            {"role": "winger", "minutes": 90},
            {"role": "winger", "minutes": 90},
            {"role": "striker", "minutes": 900},
        ]
        result = resolve_dominant_role(matches)
        self.assertEqual(result["dominant_role"], "striker")
        self.assertEqual(result["role_resolution_status"], "RESOLVED_BY_MINUTES")

    def test_role_below_threshold_is_not_forced(self):
        matches = [
            {"role": "defensive_midfielder", "minutes": 500},
            {"role": "central_midfielder", "minutes": 400},
        ]
        result = resolve_dominant_role(matches)
        self.assertEqual(result["dominant_role"], "unclassified")
        self.assertEqual(result["role_resolution_status"], "AMBIGUOUS_POSITION_DISTRIBUTION")

    def test_specialised_role_produces_family(self):
        result = resolve_dominant_role([{"role": "striker", "minutes": 900}])
        self.assertEqual(result["position_family"], "forward")

    def test_tactical_role_is_separate_from_specialised_position(self):
        self.assertEqual(normalize_tactical_role("regista"), "deep_lying_playmaker")
        self.assertEqual(normalize_role("regista"), "unclassified")
        result = resolve_dominant_role([
            {"role": "central_midfielder", "tactical_role": "deep_lying_playmaker", "minutes": 900}
        ])
        self.assertEqual(result["dominant_role"], "central_midfielder")
        self.assertEqual(result["dominant_tactical_role"], "deep_lying_playmaker")
        self.assertEqual(result["position_family"], "midfielder")

if __name__ == "__main__":
    unittest.main()
