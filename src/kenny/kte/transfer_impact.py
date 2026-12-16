"""Mesure descriptive avant/après d'un transfert, sans prétention causale.

Les fenêtres sont basées sur un nombre fixe de matchs et restent séparées
entre impact du joueur et évolution collective du club. Aucune dépendance Neon.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from .longitudinal_engines import (
    PlayerMatchContribution, Provenance, TransferEvent, admissible_before,
)


@dataclass(frozen=True, slots=True)
class ClubPerformanceObservation:
    competition_id: str
    season_id: str
    club_id: str
    match_id: str
    kickoff: datetime
    points: int
    goals_for: int
    goals_against: int
    provenance: Provenance
    competition_kind: str = "league"

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "club_id", "match_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        if self.kickoff.tzinfo is None or self.kickoff.utcoffset() is None:
            raise ValueError("kickoff_must_be_timezone_aware")
        if self.points not in (0, 1, 3):
            raise ValueError("points_must_be_0_1_or_3")
        if self.goals_for < 0 or self.goals_against < 0:
            raise ValueError("goals_must_be_nonnegative")
        if self.competition_kind not in {"league", "cup", "friendly"}:
            raise ValueError("invalid_competition_kind")


@dataclass(frozen=True, slots=True)
class PlayerWindow:
    matches: int
    minutes: int
    starts: int
    goals: int
    assists: int
    goals_per_90: float | None
    assists_per_90: float | None
    shots_per_90: float | None
    xg_by_provider_per_90: dict[str, float]
    xa_by_provider_per_90: dict[str, float]
    missing_fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ClubWindow:
    matches: int
    points_per_match: float | None
    goals_for_per_match: float | None
    goals_against_per_match: float | None
    goal_difference_per_match: float | None
    competition_ids: tuple[str, ...]
    season_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TransferImpactReport:
    competition_id: str | None
    player_id: str
    from_club_id: str | None
    to_club_id: str
    effective_at: datetime
    window_size: int
    player_before: PlayerWindow | None
    player_after: PlayerWindow | None
    club_before: ClubWindow | None
    club_after: ClubWindow | None
    player_status: str
    club_status: str
    interpretation: str


def _player_window(rows: Sequence[PlayerMatchContribution]) -> PlayerWindow:
    minutes = sum(row.minutes for row in rows)
    missing = tuple(
        field for field in ("shots", "key_passes", "chances_created", "duels_won")
        if any(getattr(row, field) is None for row in rows)
    )
    xg: dict[str, float] = {}
    xa: dict[str, float] = {}
    for row in rows:
        if row.xg is not None:
            xg[row.xg_provider] = xg.get(row.xg_provider, 0.0) + row.xg
        if row.xa is not None:
            xa[row.xa_provider] = xa.get(row.xa_provider, 0.0) + row.xa
    divisor = minutes / 90 if minutes else 0
    shots = None if any(row.shots is None for row in rows) else sum(row.shots for row in rows)
    return PlayerWindow(
        len(rows), minutes, sum(row.starts for row in rows),
        sum(row.goals for row in rows), sum(row.assists for row in rows),
        None if not divisor else sum(row.goals for row in rows) / divisor,
        None if not divisor else sum(row.assists for row in rows) / divisor,
        None if not divisor or shots is None else shots / divisor,
        {provider: value / divisor for provider, value in xg.items()} if divisor else {},
        {provider: value / divisor for provider, value in xa.items()} if divisor else {},
        missing,
    )


def _club_window(rows: Sequence[ClubPerformanceObservation]) -> ClubWindow | None:
    if not rows:
        return None
    count = len(rows)
    gf = sum(row.goals_for for row in rows) / count
    ga = sum(row.goals_against for row in rows) / count
    return ClubWindow(
        count, sum(row.points for row in rows) / count, gf, ga, gf - ga,
        tuple(sorted({row.competition_id for row in rows})),
        tuple(sorted({row.season_id for row in rows})),
    )


def build_transfer_impact_reports(
    transfers: Sequence[TransferEvent],
    player_matches: Sequence[PlayerMatchContribution],
    club_matches: Sequence[ClubPerformanceObservation],
    decision_time: datetime,
    *,
    window_size: int = 5,
    minimum_window: int = 3,
) -> tuple[TransferImpactReport, ...]:
    """Compare les N derniers matchs avant/après; résultats descriptifs seulement.

    L'impact joueur compare son ancien club avant le transfert à son nouveau
    club après le transfert. L'évolution collective compare le nouveau club
    avant/après. Seules les publications certifiées et disponibles avant
    decision_time sont admises.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    if window_size < 1 or minimum_window < 1 or minimum_window > window_size:
        raise ValueError("invalid_window_configuration")

    reports = []
    for transfer in sorted(transfers, key=lambda x: (x.effective_at, x.player_id, x.to_club_id)):
        if transfer.effective_at >= decision_time or not admissible_before(transfer.provenance, decision_time):
            continue

        player_rows = [
            row for row in player_matches
            if row.player_id == transfer.player_id
            and row.competition_kind == "league"
            and row.kickoff < decision_time
            and admissible_before(row.provenance, decision_time)
        ]

        club_rows = [
            row for row in club_matches
            if row.club_id == transfer.to_club_id
            and row.competition_kind == "league"
            and row.kickoff < decision_time
            and admissible_before(row.provenance, decision_time)
        ]
        competitions = sorted({row.competition_id for row in club_rows}) or [None]
        for competition_id in competitions:
            scoped_player_rows = [
                row for row in player_rows if row.competition_id == competition_id
            ]
            before_player = sorted(
                [row for row in scoped_player_rows if transfer.from_club_id
                 and row.club_id == transfer.from_club_id and row.kickoff < transfer.effective_at],
                key=lambda row: (row.kickoff, row.match_id),
            )[-window_size:]
            after_player = sorted(
                [row for row in scoped_player_rows
                 if row.club_id == transfer.to_club_id and row.kickoff >= transfer.effective_at],
                key=lambda row: (row.kickoff, row.match_id),
            )[:window_size]
            scoped_club_rows = [
                row for row in club_rows if row.competition_id == competition_id
            ]
            before_club = sorted(
                [row for row in scoped_club_rows if row.kickoff < transfer.effective_at],
                key=lambda row: (row.kickoff, row.match_id),
            )[-window_size:]
            after_club = sorted(
                [row for row in scoped_club_rows if row.kickoff >= transfer.effective_at],
                key=lambda row: (row.kickoff, row.match_id),
            )[:window_size]

            player_ready = len(before_player) >= minimum_window and len(after_player) >= minimum_window
            club_ready = len(before_club) >= minimum_window and len(after_club) >= minimum_window
            reports.append(TransferImpactReport(
                competition_id, transfer.player_id, transfer.from_club_id, transfer.to_club_id,
                transfer.effective_at, window_size,
                _player_window(before_player) if before_player else None,
                _player_window(after_player) if after_player else None,
                _club_window(before_club), _club_window(after_club),
                "comparable_windows_available" if player_ready else "insufficient_player_window",
                "comparable_windows_available" if club_ready else "insufficient_club_window",
                "descriptive_before_after_only; no causal attribution",
            ))
    return tuple(reports)

