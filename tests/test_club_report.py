from datetime import UTC, datetime

from kenny.kte.club_evolution import CoachTenure, SquadRegistration
from kenny.kte.club_longitudinal_memory import ClubSeasonSnapshot
from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.club_report import build_complete_club_longitudinal_report

NOW = datetime(2026, 12, 1, tzinfo=UTC)
P = Provenance("audit", datetime(2026, 1, 1, tzinfo=UTC),
               datetime(2026, 1, 2, tzinfo=UTC), True, "v1")


def test_complete_report_keeps_history_and_current_season_separate():
    snapshots = [
        ClubSeasonSnapshot("L1", "C1", "2023/24", 0, 30, 40, 35, 25, 8, P),
        ClubSeasonSnapshot("L1", "C1", "2024/25", 1, 30, 45, 40, 24, 6, P),
        ClubSeasonSnapshot("L1", "C1", "2025/26", 2, 30, 50, 42, 20, 4, P),
    ]
    coach = CoachTenure("L1", "C1", "coach-A",
                        datetime(2026, 7, 1, tzinfo=UTC), None, P, "2026/27")
    registration = SquadRegistration(
        "L1", "2026/27", "C1", "P-current", "forward",
        datetime(2026, 7, 1, tzinfo=UTC), None, P,
    )
    report = build_complete_club_longitudinal_report(
        competition_id="L1", club_id="C1", decision_time=NOW,
        season_snapshots=snapshots, coaches=[coach],
        registrations=[registration],
        league_fixtures=[("current-match", datetime(2026, 8, 1, tzinfo=UTC), P)],
    )
    assert report.historical_memory is not None
    assert len(report.historical_memory.snapshots) == 3
    assert len(report.historical_season_reports) == 3
    assert report.current_season_report is not None
    assert report.current_season_report.season_id == "2026/27"
    assert report.current_season_report.coaches[0].coach_id == "coach-A"
    assert report.current_season_report.squad_depth[0].match_id == "current-match"
    assert report.current_season_report.squad_depth[0].registered_players == 1


def test_report_rejects_current_season_inside_historical_period():
    import pytest
    with pytest.raises(ValueError, match="current_season_must_be_separate_from_history"):
        build_complete_club_longitudinal_report(
            competition_id="L1", club_id="C1", decision_time=NOW,
            season_snapshots=[], current_season="2025/26",
        )
