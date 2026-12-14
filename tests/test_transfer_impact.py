from datetime import datetime, timezone, timedelta

from kenny.kte.longitudinal_engines import (
    PlayerMatchContribution, Provenance, TransferEvent,
)
from kenny.kte.transfer_impact import (
    ClubPerformanceObservation, build_transfer_impact_reports,
)

UTC = timezone.utc
T0 = datetime(2024, 6, 1, tzinfo=UTC)
DECISION = datetime(2025, 1, 1, tzinfo=UTC)


def provenance():
    return Provenance("certified-feed", T0 - timedelta(days=30),
                      T0 - timedelta(days=29), True, "v1")


def transfer():
    return TransferEvent("p1", "old", "new", T0, "permanent", None, provenance())


def evidence_for(kickoff):
    observed = kickoff + timedelta(hours=2)
    available = kickoff + timedelta(hours=3)
    return Provenance("certified-feed", observed, available, True, "v1")


def player(club, index, goals, minutes=90):
    kickoff = T0 + timedelta(days=index * 7)
    if club == "old":
        kickoff = T0 - timedelta(days=(5-index) * 7 + 1)
    return PlayerMatchContribution(
        "p1", club, f"{club}-{index}", kickoff, minutes, True, goals, 0,
        2, 1, 1, 3, 0.2, 0.1, "xg-A", "xa-A", evidence_for(kickoff), "league-A", "league"
    )


def club(club_id, index, points, before=False):
    kickoff = T0 - timedelta(days=(5-index)*7+1) if before else T0 + timedelta(days=index*7)
    return ClubPerformanceObservation(
        "league-A", "2023/24" if before else "2024/25", club_id,
        f"{club_id}-{index}", kickoff, points, points, 1, evidence_for(kickoff)
    )


def test_transfer_impact_compares_player_and_new_club_windows():
    players = [player("old", i, 0) for i in range(4)] + [player("new", i, 1) for i in range(4)]
    clubs = [club("new", i, 1, True) for i in range(4)] + [club("new", i, 3) for i in range(4)]
    report, = build_transfer_impact_reports(
        [transfer()], players, clubs, DECISION, window_size=4, minimum_window=3
    )
    assert report.player_status == "comparable_windows_available"
    assert report.club_status == "comparable_windows_available"
    assert report.player_before.goals == 0
    assert report.player_after.goals == 4
    assert report.club_before.points_per_match == 1
    assert report.club_after.points_per_match == 3
    assert "no causal attribution" in report.interpretation


def test_future_and_uncertified_transfer_are_excluded():
    p = provenance()
    bad = TransferEvent("p2", "old", "new", T0, "loan", None,
                        Provenance(p.source, p.observed_at, p.available_at, False, p.definition_version))
    assert build_transfer_impact_reports([bad], [], [], DECISION) == ()


def test_insufficient_sample_is_reported_not_filled():
    report, = build_transfer_impact_reports(
        [transfer()], [player("new", 0, 1)], [], DECISION,
        window_size=5, minimum_window=3
    )
    assert report.player_status == "insufficient_player_window"
    assert report.club_status == "insufficient_club_window"

def test_club_transfer_windows_exclude_cup_and_friendly_observations():
    league_rows = [club("new", i, 2, before=True) for i in range(4)]
    league_rows += [club("new", i, 3) for i in range(4)]
    cup = ClubPerformanceObservation(
        "league-A", "2023/24", "new", "cup-extra",
        T0 + timedelta(days=60), 0, 20, 0, evidence_for(T0 + timedelta(days=60)),
        competition_kind="cup",
    )
    friendly = ClubPerformanceObservation(
        "league-A", "2023/24", "new", "friendly-extra",
        T0 + timedelta(days=61), 0, 30, 0, evidence_for(T0 + timedelta(days=61)),
        competition_kind="friendly",
    )
    report, = build_transfer_impact_reports(
        [transfer()], [], league_rows + [cup, friendly], DECISION,
        window_size=4, minimum_window=3,
    )
    assert report.club_after.matches == 4
    assert report.club_after.goals_for_per_match == 3