@dataclass(frozen=True, slots=True)
class CollectiveChangeAssessment:
    """Classification descriptive d'une variation collective, jamais causale."""
    status: str
    points_per_match_delta: float | None
    goal_difference_per_match_delta: float | None
    interpretation: str = "observed_before_after_change_not_causal"


def classify_collective_change(
    before: ClubWindow | None,
    after: ClubWindow | None,
    *,
    minimum_matches: int = 3,
    points_threshold: float = 0.30,
    goal_difference_threshold: float = 0.30,
) -> CollectiveChangeAssessment:
    """Classe positif/neutre/négatif seulement si les deux fenêtres sont suffisantes.

    Les seuils sont des seuils descriptifs configurables, pas une preuve que le
    transfert a causé le changement. Les fenêtres doivent provenir du même
    championnat ; sinon l'évaluation est refusée.
    """
    if minimum_matches < 1 or points_threshold < 0 or goal_difference_threshold < 0:
        raise ValueError("invalid_collective_change_thresholds")
    if before is None or after is None or before.matches < minimum_matches or after.matches < minimum_matches:
        return CollectiveChangeAssessment("insufficient_evidence", None, None)
    if before.competition_ids != after.competition_ids:
        raise ValueError("cross_competition_comparison_rejected")
    if before.points_per_match is None or after.points_per_match is None:
        return CollectiveChangeAssessment("insufficient_evidence", None, None)
    if before.goal_difference_per_match is None or after.goal_difference_per_match is None:
        return CollectiveChangeAssessment("insufficient_evidence", None, None)
    points_delta = after.points_per_match - before.points_per_match
    goal_difference_delta = after.goal_difference_per_match - before.goal_difference_per_match
    if points_delta >= points_threshold and goal_difference_delta >= goal_difference_threshold:
        status = "positive_observed_change"
    elif points_delta <= -points_threshold and goal_difference_delta <= -goal_difference_threshold:
        status = "negative_observed_change"
    else:
        status = "no_material_observed_change"
    return CollectiveChangeAssessment(status, points_delta, goal_difference_delta)
