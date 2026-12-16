from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.longitudinal_engines import (
    ClubFactorObservation, InMatchEvent, LeagueMatchObservation,
    PlayerMatchContribution, Provenance, TransferEvent,
    admissible_before, admit_in_match_events, assess_club_factors,
    build_championship_profiles, build_player_profiles, build_transfer_ledger,\n    admissible_for_target_match, prematch_cutoff,
)

T = datetime(2024, 1, 10, 12, tzinfo=UTC)
P = Provenance("audited-feed", datetime(2024, 1, 1, tzinfo=UTC),
               datetime(2024, 1, 2, tzinfo=UTC), True, "v1")


def test_temporal_gate_requires_publication_before_decision():
    assert admissible_before(P, T)
    assert not admissible_before(P, datetime(2024, 1, 2, tzinfo=UTC))
    untrusted = Provenance("feed", P.observed_at, P.available_at, False, "v1")
    assert not admissible_before(untrusted, T)


def test_transfer_ledger_filters_uncertified_and_future_events():
    good = TransferEvent("p1", "A", "B", datetime(2024, 1, 3, tzinfo=UTC),
                         "permanent", "fee unknown", P)
    future = TransferEvent("p2", "A", "C", datetime(2024, 2, 3, tzinfo=UTC),
                           "loan", None, P)
    assert build_transfer_ledger([future, good], T) == (good,)


def test_player_profiles_keep_xg_sources_separate_and_filter_future():
    row = PlayerMatchContribution(
        "p1", "A", "m1", datetime(2024, 1, 3, tzinfo=UTC), 90, True,
        1, 0, 3, 2, 1, 4, 0.4, 0.2, "provider-a", "provider-a", P,
        competition_id="league-A", competition_kind="league", season_id="2023/24")
    later = PlayerMatchContribution(
        "p1", "A", "m2", datetime(2024, 1, 11, tzinfo=UTC), 90, True,
        2, 0, 4, 2, 1, 4, 0.7, 0.3, "provider-b", "provider-b", P,
        competition_id="league-A", competition_kind="league", season_id="2023/24")
    profile, = build_player_profiles([row, later], T)
    assert profile.matches == 1 and profile.goals == 1
    assert profile.xg_by_provider == {"provider-a": 0.4}


def test_xg_without_provider_is_rejected():
    with pytest.raises(ValueError, match="xg_provider_required"):
        PlayerMatchContribution(
            "p1", "A", "m1", datetime(2024, 1, 3, tzinfo=UTC), 90, True,
            0, 0, None, None, None, None, 0.2, None, None, None, P)


def test_championship_profiles_are_independent():
    rows = [
        LeagueMatchObservation("league-A", "2023-24", "m1",
            datetime(2024, 1, 3, tzinfo=UTC), 2, 1, P),
        LeagueMatchObservation("league-B", "2023-24", "m2",
            datetime(2024, 1, 3, tzinfo=UTC), 0, 0, P),
    ]
    profiles = build_championship_profiles(rows, T)
    assert len(profiles) == 2
    assert profiles[0].competition_id != profiles[1].competition_id


def test_club_factor_is_not_claimed_as_cause():
    obs = ClubFactorObservation("A", "coach_change", "coach-2",
        datetime(2024, 1, 3, tzinfo=UTC), P)
    assessment, = assess_club_factors([obs], "A", T)
    assert assessment.interpretation == "observed_factor_not_proven_cause"


def test_in_match_events_are_sorted_and_scoped():
    rows = [
        InMatchEvent("m1", "A", "second_half", 70, "substitution", "p2", P),
        InMatchEvent("m1", "A", "first_half", 20, "shot", 1.0, P),
        InMatchEvent("m2", "B", "first_half", 10, "goal", None, P),
    ]
    admitted = admit_in_match_events(rows, "m1", T)
    assert [x.minute for x in admitted] == [20, 70]


def test_naive_timestamps_are_rejected():
    with pytest.raises(ValueError, match="decision_time_must_be_timezone_aware"):
        admissible_before(P, datetime(2024, 1, 10))

def test_player_profiles_are_separated_by_competition_and_season_and_exclude_cups():
    def contribution(match, competition, season, kind, goals):
        return PlayerMatchContribution(
            "p1", "A", match, datetime(2024, 1, 3, tzinfo=UTC), 90, True,
            goals, 0, 2, 1, 1, 3, 0.2, 0.1, "xg-A", "xa-A", P,
            competition_id=competition, competition_kind=kind, season_id=season,
        )
    rows = [
        contribution("league-a-1", "league-A", "2023/24", "league", 1),
        contribution("league-b-1", "league-B", "2023/24", "league", 2),
        contribution("league-a-2", "league-A", "2024/25", "league", 3),
        contribution("cup-1", "league-A", "2023/24", "cup", 9),
        contribution("friendly-1", "league-A", "2023/24", "friendly", 8),
    ]
    profiles = build_player_profiles(rows, T)
    assert len(profiles) == 3
    by_scope = {(p.competition_id, p.season_id): p for p in profiles}
    assert by_scope[("league-A", "2023/24")].goals == 1
    assert by_scope[("league-B", "2023/24")].goals == 2
    assert by_scope[("league-A", "2024/25")].goals == 3


def test_player_profiles_reject_untyped_or_unscoped_match_rows():
    row = PlayerMatchContribution(
        "p1", "A", "m-untyped", datetime(2024, 1, 3, tzinfo=UTC), 90, True,
        4, 0, 3, 2, 1, 4, 0.4, 0.2, "provider-a", "provider-a", P,
    )
    assert build_player_profiles([row], T) == ()



def test_target_match_uses_strict_three_hour_information_cutoff():
    kickoff = datetime(2024, 1, 10, 18, tzinfo=UTC)
    cutoff = prematch_cutoff(kickoff)
    before = Provenance("feed", cutoff - timedelta(seconds=1),
                        cutoff - timedelta(seconds=1), True, "v1")
    exactly_at_cutoff = Provenance("feed", cutoff, cutoff, True, "v1")
    after_cutoff = Provenance("feed", cutoff, cutoff + timedelta(seconds=1), True, "v1")

    assert cutoff == datetime(2024, 1, 10, 15, tzinfo=UTC)
    assert admissible_for_target_match(before, kickoff)
    assert not admissible_for_target_match(exactly_at_cutoff, kickoff)
    assert not admissible_for_target_match(after_cutoff, kickoff)


def test_target_match_cutoff_rejects_uncertified_or_naive_kickoff():
    kickoff = datetime(2024, 1, 10, 18, tzinfo=UTC)
    uncertified = Provenance("feed", P.observed_at, P.available_at, False, "v1")
    assert not admissible_for_target_match(uncertified, kickoff)
    with pytest.raises(ValueError, match="target_kickoff_must_be_timezone_aware"):
        prematch_cutoff(datetime(2024, 1, 10, 18))
