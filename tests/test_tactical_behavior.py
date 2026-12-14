from datetime import UTC, datetime

from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.tactical_behavior import (
    TacticalBehaviorObservation, TacticalContextEvent,
    admit_tactical_behavior_observations, build_club_tactical_profile,
    reconstruct_tactical_changes,
)

DECISION = datetime(2024, 2, 1, tzinfo=UTC)
PROOF = Provenance(
    "certified-tracking-provider",
    datetime(2024, 1, 1, tzinfo=UTC),
    datetime(2024, 1, 2, tzinfo=UTC),
    True,
    "tactical-v1",
)


def observation(minute, behavior, evidence=None, provenance=PROOF, opponent="B"):
    required = {
        "low_block": {"defensive_line_height": "low", "deep_defensive_actions": 12},
        "open_game": {"combined_shots": 18, "transition_attacks": 9},
        "protective_defending": {"score_state": "leading", "defensive_actions_after_lead": 7},
    }
    return TacticalBehaviorObservation(
        "league-A", "2023-24", "match-1", "A", opponent,
        datetime(2024, 1, 10, tzinfo=UTC), minute, "first_half" if minute < 45 else "second_half",
        behavior, evidence if evidence is not None else required[behavior], provenance,
    )


def test_only_certified_and_behavior_supported_observations_are_admitted():
    incomplete = observation(10, "low_block", {"defensive_line_height": "low"})
    uncertified = Provenance("feed", PROOF.observed_at, PROOF.available_at, False, "v1")
    untrusted = observation(20, "open_game", provenance=uncertified)
    result = admit_tactical_behavior_observations([incomplete, untrusted], DECISION)
    assert not result.accepted
    assert {reason for _, reason in result.rejected} == {
        "behavior_specific_evidence_incomplete",
        "source_not_certified_or_not_yet_available",
    }


def test_reconstructs_change_after_goal_and_halftime_without_claiming_cause():
    rows = [observation(30, "open_game"), observation(60, "protective_defending")]
    events = [
        TacticalContextEvent("league-A", "match-1", 45, "half_time", None, None, PROOF),
        TacticalContextEvent("league-A", "match-1", 50, "goal", "A", "1-0", PROOF),
    ]
    changes = reconstruct_tactical_changes(rows, events, DECISION)
    assert len(changes) == 1
    assert changes[0].context_events == ("half_time", "goal")
    assert changes[0].score_context == ("1-0",)
    assert changes[0].interpretation == "observed_sequence_not_proven_cause"


def test_profile_compares_behavior_by_opponent_and_keeps_missing_explicit():
    rows = [
        observation(10, "low_block", opponent="B"),
        observation(20, "open_game", opponent="B"),
        observation(30, "protective_defending", opponent="C"),
    ]
    profile = build_club_tactical_profile(
        rows, [], DECISION, competition_id="league-A", season_id="2023-24", club_id="A"
    )
    assert profile.observations == 3
    assert profile.opponent_comparisons[0].opponent_id == "B"
    assert profile.opponent_comparisons[0].behavior_counts["low_block"] == 1
    assert profile.missing_behaviors == ()


def test_profile_is_scoped_to_competition_and_season():
    other = TacticalBehaviorObservation(
        "league-B", "2023-24", "match-2", "A", "C",
        datetime(2024, 1, 10, tzinfo=UTC), 20, "first_half", "low_block",
        {"defensive_line_height": "low", "deep_defensive_actions": 4}, PROOF,
    )
    profile = build_club_tactical_profile(
        [other], [], DECISION, competition_id="league-A", season_id="2023-24", club_id="A"
    )
    assert profile.observations == 0
