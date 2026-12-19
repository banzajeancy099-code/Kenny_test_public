import unittest

from kenny_engines import ENGINE_REGISTRY, get_engine, list_engines
from kenny_engines.kte.engine import inspect_team_dataset
from kenny_engines.kae.engine import inspect_match_context
from kenny_engines.kme.engine import inspect_transfer_case
from kenny_engines.kve.engine import audit_engine_reports

class KennyEngineRegistryTests(unittest.TestCase):
    def test_exactly_five_independent_engines_are_registered(self):
        self.assertEqual(set(ENGINE_REGISTRY), {"KPE", "KTE", "KAE", "KME", "KVE"})
        self.assertEqual(len(list_engines()), 5)
        self.assertEqual(get_engine("kpe").engine_id, "KPE")

    def test_kte_requires_competition_season_and_matches(self):
        result = inspect_team_dataset({"matches": [{"match_id": "1"}]})
        self.assertEqual(result["analysis_status"], "BLOCKED_NOT_IMPLEMENTED_OR_NOT_CERTIFIED")
        self.assertIn("competition_id", result["details"]["missing_fields"])

    def test_kae_requires_time_anchored_fixture_context(self):
        result = inspect_match_context({"fixture_id": "f1"})
        self.assertIn("as_of_utc", result["details"]["missing_fields"])

    def test_kme_requires_transfer_timeline(self):
        result = inspect_transfer_case({"player_id": "p1"})
        self.assertIn("transfer_date", result["details"]["missing_fields"])

    def test_kve_rejects_missing_safeguards(self):
        result = audit_engine_reports([{"engine_id": "KPE"}])
        self.assertEqual(result["audit_status"], "BLOCKED")
        self.assertTrue(result["blocking_findings"])

    def test_kve_accepts_structurally_safe_report(self):
        report = {"engine_id": "KPE", "safeguards": {
            "no_odds": True, "no_h2h": True, "no_friendlies": True,
            "no_imputation": True, "no_neon_writes": True,
            "no_production_training": True}}
        result = audit_engine_reports([report])
        self.assertEqual(result["audit_status"], "PASS_STRUCTURAL_ONLY")

if __name__ == "__main__":
    unittest.main()
