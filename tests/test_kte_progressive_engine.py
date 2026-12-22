import unittest
from kte.identity import KTEScope, IdentityError
from kte.progressive_engine import KTEProgressiveEngine

def scope(team_id, name, competition="SERIE_A", kind="league"):
    return KTEScope("IT1", "Italy Serie A", competition, kind, "2023-24",
                    "2023/24", team_id, name, "bzzoiro")

def match():
    return {"championship_id":"IT1","competition_id":"SERIE_A","season_id":"2023-24",
            "event_id":"m1","home_team_id":"59","away_team_id":"10",
            "home_team_name":"Genoa","away_team_name":"Inter",
            "home_goals":1,"away_goals":2,"kickoff_utc":"2023-08-19T16:30:00Z"}

class ProgressiveEngineTests(unittest.TestCase):
    def test_one_team_can_be_prepared_without_complete_championship(self):
        engine=KTEProgressiveEngine()
        result=engine.prepare_team_batch([match()],scope("59","Genoa"))
        self.assertEqual(result["prepared_match_count"],1)
        self.assertFalse(result["championship_complete_required"])
        self.assertFalse(result["training_started"])
        self.assertFalse(result["model_fitted"])

    def test_same_fixture_creates_separate_team_profiles(self):
        engine=KTEProgressiveEngine()
        home=engine.prepare_team_batch([match()],scope("59","Genoa"))
        away=engine.prepare_team_batch([match()],scope("10","Inter"))
        self.assertNotEqual(home["team_profile_key"],away["team_profile_key"])
        self.assertEqual(home["rows"][0]["kte_result"],"L")
        self.assertEqual(away["rows"][0]["kte_result"],"W")

    def test_profile_can_be_saved_and_restored_from_local_archive(self):
        import tempfile
        from pathlib import Path
        engine = KTEProgressiveEngine()
        sc = scope("59", "Genoa")
        engine.prepare_team_batch([match()], sc)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles" / "genoa.json"
            saved = engine.save_profile(sc, path)
            self.assertEqual(saved["status"], "SAVED_LOCAL_ARCHIVE")
            self.assertTrue(path.is_file())
            restored_engine = KTEProgressiveEngine()
            restored = restored_engine.restore_profile(sc, path)
            self.assertEqual(restored["status"], "RESTORED_IN_MEMORY")
            self.assertEqual(restored_engine.profiles.summary(sc)["matches_recorded"], 1)
            self.assertFalse(restored["database_written"])

    def test_competition_type_and_id_are_separate_scopes(self):
        engine=KTEProgressiveEngine()
        league=engine.prepare_team_batch([match()],scope("59","Genoa"))
        cup_scope=scope("59","Genoa","COPPA_ITALIA","cup")
        cup_match=match(); cup_match["competition_id"]="COPPA_ITALIA"
        cup_match["event_id"]="cup1"
        cup=engine.prepare_team_batch([cup_match],cup_scope)
        self.assertNotEqual(league["championship_model_key"],cup["championship_model_key"])

if __name__ == "__main__": unittest.main()
