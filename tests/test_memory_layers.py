from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.memory_layers import (
    CURRENT_SEASON, HISTORICAL_SEASONS, MemoryFact, SeasonProgress,
    adapt_memory_facts, assert_season_track, season_phase,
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
