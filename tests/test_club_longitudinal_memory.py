from datetime import datetime, timezone, timedelta

import pytest

from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.club_longitudinal_memory import (
    ClubSeasonSnapshot, build_club_longitudinal_memory,
)


NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def prov(available=NOW - timedelta(days=1), certified=True):
    return Provenance("audit-source", available, available, certified, "v1")


def snap(season, order, points, *, competition="league-a", club="club-1", p=None):
    return ClubSeasonSnapshot(
        competition, club, season, order, 10, points, 15, 10, 5, p or prov()
    )


def test_memory_compares_seasons_and_keeps_descriptive_label():
    rows = [snap("2023/24", 0, 10), snap("2024/25", 1, 20), snap("2025/26", 2, 15)]
    result = build_club_longitudinal_memory(rows, NOW)
    assert len(result) == 1
    assert [x.points_per_match_change for x in result[0].transitions] == [1.0, -0.5]
    assert all(x.status == "descriptive_change_not_causal" for x in result[0].transitions)


def test_competitions_never_mix():
    rows = [snap("2023/24", 0, 10, competition="A"), snap("2023/24", 0, 30, competition="B")]
    result = build_club_longitudinal_memory(rows, NOW)
    assert {x.competition_id for x in result} == {"A", "B"}
    assert [x.snapshots[0].points for x in result] == [10, 30]


def test_future_or_uncertified_snapshots_are_excluded_and_missing_reported():
    future = prov(NOW + timedelta(days=1))
    rows = [snap("2023/24", 0, 10), snap("2024/25", 1, 20, p=future),
            snap("2025/26", 2, 30, p=prov(certified=False))]
    result = build_club_longitudinal_memory(rows, NOW)
    assert len(result) == 1
    assert result[0].seasons_missing == ("2024/25", "2025/26")
    assert result[0].transitions == ()


def test_duplicate_season_is_rejected():
    with pytest.raises(ValueError, match="duplicate_club_competition_season"):
        build_club_longitudinal_memory(
            [snap("2023/24", 0, 10), snap("2023/24", 0, 11)], NOW
        )


def test_zero_match_denominator_stays_null():
    row = ClubSeasonSnapshot("A", "C", "2023/24", 0, 0, 10, 2, 1, 3, prov())
    result = build_club_longitudinal_memory([row], NOW)
    assert result[0].snapshots[0].matches_played == 0

def test_current_season_is_not_added_to_historical_memory():
    rows = [
        snap("2023/24", 0, 10),
        snap("2024/25", 1, 20),
        snap("2025/26", 2, 30),
        snap("2026/27", 3, 40),
    ]
    memory, = build_club_longitudinal_memory(rows, NOW)
    assert [row.season_id for row in memory.snapshots] == ["2023/24", "2024/25", "2025/26"]
    assert "2026/27" not in memory.seasons_missing
    assert len(memory.transitions) == 2
