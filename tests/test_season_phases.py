from kenny.kte.season_phases import (
    season_phase_for_matchdays,
    season_phase_for_progress,
)
import pytest


@pytest.mark.parametrize(
    ("progress", "expected"),
    [
        (0, 1), (9.999, 1), (10, 2), (24.999, 2),
        (25, 3), (49.999, 3), (50, 4), (64.999, 4),
        (65, 5), (89.999, 5), (90, 6), (100, 6),
    ],
)
def test_six_season_phase_boundaries(progress, expected):
    assert season_phase_for_progress(progress) == expected


def test_matchday_phase_uses_real_competition_calendar():
    assert season_phase_for_matchdays(3, 38) == 1
    assert season_phase_for_matchdays(4, 38) == 2
    assert season_phase_for_matchdays(19, 38) == 4
    assert season_phase_for_matchdays(31, 38) == 6
    assert season_phase_for_matchdays(17, 34) == 4


@pytest.mark.parametrize("progress", [-0.1, 100.1, float("nan"), float("inf")])
def test_invalid_progress_is_rejected(progress):
    with pytest.raises(ValueError):
        season_phase_for_progress(progress)


def test_invalid_matchday_counts_are_rejected():
    with pytest.raises(ValueError, match="total_matchdays_must_be_positive"):
        season_phase_for_matchdays(0, 0)
    with pytest.raises(ValueError, match="completed_matchdays_out_of_range"):
        season_phase_for_matchdays(39, 38)
