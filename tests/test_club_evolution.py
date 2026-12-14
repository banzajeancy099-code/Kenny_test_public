from datetime import UTC, datetime

from kenny.kte.longitudinal_engines import PlayerMatchContribution, Provenance
from kenny.kte.club_evolution import (
    CoachTenure, FinancialFact, PlayerAbsence, PlayerRoleMatch,
    SquadRegistration, build_club_evolution_report,
)

DECISION = datetime(2024, 8, 1, tzinfo=UTC)
P = Provenance("audited-document", datetime(2024, 1, 1, tzinfo=UTC),
               datetime(2024, 1, 2, tzinfo=UTC), True, "v1")


def dt(day):
    return datetime(2024, 7, day, tzinfo=UTC)


def test_report_tracks_coach_absences_depth_roles_and_finances_separately():
    coaches = [CoachTenure("L1", "C1", "coach-A", dt(1), None, P, "2024/25")]
    absences = [PlayerAbsence("L1", "2024/25", "C1", "P2", dt(10), dt(25), "injury", P)]
    registrations = [
        SquadRegistration("L1", "2024/25", "C1", "P1", "defender", dt(1), None, P),
        SquadRegistration("L1", "2024/25", "C1", "P2", "defender", dt(1), None, P),
        SquadRegistration("L1", "2024/25", "C1", "P3", "forward", dt(1), None, P),
    ]
    roles = [
        PlayerRoleMatch("L1", "2024/25", "C1", "P1", "M1", dt(20), "defender", 90, True, P),
        PlayerRoleMatch("L1", "2024/25", "C1", "P3", "M1", dt(20), "forward", 65, True, P),
    ]
    finances = [
        FinancialFact("L1", "2024/25", "C1", "debt", 1000000, "EUR", dt(1), P, "annual-report-2024"),
        FinancialFact("L1", "2024/25", "C1", "transfer_spend", 500000, "EUR", dt(1), P, "annual-report-2024"),
        FinancialFact("L1", "2024/25", "C1", "debt", 200000, "USD", dt(1), P, "filing-usd"),
    ]
    contribution = PlayerMatchContribution(
        "P1", "C1", "M1", dt(20), 90, True, 1, 1, 4, 2, 3, 5,
        0.7, 0.3, "provider-x", "provider-x", P,
        competition_id="L1", competition_kind="league", season_id="2024/25",
    )
    report = build_club_evolution_report(
        competition_id="L1", season_id="2024/25", club_id="C1",
        decision_time=DECISION, coaches=coaches, absences=absences,
        registrations=registrations, role_matches=roles,
        player_contributions=[contribution], financial_facts=finances,
    )
    assert report.coaches[0].coach_id == "coach-A"
    assert report.squad_depth[0].registered_players == 3
    assert report.squad_depth[0].available_players == 2
    assert report.squad_depth[0].unavailable_players == 1
    assert {row.role for row in report.role_usage} == {"defender", "forward"}
    assert report.player_contributions[0].player_id == "P1"
    assert report.player_contributions[0].minutes == 90
    assert report.player_contributions[0].xg_by_provider == {"provider-x": 0.7}
    assert len(report.financial_summaries) == 2
    eur = next(row for row in report.financial_summaries if row.currency == "EUR")
    assert eur.amounts_by_type["debt"] == (1000000,)
    assert eur.amounts_by_type["transfer_spend"] == (500000,)
    assert len(eur.facts) == 2


def test_uncertified_and_future_published_facts_are_excluded():
    bad = Provenance("unverified", P.observed_at, P.available_at, False, "v1")
    coach = CoachTenure("L1", "C1", "coach-X", dt(1), None, bad, "2024/25")
    role = PlayerRoleMatch("L1", "2024/25", "C1", "P1", "M1", dt(20), "midfielder", 90, True, bad)
    report = build_club_evolution_report(
        competition_id="L1", season_id="2024/25", club_id="C1",
        decision_time=DECISION, coaches=[coach], role_matches=[role],
    )
    assert not report.coaches
    assert not report.role_usage
    assert "coach_history" in report.missing_sections
    assert "player_roles_and_minutes" in report.missing_sections


def test_competition_scope_prevents_cross_league_mix():
    coach_a = CoachTenure("L1", "C1", "coach-A", dt(1), None, P, "2024/25")
    coach_b = CoachTenure("L2", "C1", "coach-B", dt(1), None, P, "2024/25")
    report = build_club_evolution_report(
        competition_id="L1", season_id="2024/25", club_id="C1",
        decision_time=DECISION, coaches=[coach_a, coach_b],
    )
    assert [row.coach_id for row in report.coaches] == ["coach-A"]


def test_squad_depth_uses_certified_fixture_calendar_without_role_data():
    registrations = [
        SquadRegistration("L1", "2024/25", "C1", "P1", "defender", dt(1), None, P),
        SquadRegistration("L1", "2024/25", "C1", "P2", "forward", dt(1), None, P),
    ]
    absences = [
        PlayerAbsence("L1", "2024/25", "C1", "P2", dt(10), dt(25), "injury", P)
    ]
    report = build_club_evolution_report(
        competition_id="L1", season_id="2024/25", club_id="C1",
        decision_time=DECISION, registrations=registrations, absences=absences,
        league_fixtures=[("M-depth", dt(20), P)],
    )
    assert len(report.squad_depth) == 1
    assert report.squad_depth[0].match_id == "M-depth"
    assert report.squad_depth[0].registered_players == 2
    assert report.squad_depth[0].available_players == 1
    assert report.squad_depth[0].unavailable_players == 1
    assert report.role_usage == ()
    assert "player_roles_and_minutes" in report.missing_sections
