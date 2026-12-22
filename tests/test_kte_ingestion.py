import unittest
from kte.identity import IdentityError, KTEScope, KTEProgressiveRegistry
from kte.ingestion import build_team_match_rows

def make_scope(team_id="59", team_name="Genoa", competition_id="SERIE_A", competition_type="league"):
    return KTEScope("IT1", "Italy Serie A", competition_id, competition_type,
                    "2023-24", "2023/24", team_id, team_name, "bzzoiro")

def fixture():
    return {"championship_id":"IT1","competition_id":"SERIE_A","season_id":"2023-24",
            "event_id":"m1","home_team_id":"59","away_team_id":"10",
            "home_team_name":"Genoa","away_team_name":"Inter",
            "home_goals":1,"away_goals":2,"kickoff_utc":"2023-08-19T16:30:00Z"}

class TeamIngestionTests(unittest.TestCase):
    def test_home_team_perspective(self):
        scope=make_scope(); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        row=build_team_match_rows([fixture()],scope,registry)[0]
        self.assertEqual((row["kte_venue"],row["kte_goals_for"],row["kte_goals_against"],row["kte_points"],row["kte_result"]),("home",1,2,0,"L"))
        self.assertEqual(row["kte_opponent_id"],"10")

    def test_away_team_perspective_for_same_fixture(self):
        scope=make_scope("10","Inter"); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        row=build_team_match_rows([fixture()],scope,registry)[0]
        self.assertEqual((row["kte_venue"],row["kte_goals_for"],row["kte_goals_against"],row["kte_points"],row["kte_result"]),("away",2,1,3,"W"))
        self.assertEqual(row["kte_opponent_id"],"59")

    def test_missing_goals_remain_null(self):
        scope=make_scope(); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        row=fixture(); row["home_goals"]=None
        result=build_team_match_rows([row],scope,registry)[0]
        self.assertIsNone(result["kte_goals_for"]); self.assertIsNone(result["kte_points"])

    def test_absent_goal_fields_remain_null(self):
        scope=make_scope(); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        row=fixture(); row.pop("home_goals"); row.pop("away_goals")
        result=build_team_match_rows([row],scope,registry)[0]
        self.assertIsNone(result["kte_goals_for"]); self.assertIsNone(result["kte_goals_against"])

    def test_wrong_team_scope_is_rejected(self):
        scope=make_scope("777","Other"); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        with self.assertRaisesRegex(IdentityError,"no_rows_for_team_scope"): build_team_match_rows([fixture()],scope,registry)

    def test_neutral_or_both_sides_identity_is_rejected(self):
        scope=make_scope(); registry=KTEProgressiveRegistry(); registry.register_team(scope)
        row=fixture(); row["away_team_id"]="59"
        with self.assertRaisesRegex(IdentityError,"team_not_exactly_one_side"): build_team_match_rows([row],scope,registry)

if __name__ == "__main__": unittest.main()
