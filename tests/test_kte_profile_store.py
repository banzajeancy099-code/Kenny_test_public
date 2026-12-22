import unittest

from kte.identity import KTEScope, IdentityError
from kte.progressive_engine import KTEProgressiveEngine
from kte.profile_store import KTEChronologyRebuildRequired, KTEProfileRevisionRequired


def scope():
    return KTEScope("IT1", "Italy Serie A", "SERIE_A", "league", "2023-24",
                    "2023/24", "59", "Genoa", "bzzoiro")


def match(event_id, kickoff, home_goals=1, away_goals=0):
    return {"championship_id": "IT1", "competition_id": "SERIE_A", "season_id": "2023-24",
            "event_id": event_id, "home_team_id": "59", "away_team_id": "10",
            "home_team_name": "Genoa", "away_team_name": "Inter",
            "home_goals": home_goals, "away_goals": away_goals, "kickoff_utc": kickoff}


class ProgressiveProfileStoreTests(unittest.TestCase):
    def test_incremental_append_and_identical_retry_are_idempotent(self):
        engine = KTEProgressiveEngine()
        s = scope()
        first = engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], s)
        second = engine.prepare_team_batch([match("m2", "2023-08-26T16:30:00Z")], s)
        retry = engine.prepare_team_batch([match("m2", "2023-08-26T16:30:00Z")], s)
        self.assertEqual(first["profile_summary"]["matches_recorded"], 1)
        self.assertEqual(second["profile_summary"]["matches_recorded"], 2)
        self.assertEqual(retry["profile_update"]["events_added"], 0)
        self.assertEqual(retry["profile_update"]["identical_duplicates_ignored"], 1)

    def test_changed_existing_event_requires_explicit_revision(self):
        engine = KTEProgressiveEngine()
        s = scope()
        engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], s)
        with self.assertRaisesRegex(KTEProfileRevisionRequired, "event_revision_required"):
            engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z", 2, 0)], s)

    def test_late_event_requires_rebuild_without_mutating_profile(self):
        engine = KTEProgressiveEngine()
        s = scope()
        engine.prepare_team_batch([match("m2", "2023-08-26T16:30:00Z")], s)
        with self.assertRaisesRegex(KTEChronologyRebuildRequired, "late_events_require_rebuild"):
            engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], s)
        self.assertEqual(engine.profiles.summary(s)["matches_recorded"], 1)

    def test_unknown_scores_are_kept_but_excluded_from_totals(self):
        engine = KTEProgressiveEngine()
        s = scope()
        row = match("m1", "2023-08-19T16:30:00Z")
        row["home_goals"] = None
        result = engine.prepare_team_batch([row], s)
        summary = result["profile_summary"]
        self.assertEqual(summary["matches_recorded"], 1)
        self.assertEqual(summary["matches_with_unknown_scores"], 1)
        self.assertEqual(summary["points"], 0)
        self.assertEqual(summary["wins"] + summary["draws"] + summary["losses"], 0)

    def test_profile_state_is_not_training_or_persistence(self):
        engine = KTEProgressiveEngine()
        result = engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], scope())
        self.assertFalse(result["training_started"])
        self.assertFalse(result["profile_summary"]["persistent_storage"])


if __name__ == "__main__":
    unittest.main()
