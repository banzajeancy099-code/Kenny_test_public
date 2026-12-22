import json
import unittest

from kte.identity import KTEScope
from kte.progressive_engine import KTEProgressiveEngine
from kte.profile_archive import export_profile, restore_profile, KTEProfileArchiveError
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
        summary = engine.prepare_team_batch([row], s)["profile_summary"]
        self.assertEqual(summary["matches_recorded"], 1)
        self.assertEqual(summary["matches_with_unknown_scores"], 1)
        self.assertEqual(summary["points"], 0)
        self.assertEqual(summary["wins"] + summary["draws"] + summary["losses"], 0)

    def test_profile_state_is_not_training_or_persistence(self):
        result = KTEProgressiveEngine().prepare_team_batch(
            [match("m1", "2023-08-19T16:30:00Z")], scope())
        self.assertFalse(result["training_started"])
        self.assertFalse(result["profile_summary"]["persistent_storage"])

    def test_timezone_offsets_are_compared_as_instants(self):
        engine, s = KTEProgressiveEngine(), scope()
        engine.prepare_team_batch([match("later", "2023-08-19T18:00:00+02:00")], s)
        with self.assertRaises(KTEChronologyRebuildRequired):
            engine.prepare_team_batch([match("earlier", "2023-08-19T15:30:00Z")], s)

    def test_naive_kickoff_is_rejected_without_mutation(self):
        engine, s = KTEProgressiveEngine(), scope()
        with self.assertRaisesRegex(ValueError, "kickoff_must_include_timezone"):
            engine.prepare_team_batch([match("naive", "2023-08-19T16:30:00")], s)
        self.assertEqual(engine.profiles.summary(s)["matches_recorded"], 0)

    def test_archive_round_trip_restores_into_memory(self):
        source, s = KTEProgressiveEngine(), scope()
        source.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z"),
                                   match("m2", "2023-08-26T16:30:00Z")], s)
        archive = export_profile(source.profiles, s)
        target = KTEProgressiveEngine()
        restored = restore_profile(target.profiles, s, archive)
        self.assertEqual(restored["events_restored"], 2)
        self.assertEqual(target.profiles.summary(s)["matches_recorded"], 2)
        self.assertFalse(restored["persistent_storage"])

    def test_archive_digest_tampering_is_rejected(self):
        engine, s = KTEProgressiveEngine(), scope()
        engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], s)
        envelope = json.loads(export_profile(engine.profiles, s))
        envelope["events"][0]["home_goals"] = 99
        with self.assertRaisesRegex(KTEProfileArchiveError, "archive_digest_mismatch"):
            restore_profile(KTEProgressiveEngine().profiles, s, json.dumps(envelope))

    def test_archive_scope_mismatch_is_rejected(self):
        engine, s = KTEProgressiveEngine(), scope()
        engine.prepare_team_batch([match("m1", "2023-08-19T16:30:00Z")], s)
        other = KTEScope("IT1", "Italy Serie A", "SERIE_A", "league", "2023-24",
                         "2023/24", "10", "Inter", "bzzoiro")
        with self.assertRaisesRegex(KTEProfileArchiveError, "archive_scope_mismatch"):
            restore_profile(KTEProgressiveEngine().profiles, other, export_profile(engine.profiles, s))


if __name__ == "__main__":
    unittest.main()
