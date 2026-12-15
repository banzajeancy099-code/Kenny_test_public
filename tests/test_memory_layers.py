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


from kenny.kte.memory_layers import build_club_season_facts
from kenny.kte.club_longitudinal_memory import ClubSeasonSnapshot
from kenny.kte.knowledge_engine import build_knowledge_snapshot


def test_club_season_facts_feed_historical_knowledge_and_keep_current_separate():
    rows = [
        ClubSeasonSnapshot("league-a", "club-1", "2023/24", 0, 30, 60, 45, 30, 5, P),
        ClubSeasonSnapshot("league-a", "club-1", "2024/25", 1, 30, 45, 40, 35, 8, P),
        ClubSeasonSnapshot("league-a", "club-1", "2025/26", 2, 30, 75, 60, 25, 2, P),
        ClubSeasonSnapshot("league-a", "club-1", "2026/27", 3, 12, 24, 20, 12, 4, P),
    ]
    facts = build_club_season_facts(rows, NOW)
    observations = adapt_memory_facts(facts, NOW)
    snapshot = build_knowledge_snapshot(observations, NOW)

    ppm = [item for item in snapshot.knowledge
           if item.dimension == "club.points_per_match"]
    assert [item.season_id for item in ppm] == ["2023/24", "2024/25", "2025/26"]
    assert [round(item.numeric_mean, 3) for item in ppm] == [2.0, 1.5, 2.5]
    assert [change.numeric_mean_delta for change in snapshot.changes
            if change.dimension == "club.points_per_match"] == [-0.5, 1.0]

    current = [item for item in snapshot.knowledge
               if item.dimension == "club.current_tracking.points_per_match"]
    assert len(current) == 1
    assert current[0].season_id == "2026/27"
    assert not any(change.to_season == "2026/27" for change in snapshot.changes)


def test_club_facts_preserve_nulls_and_reject_wrong_season_order():
    row = ClubSeasonSnapshot("league-a", "club-1", "2023/24", 0, 0,
                             None, None, None, None, P)
    assert build_club_season_facts([row], NOW) == (
        MemoryFact("club:league-a:club-1:2023/24:matches_played",
                   "league-a", "club", "club-1", "matches_played",
                   "2023/24", 0, 0, P),
    )
    wrong = ClubSeasonSnapshot("league-a", "club-1", "2024/25", 0, 10,
                               20, 10, 5, 4, P)
    with pytest.raises(ValueError, match="club_season_order_mismatch"):
        build_club_season_facts([wrong], NOW)


def test_club_facts_never_merge_different_competitions_or_clubs():
    rows = [
        ClubSeasonSnapshot("league-a", "club-1", "2023/24", 0, 10, 20, 10, 5, 4, P),
        ClubSeasonSnapshot("league-b", "club-1", "2023/24", 0, 10, 30, 10, 5, 3, P),
        ClubSeasonSnapshot("league-a", "club-2", "2023/24", 0, 10, 40, 10, 5, 2, P),
    ]
    result = build_knowledge_snapshot(
        adapt_memory_facts(build_club_season_facts(rows, NOW), NOW), NOW
    )
    assert {(x.competition_id, x.scope_id) for x in result.knowledge} == {
        ("league-a", "club-1"), ("league-b", "club-1"), ("league-a", "club-2")
    }


from kenny.kte.memory_layers import build_club_evolution_facts
from kenny.kte.club_evolution import (
    CoachTenure, PlayerAbsence, FinancialFact, FinancialSummary, ClubEvolutionReport,
    PlayerRoleMatch,
)
from kenny.kte.longitudinal_engines import PlayerMatchContribution, TransferEvent
from kenny.kte.tactical_behavior import TacticalBehaviorObservation


