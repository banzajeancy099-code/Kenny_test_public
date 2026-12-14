"""Assemblage reproductible du rapport longitudinal complet d'un club KTE.

Les trois saisons historiques restent distinctes du suivi de la saison courante.
Le rapport assemble des composants descriptifs et conserve les sections manquantes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from .club_evolution import (
    ClubEvolutionReport, CoachTenure, FinancialFact, PlayerAbsence,
    PlayerRoleMatch, SquadRegistration, build_club_evolution_report,
)
from .club_longitudinal_memory import (
    ClubLongitudinalMemory, ClubSeasonSnapshot, build_club_longitudinal_memory,
)
from .longitudinal_engines import PlayerMatchContribution, Provenance, TransferEvent
from .tactical_behavior import (
    ClubTacticalProfile, TacticalBehaviorObservation, TacticalContextEvent,
    build_club_tactical_profile,
)
from .transfer_impact import (
    ClubPerformanceObservation, TransferImpactReport, build_transfer_impact_reports,
)


@dataclass(frozen=True, slots=True)
class CompleteClubLongitudinalReport:
    competition_id: str
    club_id: str
    historical_memory: ClubLongitudinalMemory | None
    historical_season_reports: tuple[ClubEvolutionReport, ...]
    historical_tactical_profiles: tuple[ClubTacticalProfile, ...]
    transfer_reports: tuple[TransferImpactReport, ...]
    current_season_report: ClubEvolutionReport | None
    current_season_tactical_profile: ClubTacticalProfile | None
    missing_sections: tuple[str, ...]
    interpretation: str = "reproducible_descriptive_record; no causal attribution"


def build_complete_club_longitudinal_report(
    *,
    competition_id: str,
    club_id: str,
    decision_time: datetime,
    season_snapshots: Sequence[ClubSeasonSnapshot],
    coaches: Sequence[CoachTenure] = (),
    absences: Sequence[PlayerAbsence] = (),
    registrations: Sequence[SquadRegistration] = (),
    role_matches: Sequence[PlayerRoleMatch] = (),
    player_contributions: Sequence[PlayerMatchContribution] = (),
    financial_facts: Sequence[FinancialFact] = (),
    league_fixtures: Sequence[tuple[str, datetime, Provenance]] = (),
    tactical_observations: Sequence[TacticalBehaviorObservation] = (),
    tactical_events: Sequence[TacticalContextEvent] = (),
    transfers: Sequence[TransferEvent] = (),
    player_matches: Sequence[PlayerMatchContribution] = (),
    club_matches: Sequence[ClubPerformanceObservation] = (),
    historical_seasons: Sequence[str] = ("2023/24", "2024/25", "2025/26"),
    current_season: str | None = "2026/27",
) -> CompleteClubLongitudinalReport:
    """Assemble les preuves d'un club sans fusionner championnats/saisons.

    Les saisons historiques alimentent la mémoire comparative. La saison
    courante est un bloc de suivi séparé et ne modifie pas les références
    historiques. Les rapports ne remplacent pas les preuves sources.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    if not competition_id.strip() or not club_id.strip():
        raise ValueError("competition_and_club_required")
    if current_season is not None and current_season in historical_seasons:
        raise ValueError("current_season_must_be_separate_from_history")

    relevant_snapshots = [
        row for row in season_snapshots
        if row.competition_id == competition_id and row.club_id == club_id
    ]
    memories = build_club_longitudinal_memory(
        relevant_snapshots, decision_time, expected_seasons=historical_seasons
    )
    memory = memories[0] if memories else None

    historical_reports = tuple(
        build_club_evolution_report(
            competition_id=competition_id, season_id=season, club_id=club_id,
            decision_time=decision_time, coaches=coaches, absences=absences,
            registrations=registrations, role_matches=role_matches,
            player_contributions=player_contributions, financial_facts=financial_facts,
            league_fixtures=league_fixtures,
        )
        for season in historical_seasons
    )
    historical_tactics = tuple(
        build_club_tactical_profile(
            tactical_observations, tactical_events, decision_time,
            competition_id=competition_id, season_id=season, club_id=club_id,
        )
        for season in historical_seasons
    )

    transfer_reports_all = build_transfer_impact_reports(
        transfers, player_matches, club_matches, decision_time
    )
    transfer_reports = tuple(
        report for report in transfer_reports_all
        if report.competition_id == competition_id
        and (report.from_club_id == club_id or report.to_club_id == club_id)
    )

    current_report = None
    current_tactics = None
    if current_season is not None:
        current_report = build_club_evolution_report(
            competition_id=competition_id, season_id=current_season, club_id=club_id,
            decision_time=decision_time, coaches=coaches, absences=absences,
            registrations=registrations, role_matches=role_matches,
            player_contributions=player_contributions, financial_facts=financial_facts,
            league_fixtures=league_fixtures,
        )
        current_tactics = build_club_tactical_profile(
            tactical_observations, tactical_events, decision_time,
            competition_id=competition_id, season_id=current_season, club_id=club_id,
        )

    missing = set()
    if memory is None:
        missing.add("historical_season_performance")
    elif memory.seasons_missing:
        missing.add("one_or_more_historical_seasons")
    if not transfer_reports:
        missing.add("documented_transfer_impact")
    if not any(profile.observations for profile in historical_tactics):
        missing.add("historical_tactical_observations")
    if all(not report.coaches for report in historical_reports):
        missing.add("historical_coach_history")
    if all(not report.absences for report in historical_reports):
        missing.add("historical_injuries_and_absences")
    if all(not report.role_usage for report in historical_reports):
        missing.add("historical_player_roles_and_minutes")
    if all(not report.player_contributions for report in historical_reports):
        missing.add("historical_player_match_contributions")
    if all(not report.financial_summaries for report in historical_reports):
        missing.add("historical_documented_finances_and_debt")

    return CompleteClubLongitudinalReport(
        competition_id, club_id, memory, historical_reports,
        historical_tactics, transfer_reports, current_report, current_tactics,
        tuple(sorted(missing)),
    )
