"""Six fixed season phases derived from the certified league calendar.

Progress is the share of official league matchdays completed. The function
does not infer missing fixtures, cup rounds, or friendly matches.
"""
from __future__ import annotations

from math import isfinite


# (phase number, inclusive lower percentage, exclusive upper percentage)
SEASON_PHASE_BOUNDS = (
    (1, 0.0, 10.0),
    (2, 10.0, 25.0),
    (3, 25.0, 50.0),
    (4, 50.0, 65.0),
    (5, 65.0, 90.0),
    (6, 90.0, 100.0000000001),
)


def season_phase_for_progress(progress_percent: float) -> int:
    """Return phase 1..6 for progress in [0, 100] percent."""
    if isinstance(progress_percent, bool) or not isinstance(progress_percent, (int, float)):
        raise ValueError("season_progress_must_be_numeric")
    if not isfinite(progress_percent) or not 0 <= progress_percent <= 100:
        raise ValueError("season_progress_must_be_between_0_and_100")
    for phase, lower, upper in SEASON_PHASE_BOUNDS:
        if lower <= progress_percent < upper:
            return phase
    # The final boundary is inclusive by definition.
    return 6


def season_phase_for_matchdays(completed_matchdays: int, total_matchdays: int) -> int:
    """Map completed official league matchdays to one of the six season phases."""
    if isinstance(completed_matchdays, bool) or not isinstance(completed_matchdays, int):
        raise ValueError("completed_matchdays_must_be_an_integer")
    if isinstance(total_matchdays, bool) or not isinstance(total_matchdays, int):
        raise ValueError("total_matchdays_must_be_an_integer")
    if total_matchdays < 1:
        raise ValueError("total_matchdays_must_be_positive")
    if completed_matchdays < 0 or completed_matchdays > total_matchdays:
        raise ValueError("completed_matchdays_out_of_range")
    return season_phase_for_progress(completed_matchdays / total_matchdays * 100.0)