def test_club_evolution_adapter_connects_staff_absences_finance_roles_players_transfers_and_tactics():
    kickoff = NOW - timedelta(days=10)
    coach = CoachTenure("league-a", "club-1", "coach-1", kickoff-timedelta(days=30),
                        None, P, "2023/24")
    absence = PlayerAbsence("league-a", "2023/24", "club-1", "player-1",
                            kickoff-timedelta(days=3), kickoff+timedelta(days=2),
                            "injury", P)
    finance = FinancialFact("league-a", "2023/24", "club-1", "debt", 1000.0,
                            "EUR", kickoff-timedelta(days=2), P, "annual-report-2024")
    report = ClubEvolutionReport(
        "league-a", "2023/24", "club-1", (coach,), (absence,), (), (), (),
        (FinancialSummary("EUR", {"debt": (1000.0,)}, {"debt": 1},
                          (finance,), ("annual-report-2024",)),), ()
    )
    role = PlayerRoleMatch("league-a", "2023/24", "club-1", "player-1",
                           "match-1", kickoff, "striker", 90, True, P)
    contribution = PlayerMatchContribution(
        "player-1", "club-1", "match-1", kickoff, 90, True, 1, 0,
        3, 1, 2, 4, 0.4, 0.2, "provider-a", "provider-a", P,
        "league-a", "league", "2023/24"
    )
    transfer = TransferEvent("player-1", "club-old", "club-1", kickoff-timedelta(days=5),
                             "permanent", None, P)
    tactical = TacticalBehaviorObservation(
        "league-a", "2023/24", "match-1", "club-1", "club-2", kickoff,
        30, "open_play", "low_block", {"defensive_line_height": 35}, P
    )
    facts = build_club_evolution_facts(
        [report], NOW, role_matches=[role], player_matches=[contribution],
        transfers=[transfer], tactical_observations=[tactical],
    )
    dims = {f.dimension for f in facts}
    assert "staff.coach_tenure" in dims
    assert "availability.absence.injury" in dims
    assert "finance.debt.EUR" in dims
    assert "role.striker.minutes" in dims
    assert "contribution.goals" in dims
    assert "contribution.xg.provider-a" in dims
    assert "transfer.recorded" in dims
    assert "tactics.behavior.low_block" in dims
    assert all(f.season_id == "2023/24" and f.season_order == 0 for f in facts)
    observations = adapt_memory_facts(facts, NOW)
    assert {x.scope_type for x in observations} == {"club", "player"}


def test_club_evolution_adapter_keeps_current_tracking_and_never_invents_null_metrics():
    kickoff = NOW - timedelta(days=2)
    contribution = PlayerMatchContribution(
        "player-1", "club-1", "match-1", kickoff, 90, True, 0, 0,
        None, None, None, None, None, None, None, None, P,
        "league-a", "league", "2026/27"
    )
    facts = build_club_evolution_facts([], NOW, player_matches=[contribution])
    assert all(f.dimension.startswith("current_tracking.") for f in facts)
    assert not any(f.dimension == "current_tracking.contribution.shots" for f in facts)
    assert all(f.season_id == "2026/27" and f.season_order == 3 for f in facts)


from kenny.kte.transfer_impact import (
    ClubPerformanceObservation, build_transfer_impact_reports,
)


def test_certified_transfer_impact_enters_memory_only_with_comparable_same_season_windows():
    transfer_at = NOW - timedelta(days=14)
    event = TransferEvent("player-1", "club-old", "club-1", transfer_at,
                          "permanent", "documented", P)
    player_rows = []
    club_rows = []
    for index in range(4):
        before_kickoff = transfer_at - timedelta(days=7*(4-index))
        after_kickoff = transfer_at + timedelta(days=7*(index+1))
        player_rows.append(PlayerMatchContribution(
            "player-1", "club-old", f"old-{index}", before_kickoff, 45, False,
            0, 0, 1, 0, 0, 1, 0.1, 0.0, "provider-a", "provider-a",
            P, "league-a", "league", "2023/24"
        ))
        player_rows.append(PlayerMatchContribution(
            "player-1", "club-1", f"new-{index}", after_kickoff, 90, True,
            1, 0, 3, 1, 2, 4, 0.3, 0.1, "provider-a", "provider-a",
            P, "league-a", "league", "2023/24"
        ))
        club_rows.append(ClubPerformanceObservation(
            "league-a", "2023/24", "club-1", f"club-before-{index}",
            before_kickoff, 1, 1, 1, P
        ))
        club_rows.append(ClubPerformanceObservation(
            "league-a", "2023/24", "club-1", f"club-after-{index}",
            after_kickoff, 3, 2, 0, P
        ))
    reports = build_transfer_impact_reports(
        [event], player_rows, club_rows, NOW, window_size=4, minimum_window=3
    )
    assert len(reports) == 1
    assert reports[0].player_status == "comparable_windows_available"
    assert reports[0].club_status == "comparable_windows_available"
    facts = build_club_evolution_facts(
        [], NOW, transfers=[event], transfer_reports=reports,
        player_matches=player_rows, club_matches=club_rows,
    )
    dimensions = {fact.dimension for fact in facts}
    assert "transfer_impact.goals.before" in dimensions
    assert "transfer_impact.goals.after" in dimensions
    assert "transfer_impact.club.points_per_match.delta" in dimensions
    assert all(fact.season_id == "2023/24" for fact in facts)
