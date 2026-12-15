from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.memory_layers import (
    CURRENT_SEASON, HISTORICAL_SEASONS, MemoryFact, SeasonProgress,
    adapt_memory_facts, assert_season_track, season_phase, build_championship_phase_facts,
)
from kenny.kte.longitudinal_engines import Provenance

NOW = datetime(2026, 12, 15, tzinfo=UTC)
P = Provenance("audited", NOW - timedelta(days=1), NOW - timedelta(hours=1), True, "v1")


@pytest.mark.parametrize("completed,scheduled,expected", [
    (0, 38, 1), (3, 38, 1), (4, 38, 2), (10, 38, 3),
    (19, 38, 4), (25, 38, 5), (35, 38, 6), (38, 38, 6),
])
def test_six_season_phases(completed, scheduled, expected):
    assert season_phase(completed, scheduled) == expected


def test_invalid_progress_rejected():
    with pytest.raises(ValueError):
        season_phase(39, 38)
    with pytest.raises(ValueError):
        SeasonProgress("2026/27", 3, 4, 0)


def fact(oid, layer, season, phase=None, entity="club-x"):
    return MemoryFact(oid, "league-x", layer, entity, "sample_metric",
                      season, 0 if season == "2023/24" else 3, 1.0, P, phase)


def test_adapts_four_memory_layers_and_keeps_scopes_separate():
    rows = [
        fact("champ", "championship", "2023/24", 1),
        fact("club", "club", "2023/24"),
        fact("market", "mercato", "2023/24"),
        fact("player", "player", "2023/24", entity="player-x"),
    ]
    result = adapt_memory_facts(rows, NOW)
    assert len(result) == 4
    assert {x.scope_type for x in result} == {"championship", "club", "player"}
    assert {x.dimension.split(".", 1)[0] for x in result} == {
        "championship", "club", "mercato", "player"
    }


def test_championship_requires_phase():
    with pytest.raises(ValueError, match="championship_fact_requires_one_of_six_phases"):
        adapt_memory_facts([fact("bad", "championship", "2023/24")], NOW)


def test_historical_and_current_tracks_are_strictly_separate():
    for season in HISTORICAL_SEASONS:
        assert_season_track(season, "historical")
    assert_season_track(CURRENT_SEASON, "current")
    with pytest.raises(ValueError):
        assert_season_track(CURRENT_SEASON, "historical")
    with pytest.raises(ValueError):
        assert_season_track("2025/26", "current")


def test_uncertified_facts_are_not_adapted():
    bad = Provenance("unverified", NOW, NOW, False, "v1")
    row = MemoryFact("late", "league-x", "club", "club-x", "points",
                     "2023/24", 0, 3.0, bad)
    assert adapt_memory_facts([row], NOW) == ()

from kenny.domain.models import CompetitionKind, Match
from kenny.kte.longitudinal_engines import LeagueMatchObservation


def test_builds_certified_championship_phase_memory_from_league_calendar():
    schedule_provenance = Provenance(
        "official_fixture_calendar", NOW - timedelta(days=10),
        NOW - timedelta(days=9), True, "calendar-v1"
    )
    fixtures = [
        Match(f"m{i}", "league-x", "2023/24", f"h{i}", f"a{i}",
              NOW - timedelta(days=30-i), CompetitionKind.LEAGUE, "finished",
              2, 1)
        for i in range(10)
    ]
    observations = [
        LeagueMatchObservation(
            "league-x", "2023/24", f"m{i}", fixtures[i].kickoff,
            2, 1, P
        )
        for i in range(10)
    ]
    facts = build_championship_phase_facts(
        observations, fixtures, NOW,
        schedule_provenance=schedule_provenance,
        expected_fixture_count=10,
        minimum_matches_per_phase=1,
    )
    assert facts
    assert all(item.layer == "championship" for item in facts)
    assert {item.phase for item in facts} == {1, 2, 3, 4, 5, 6}
    assert all(item.competition_id == "league-x" for item in facts)
    assert any(item.dimension == "goals_per_match" and item.value == 3.0 for item in facts)
    assert any(item.dimension == "over_2_5_frequency" and item.value == 1.0 for item in facts)
    assert all("m" in item.provenance.source for item in facts)


def test_championship_phase_memory_rejects_uncertified_calendar():
    fixtures = [
        Match("m1", "league-x", "2023/24", "h", "a", NOW-timedelta(days=2),
              CompetitionKind.LEAGUE, "finished", 1, 0)
    ]
    bad_schedule = Provenance("calendar", NOW, NOW, False, "v1")
    with pytest.raises(ValueError, match="fixture_calendar_not_certified_before_decision"):
        build_championship_phase_facts(
            [], fixtures, NOW, schedule_provenance=bad_schedule,
            expected_fixture_count=1,
        )


def test_championship_phase_memory_rejects_cup_fixture():
    fixture = Match("cup1", "league-x", "2023/24", "h", "a",
                    NOW-timedelta(days=2), CompetitionKind.CUP, "finished", 1, 0)
    with pytest.raises(ValueError, match="fixture_calendar_must_contain_league_matches_only"):
        build_championship_phase_facts(
            [], [fixture], NOW, schedule_provenance=P, expected_fixture_count=1
        )


def test_under_documented_championship_phase_is_not_learned():
    schedule_provenance = Provenance(
        "calendar", NOW-timedelta(days=5), NOW-timedelta(days=4), True, "v1"
    )
    fixtures = [
        Match(f"m{i}", "league-x", "2023/24", f"h{i}", f"a{i}",
              NOW-timedelta(days=10-i), CompetitionKind.LEAGUE, "finished", 1, 0)
        for i in range(4)
    ]
    observations = [
        LeagueMatchObservation("league-x", "2023/24", "m0", fixtures[0].kickoff, 1, 0, P)
    ]
    facts = build_championship_phase_facts(
        observations, fixtures, NOW, schedule_provenance=schedule_provenance,
        expected_fixture_count=4, minimum_matches_per_phase=2
    )
    assert facts == ()
