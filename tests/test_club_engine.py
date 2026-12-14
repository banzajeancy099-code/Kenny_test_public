from datetime import UTC, datetime

import pytest

from kenny.domain.models import CompetitionKind, Match
from kenny.kte.club_engine import (
    TacticalObservation,
    admit_tactical_observations,
    build_club_timeline,
    detect_trajectory_changes,
)


def game(mid, day, home="A", away="B", hg=1, ag=0, *, status="finished", kind=CompetitionKind.LEAGUE):
    return Match(
        mid, "league-1", "2023-2024", home, away,
        datetime(2023, 8, day, 15, tzinfo=UTC), kind, status, hg, ag,
    )


def test_timeline_tracks_points_goals_and_form_match_by_match():
    rows = [
        game("m1", 1, hg=2, ag=0),
        game("m2", 2, home="C", away="A", hg=1, ag=1),
        game("m3", 3, hg=0, ag=3),
    ]
    timeline = build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")
    team_a = [r for r in timeline if r.team_id == "A"]
    assert [r.points_total for r in team_a] == [3, 4, 4]
    assert [r.goals_for_total for r in team_a] == [2, 3, 3]
    assert [r.goals_against_total for r in team_a] == [0, 1, 4]
    assert [r.form for r in team_a] == [("W",), ("W", "D"), ("W", "D", "L")]


def test_simultaneous_matches_do_not_contaminate_each_other():
    rows = [
        game("m1", 1, home="A", away="B", hg=4, ag=0),
        game("m2", 1, home="C", away="D", hg=0, ag=3),
        game("m3", 2, home="A", away="C", hg=1, ag=1),
    ]
    timeline = build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")
    target = next(r for r in timeline if r.match_id == "m3" and r.team_id == "A")
    assert target.matches_played == 2
    assert target.points_total == 4


def test_only_league_matches_are_counted():
    rows = [
        game("league", 1, hg=2, ag=0),
        game("cup", 2, hg=9, ag=0, kind=CompetitionKind.CUP),
        game("friendly", 3, hg=9, ag=0, kind=CompetitionKind.FRIENDLY),
    ]
    timeline = build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")
    assert {r.match_id for r in timeline} == {"league"}


def test_schedule_phases_require_exact_complete_fixture_count():
    rows = [game("m1", 1), game("m2", 2), game("m3", 3)]
    complete = build_club_timeline(
        rows, competition_id="league-1", season_id="2023-2024",
        expected_fixture_count=3,
    )
    incomplete = build_club_timeline(
        rows, competition_id="league-1", season_id="2023-2024",
        expected_fixture_count=4,
    )
    assert {r.season_phase for r in complete} == {"season_start", "post_midseason", "season_end"}
    assert all(r.season_phase is None and r.season_progress is None for r in incomplete)


def test_upcoming_fixture_contributes_to_phase_calendar_not_club_results():
    rows = [
        game("played", 1),
        game("upcoming", 2, status="scheduled", hg=None, ag=None),
    ]
    timeline = build_club_timeline(
        rows, competition_id="league-1", season_id="2023-2024",
        expected_fixture_count=2,
    )
    assert len(timeline) == 2
    assert all(r.matches_played == 1 for r in timeline)
    assert all(r.season_progress == 0.0 for r in timeline)


def test_finished_match_without_score_is_rejected():
    with pytest.raises(ValueError, match="finished_match_missing_final_score"):
        build_club_timeline(
            [game("bad", 1, hg=None, ag=None)],
            competition_id="league-1", season_id="2023-2024",
        )


def test_duplicate_match_ids_are_rejected():
    with pytest.raises(ValueError, match="duplicate_match_id"):
        build_club_timeline(
            [game("same", 1), game("same", 2)],
            competition_id="league-1", season_id="2023-2024",
        )


def test_same_team_cannot_have_two_simultaneous_matches():
    rows = [
        game("m1", 1, home="A", away="B"),
        game("m2", 1, home="A", away="C"),
    ]
    with pytest.raises(ValueError, match="team_has_multiple_simultaneous_fixtures"):
        build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")


def test_trend_engine_compares_adjacent_windows_and_does_not_claim_causality():
    rows = []
    for day in range(1, 7):
        rows.append(game(f"m{day}", day, home="A", away=f"X{day}", hg=0 if day <= 3 else 3, ag=0))
    timeline = build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")
    changes = detect_trajectory_changes(timeline, window_size=3, minimum_ppm_delta=0.5)
    assert changes
    assert changes[-1].direction == "improving"
    assert changes[-1].previous_matches == changes[-1].recent_matches == 3


def test_tactical_labels_are_never_accepted_without_certification_and_evidence():
    observation = TacticalObservation(
        match_id="m1", team_id="A", labels=("low_block",),
        evidence={"line_height": 30.0, "defensive_actions_x": 25.0},
        source="provider-x", observed_at=datetime(2023, 8, 1, 15, tzinfo=UTC),
        certified=False,
    )
    result = admit_tactical_observations([observation])
    assert not result.accepted
    assert result.rejected[0][1] == "tactical_source_not_certified"


def test_tactical_labels_need_multiple_evidence_fields_and_known_vocabulary():
    base = dict(
        match_id="m1", team_id="A", evidence={"line_height": 30.0},
        source="provider-x", observed_at=datetime(2023, 8, 1, 15, tzinfo=UTC),
        certified=True,
    )
    insufficient = TacticalObservation(labels=("low_block",), **base)
    unknown = TacticalObservation(
        labels=("low_block", "mind_reading"), **{**base, "evidence": {"a": 1, "b": 2}}
    )
    result = admit_tactical_observations([insufficient, unknown])
    assert [reason for _, reason in result.rejected] == [
        "at_least_two_evidence_fields_required", "unknown_or_missing_tactical_label"
    ]


def test_certified_tactical_observation_is_preserved_not_reinferred():
    observation = TacticalObservation(
        match_id="m1", team_id="A", labels=("low_block", "counter_attack"),
        evidence={"line_height": 31.0, "recoveries_deep": 8},
        source="audited-event-feed", observed_at=datetime(2023, 8, 1, 15, tzinfo=UTC),
        certified=True,
    )
    result = admit_tactical_observations([observation])
    assert result.accepted == (observation,)
    assert not result.rejected


def test_timeline_exposes_pre_match_state_without_using_current_result():
    rows = [
        game("m1", 1, home="A", away="B", hg=3, ag=0),
        game("m2", 2, home="A", away="C", hg=1, ag=1),
    ]
    timeline = build_club_timeline(rows, competition_id="league-1", season_id="2023-2024")
    first = next(row for row in timeline if row.match_id == "m1" and row.team_id == "A")
    second = next(row for row in timeline if row.match_id == "m2" and row.team_id == "A")
    # Les champs historiques post-match restent disponibles pour l'analyse rétrospective.
    assert first.points_total == 3
    # Les champs pré-match excluent toujours le résultat de la rencontre cible.
    assert first.pre_match_matches_played == 0
    assert first.pre_match_points_total == 0
    assert first.pre_match_goals_for_total == 0
    assert first.pre_match_form == ()
    assert second.pre_match_matches_played == 1
    assert second.pre_match_points_total == 3
    assert second.pre_match_goals_for_total == 3
