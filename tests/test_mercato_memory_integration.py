from datetime import UTC, datetime, timedelta

from kenny.kte.knowledge_engine import KnowledgeObservation, build_five_memory_snapshot
from kenny.kte.longitudinal_engines import (
    PlayerMatchContribution, Provenance, TransferEvent,
    build_player_profiles, build_transfer_ledger,
)
from kenny.kte.transfer_impact import (
    ClubPerformanceObservation, _club_window, classify_collective_change,
    build_transfer_impact_reports,
)

DECISION = datetime(2026, 12, 16, tzinfo=UTC)
TRANSFER_AT = datetime(2025, 7, 1, tzinfo=UTC)


def certified_fixture_provenance(at):
    # Certifié uniquement dans le périmètre isolé du test ; aucune écriture Neon.
    return Provenance(
        "synthetic-test-fixture-only", at - timedelta(hours=1),
        at - timedelta(minutes=30), True, "fixture-v1",
    )


def test_synthetic_neon_style_provenance_remains_blocked():
    p = Provenance(
        "synthetic_test", datetime(2026, 1, 1, tzinfo=UTC),
        datetime(2026, 1, 1, 1, tzinfo=UTC), False, "synthetic-v1",
    )
    event = TransferEvent("fake-player", "old", "new", TRANSFER_AT,
                          "permanent", None, p)
    assert build_transfer_ledger([event], DECISION) == ()


def test_player_mercato_and_longitudinal_memories_interact_in_one_snapshot():
    observations = []
    for season, order, minutes, goals, transfers in (
        ("2023/24", 0, 40, 1, 0),
        ("2024/25", 1, 65, 3, 1),
        ("2025/26", 2, 82, 5, 2),
    ):
        p = certified_fixture_provenance(datetime(2026, 1, 1, tzinfo=UTC))
        observations.extend([
            KnowledgeObservation(
                f"{season}-player-minutes", "league-synthetic", "player",
                "synthetic-player", "player.minutes_per_match", season, order,
                minutes, p,
            ),
            KnowledgeObservation(
                f"{season}-transfer-count", "league-synthetic", "club",
                "synthetic-club", "mercato.transfer_count", season, order,
                transfers, p,
            ),
            KnowledgeObservation(
                f"{season}-club-ppm", "league-synthetic", "club",
                "synthetic-club", "club.points_per_match", season, order,
                1.0 + order * 0.4, p,
            ),
        ])
    snapshot = build_five_memory_snapshot(observations, DECISION)
    assert len(snapshot.players) == 3
    assert len(snapshot.mercato) == 3
    assert len(snapshot.clubs) == 3
    assert any(x.dimension == "player.minutes_per_match" for x in snapshot.longitudinal_changes)
    assert any(x.dimension == "mercato.transfer_count" for x in snapshot.longitudinal_changes)
    assert any(x.dimension == "club.points_per_match" for x in snapshot.longitudinal_changes)


def _player_row(club, index, goals):
    kickoff = (TRANSFER_AT - timedelta(days=7 * (4-index))) if club == "old" else (
        TRANSFER_AT + timedelta(days=7 * (index+1))
    )
    return PlayerMatchContribution(
        "synthetic-player", club, f"{club}-{index}", kickoff, 90, True,
        goals, 1 if goals else 0, 3, 2, 2, 4, 0.3, 0.2, "fixture-xg",
        "fixture-xa", certified_fixture_provenance(kickoff),
        "league-synthetic", "league", "2024/25",
    )


def _club_row(index, before, points, gf, ga):
    kickoff = (TRANSFER_AT - timedelta(days=7 * (4-index))) if before else (
        TRANSFER_AT + timedelta(days=7 * (index+1))
    )
    return ClubPerformanceObservation(
        "league-synthetic", "2024/25", "new-club", f"club-{before}-{index}",
        kickoff, points, gf, ga, certified_fixture_provenance(kickoff),
    )


def test_player_engine_and_mercato_ledger_process_transfer_windows():
    p = certified_fixture_provenance(TRANSFER_AT - timedelta(days=2))
    transfer = TransferEvent("synthetic-player", "old", "new-club",
                             TRANSFER_AT, "permanent", None, p)
    ledger = build_transfer_ledger([transfer], DECISION)
    assert len(ledger) == 1

    matches = [_player_row("old", i, 0) for i in range(4)]
    matches += [_player_row("new-club", i, 1) for i in range(4)]
    profiles = build_player_profiles(matches, DECISION)
    assert len(profiles) == 2
    assert sum(x.goals for x in profiles if x.club_id == "new-club") == 4

    clubs = [_club_row(i, True, 1, 1, 2) for i in range(4)]
    clubs += [_club_row(i, False, 3, 2, 0) for i in range(4)]
    report, = build_transfer_impact_reports(
        ledger, matches, clubs, DECISION, window_size=4, minimum_window=3,
    )
    assert report.player_status == "comparable_windows_available"
    assert report.club_status == "comparable_windows_available"
    assert "no causal attribution" in report.interpretation


def test_collective_change_classifier_positive_neutral_negative_and_insufficient():
    positive_before = _club_window([_club_row(i, True, 1, 1, 2) for i in range(4)])
    positive_after = _club_window([_club_row(i, False, 3, 2, 0) for i in range(4)])
    neutral_after = _club_window([_club_row(i, False, 1, 1, 2) for i in range(4)])
    negative_after = _club_window([_club_row(i, False, 0, 0, 3) for i in range(4)])
    assert classify_collective_change(positive_before, positive_after).status == "positive_observed_change"
    assert classify_collective_change(positive_before, neutral_after).status == "no_material_observed_change"
    assert classify_collective_change(positive_before, negative_after).status == "negative_observed_change"
    assert classify_collective_change(positive_before, None).status == "insufficient_evidence"
