"""Faits documentés sur l'évolution d'un club : staff, effectif, rôles et finances.

Les sorties sont descriptives. Chaque fait doit être certifié et publié avant
l'instant de décision. Les montants ne sont jamais additionnés entre devises.
Aucun accès réseau, base de données, Neon ou cotes.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Mapping, Sequence

from .longitudinal_engines import PlayerMatchContribution, Provenance, admissible_before


def _aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name}_must_be_timezone_aware")


def _required(value: str, name: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name}_required")


@dataclass(frozen=True, slots=True)
class CoachTenure:
    competition_id: str
    club_id: str
    coach_id: str
    started_at: datetime
    ended_at: datetime | None
    provenance: Provenance
    season_id: str

    def __post_init__(self) -> None:
        for name in ("competition_id", "club_id", "coach_id", "season_id"):
            _required(getattr(self, name), name)
        _aware(self.started_at, "started_at")
        if self.ended_at is not None:
            _aware(self.ended_at, "ended_at")
            if self.ended_at < self.started_at:
                raise ValueError("coach_tenure_end_before_start")


@dataclass(frozen=True, slots=True)
class PlayerAbsence:
    competition_id: str
    season_id: str
    club_id: str
    player_id: str
    starts_at: datetime
    ends_at: datetime | None
    category: str
    provenance: Provenance

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "club_id", "player_id", "category"):
            _required(getattr(self, name), name)
        _aware(self.starts_at, "starts_at")
        if self.ends_at is not None:
            _aware(self.ends_at, "ends_at")
            if self.ends_at < self.starts_at:
                raise ValueError("absence_end_before_start")
        if self.category not in {"injury", "suspension", "personal", "other", "unknown"}:
            raise ValueError("invalid_absence_category")


@dataclass(frozen=True, slots=True)
class SquadRegistration:
    competition_id: str
    season_id: str
    club_id: str
    player_id: str
    role: str
    registered_at: datetime
    deregistered_at: datetime | None
    provenance: Provenance

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "club_id", "player_id", "role"):
            _required(getattr(self, name), name)
        _aware(self.registered_at, "registered_at")
        if self.deregistered_at is not None:
            _aware(self.deregistered_at, "deregistered_at")
            if self.deregistered_at < self.registered_at:
                raise ValueError("registration_end_before_start")


@dataclass(frozen=True, slots=True)
class PlayerRoleMatch:
    competition_id: str
    season_id: str
    club_id: str
    player_id: str
    match_id: str
    kickoff: datetime
    role: str
    minutes: int
    started: bool
    provenance: Provenance
    competition_kind: str = "league"

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "club_id", "player_id", "match_id", "role"):
            _required(getattr(self, name), name)
        _aware(self.kickoff, "kickoff")
        if self.minutes < 0 or self.minutes > 130:
            raise ValueError("minutes_out_of_range")
        if self.competition_kind not in {"league", "cup", "friendly", "international"}:
            raise ValueError("invalid_competition_kind")


@dataclass(frozen=True, slots=True)
class FinancialFact:
    competition_id: str
    season_id: str
    club_id: str
    fact_type: str
    amount: float
    currency: str
    effective_at: datetime
    provenance: Provenance
    document_reference: str

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "club_id", "fact_type", "currency", "document_reference"):
            _required(getattr(self, name), name)
        _aware(self.effective_at, "effective_at")
        if not isfinite(self.amount) or self.amount < 0:
            raise ValueError("financial_amount_must_be_finite_and_nonnegative")
        if self.fact_type not in {
            "transfer_spend", "transfer_income", "wage_bill", "debt",
            "revenue", "operating_cost", "other_documented",
        }:
            raise ValueError("unsupported_financial_fact_type")


@dataclass(frozen=True, slots=True)
class PlayerContributionSummary:
    player_id: str
    matches: int
    minutes: int
    starts: int
    goals: int
    assists: int
    shots: int | None
    key_passes: int | None
    chances_created: int | None
    duels_won: int | None
    xg_by_provider: Mapping[str, float]
    xa_by_provider: Mapping[str, float]
    missing_fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RoleUsage:
    role: str
    player_count: int
    minutes: int
    starts: int
    share_of_recorded_minutes: float | None


@dataclass(frozen=True, slots=True)
class SquadDepthObservation:
    match_id: str
    kickoff: datetime
    registered_players: int
    available_players: int
    unavailable_players: int
    available_by_role: Mapping[str, int]


@dataclass(frozen=True, slots=True)
class FinancialSummary:
    currency: str
    amounts_by_type: Mapping[str, tuple[float, ...]]
    fact_counts_by_type: Mapping[str, int]
    facts: tuple[FinancialFact, ...]
    document_references: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ClubEvolutionReport:
    competition_id: str
    season_id: str
    club_id: str
    coaches: tuple[CoachTenure, ...]
    absences: tuple[PlayerAbsence, ...]
    squad_depth: tuple[SquadDepthObservation, ...]
    role_usage: tuple[RoleUsage, ...]
    player_contributions: tuple[PlayerContributionSummary, ...]
    financial_summaries: tuple[FinancialSummary, ...]
    missing_sections: tuple[str, ...]
    interpretation: str = "documented_longitudinal_evidence_only; no causal attribution"


def build_club_evolution_report(
    *,
    competition_id: str,
    season_id: str,
    club_id: str,
    decision_time: datetime,
    coaches: Sequence[CoachTenure] = (),
    absences: Sequence[PlayerAbsence] = (),
    registrations: Sequence[SquadRegistration] = (),
    role_matches: Sequence[PlayerRoleMatch] = (),
    player_contributions: Sequence[PlayerMatchContribution] = (),
    financial_facts: Sequence[FinancialFact] = (),
    league_fixtures: Sequence[tuple[str, datetime, Provenance]] = (),
) -> ClubEvolutionReport:
    """Construit un rapport staff/absences/profondeur/rôles/finances par saison.

    Les inscriptions et absences servent à mesurer la profondeur à chaque
    match observé. Les faits manquants restent signalés, jamais estimés.
    """
    _required(competition_id, "competition_id")
    _required(season_id, "season_id")
    _required(club_id, "club_id")
    _aware(decision_time, "decision_time")

    coach_rows = tuple(sorted((
        row for row in coaches
        if row.competition_id == competition_id and row.club_id == club_id
        and row.season_id == season_id
        and row.started_at < decision_time and admissible_before(row.provenance, decision_time)
    ), key=lambda row: (row.started_at, row.coach_id)))

    absence_rows = tuple(sorted((
        row for row in absences
        if row.competition_id == competition_id and row.season_id == season_id
        and row.club_id == club_id and row.starts_at < decision_time
        and admissible_before(row.provenance, decision_time)
    ), key=lambda row: (row.starts_at, row.player_id)))

    registration_rows = [
        row for row in registrations
        if row.competition_id == competition_id and row.season_id == season_id
        and row.club_id == club_id and row.registered_at < decision_time
        and admissible_before(row.provenance, decision_time)
    ]
    valid_absences = [
        row for row in absence_rows
        if row.category in {"injury", "suspension", "personal", "other", "unknown"}
    ]

    match_time_set = {
        (row.match_id, row.kickoff) for row in role_matches
        if row.competition_id == competition_id and row.season_id == season_id
        and row.competition_kind == "league"
        and row.club_id == club_id and row.kickoff < decision_time
        and admissible_before(row.provenance, decision_time)
    }
    # Calendrier certifié indépendant des statistiques de rôle : la profondeur
    # peut ainsi être observée même si les données de minutes/rôles manquent.
    for match_id, kickoff, provenance in league_fixtures:
        _required(match_id, "fixture_match_id")
        _aware(kickoff, "fixture_kickoff")
        if kickoff < decision_time and admissible_before(provenance, decision_time):
            match_time_set.add((match_id, kickoff))
    match_times = sorted(match_time_set)
    depth_rows = []
    for match_id, kickoff in match_times:
        active = [
            row for row in registration_rows
            if row.registered_at <= kickoff
            and (row.deregistered_at is None or kickoff < row.deregistered_at)
        ]
        unavailable = {
            row.player_id for row in valid_absences
            if row.starts_at <= kickoff and (row.ends_at is None or kickoff < row.ends_at)
        }
        available = [row for row in active if row.player_id not in unavailable]
        by_role: dict[str, int] = defaultdict(int)
        for row in available:
            by_role[row.role] += 1
        depth_rows.append(SquadDepthObservation(
            match_id, kickoff, len({row.player_id for row in active}),
            len({row.player_id for row in available}),
            len({row.player_id for row in active} & unavailable),
            dict(sorted(by_role.items())),
        ))

    role_groups: dict[str, list[PlayerRoleMatch]] = defaultdict(list)
    for row in role_matches:
        if (
            row.competition_id == competition_id and row.season_id == season_id
            and row.competition_kind == "league"
            and row.club_id == club_id and row.kickoff < decision_time
            and admissible_before(row.provenance, decision_time)
        ):
            role_groups[row.role].append(row)
    total_minutes = sum(row.minutes for rows in role_groups.values() for row in rows)
    role_usage = tuple(
        RoleUsage(
            role, len({row.player_id for row in rows}),
            sum(row.minutes for row in rows), sum(row.started for row in rows),
            (sum(row.minutes for row in rows) / total_minutes) if total_minutes else None,
        )
        for role, rows in sorted(role_groups.items())
    )

    contribution_groups: dict[str, list[PlayerMatchContribution]] = defaultdict(list)
    for row in player_contributions:
        if (
            row.competition_id == competition_id and row.season_id == season_id
            and row.competition_kind == "league" and row.club_id == club_id
            and row.kickoff < decision_time
            and admissible_before(row.provenance, decision_time)
        ):
            contribution_groups[row.player_id].append(row)

    def optional_sum(rows: list[PlayerMatchContribution], field: str) -> int | None:
        values = [getattr(row, field) for row in rows]
        return sum(values) if values and all(value is not None for value in values) else None

    contribution_summaries = []
    for player_id, rows in sorted(contribution_groups.items()):
        xg: dict[str, float] = defaultdict(float)
        xa: dict[str, float] = defaultdict(float)
        for row in rows:
            if row.xg is not None:
                xg[row.xg_provider] += row.xg
            if row.xa is not None:
                xa[row.xa_provider] += row.xa
        missing_fields = tuple(
            field for field in ("shots", "key_passes", "chances_created", "duels_won")
            if optional_sum(rows, field) is None
        )
        contribution_summaries.append(PlayerContributionSummary(
            player_id, len(rows), sum(row.minutes for row in rows),
            sum(row.starts for row in rows), sum(row.goals for row in rows),
            sum(row.assists for row in rows), optional_sum(rows, "shots"),
            optional_sum(rows, "key_passes"), optional_sum(rows, "chances_created"),
            optional_sum(rows, "duels_won"), dict(xg), dict(xa), missing_fields,
        ))

    finance_groups: dict[str, list[FinancialFact]] = defaultdict(list)
    for row in financial_facts:
        if (
            row.competition_id == competition_id and row.season_id == season_id
            and row.club_id == club_id and row.effective_at <= decision_time
            and admissible_before(row.provenance, decision_time)
        ):
            finance_groups[row.currency].append(row)
    finance_summaries = []
    for currency, rows in sorted(finance_groups.items()):
        amounts: dict[str, list[float]] = defaultdict(list)
        counts: dict[str, int] = defaultdict(int)
        for row in rows:
            amounts[row.fact_type].append(row.amount)
            counts[row.fact_type] += 1
        finance_summaries.append(FinancialSummary(
            currency, {key: tuple(values) for key, values in sorted(amounts.items())},
            dict(sorted(counts.items())), tuple(sorted(rows, key=lambda row: (row.effective_at, row.fact_type, row.document_reference))),
            tuple(sorted({row.document_reference for row in rows})),
        ))

    missing = []
    if not coach_rows:
        missing.append("coach_history")
    if not absence_rows:
        missing.append("injuries_and_absences")
    if not registration_rows:
        missing.append("squad_registration_and_depth")
    if not role_usage:
        missing.append("player_roles_and_minutes")
    if not contribution_summaries:
        missing.append("player_match_contributions")
    if not finance_summaries:
        missing.append("documented_finances_and_debt")

    return ClubEvolutionReport(
        competition_id, season_id, club_id, coach_rows, absence_rows,
        tuple(depth_rows), role_usage, tuple(contribution_summaries), tuple(finance_summaries), tuple(missing),
    )
