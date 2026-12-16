"""Composants KTE longitudinaux : mercato, joueurs, contexte club et championnat.

Ces composants produisent des observations descriptives traçables. Ils ne
prétendent pas établir une causalité, ne complètent jamais les données absentes
et refusent toute observation postérieure à l'instant de décision.
Aucune dépendance réseau, base de données ou source de cotes.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from typing import Iterable, Mapping, Sequence


def _aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name}_must_be_timezone_aware")


def _required(value: str, name: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name}_required")


@dataclass(frozen=True, slots=True)
class Provenance:
    source: str
    observed_at: datetime
    available_at: datetime
    certified: bool
    definition_version: str

    def __post_init__(self) -> None:
        _required(self.source, "source")
        _required(self.definition_version, "definition_version")
        _aware(self.observed_at, "observed_at")
        _aware(self.available_at, "available_at")
        if self.available_at < self.observed_at:
            raise ValueError("availability_before_observation")


def admissible_before(provenance: Provenance, decision_time: datetime) -> bool:
    """Une donnée est utilisable seulement si elle était publiée avant la décision."""
    _aware(decision_time, "decision_time")
    return provenance.certified and provenance.available_at < decision_time


PREMATCH_INFORMATION_MARGIN = timedelta(hours=3)


def prematch_cutoff(target_kickoff: datetime) -> datetime:
    """Instant limite des informations pré-match : trois heures avant le coup d'envoi."""
    _aware(target_kickoff, "target_kickoff")
    return target_kickoff - PREMATCH_INFORMATION_MARGIN


def admissible_for_target_match(
    provenance: Provenance, target_kickoff: datetime
) -> bool:
    """Vérifie la disponibilité certifiée avant la coupure pré-match de trois heures.

    La fonction reçoit le coup d'envoi du match à prédire, pas celui du match
    historique dont provient éventuellement la statistique.
    """
    return admissible_before(provenance, prematch_cutoff(target_kickoff))


@dataclass(frozen=True, slots=True)
class TransferEvent:
    player_id: str
    from_club_id: str | None
    to_club_id: str
    effective_at: datetime
    event_type: str
    conditions: str | None
    provenance: Provenance

    def __post_init__(self) -> None:
        _required(self.player_id, "player_id")
        _required(self.to_club_id, "to_club_id")
        _required(self.event_type, "event_type")
        _aware(self.effective_at, "effective_at")


@dataclass(frozen=True, slots=True)
class TransferImpact:
    player_id: str
    club_id: str
    effective_at: datetime
    status: str
    evidence_count: int
    minutes_before: int
    minutes_after: int
    goals_before: int
    goals_after: int


def build_transfer_ledger(
    events: Sequence[TransferEvent], decision_time: datetime
) -> tuple[TransferEvent, ...]:
    """Registre mercato chronologique, sans accepter les faits pas encore connus."""
    _aware(decision_time, "decision_time")
    accepted = [
        event for event in events
        if event.effective_at <= decision_time
        and admissible_before(event.provenance, decision_time)
    ]
    accepted.sort(key=lambda e: (e.effective_at, e.player_id, e.to_club_id))
    return tuple(accepted)


@dataclass(frozen=True, slots=True)
class PlayerMatchContribution:
    player_id: str
    club_id: str
    match_id: str
    kickoff: datetime
    minutes: int
    starts: bool
    goals: int
    assists: int
    shots: int | None
    key_passes: int | None
    chances_created: int | None
    duels_won: int | None
    xg: float | None
    xa: float | None
    xg_provider: str | None
    xa_provider: str | None
    provenance: Provenance
    competition_id: str | None = None
    competition_kind: str | None = None
    season_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("player_id", "club_id", "match_id"):
            _required(getattr(self, name), name)
        _aware(self.kickoff, "kickoff")
        if self.minutes < 0 or self.minutes > 130:
            raise ValueError("minutes_out_of_range")
        for name in ("goals", "assists"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}_must_be_nonnegative")
        for name in ("shots", "key_passes", "chances_created", "duels_won"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name}_must_be_nonnegative")
        for name in ("xg", "xa"):
            value = getattr(self, name)
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError(f"{name}_invalid")
        if self.competition_id is not None and not self.competition_id.strip():
            raise ValueError("competition_id_required_when_set")
        if self.competition_kind is not None and self.competition_kind not in {"league", "cup", "friendly"}:
            raise ValueError("invalid_competition_kind")
        if self.season_id is not None and not self.season_id.strip():
            raise ValueError("season_id_required_when_set")
        if self.xg is not None and not self.xg_provider:
            raise ValueError("xg_provider_required")
        if self.xa is not None and not self.xa_provider:
            raise ValueError("xa_provider_required")


@dataclass(frozen=True, slots=True)
class PlayerClubProfile:
    player_id: str
    club_id: str
    matches: int
    starts: int
    minutes: int
    goals: int
    assists: int
    shots: int | None
    key_passes: int | None
    chances_created: int | None
    duels_won: int | None
    xg_by_provider: Mapping[str, float]
    xa_by_provider: Mapping[str, float]
    missing_fields: tuple[str, ...]
    competition_id: str | None = None
    competition_kind: str | None = None
    season_id: str | None = None


def build_player_profiles(
    rows: Sequence[PlayerMatchContribution], decision_time: datetime
) -> tuple[PlayerClubProfile, ...]:
    """Agrège uniquement les matchs et publications connus avant decision_time."""
    _aware(decision_time, "decision_time")
    groups: dict[tuple[str, str, str | None, str | None], list[PlayerMatchContribution]] = defaultdict(list)
    for row in rows:
        if row.kickoff >= decision_time or not admissible_before(row.provenance, decision_time):
            continue
        # Un profil d'entraînement doit être explicitement rattaché à une
        # saison et à un championnat. Les coupes, amicaux et lignes non typées
        # sont exclus plutôt que supposés être des matchs de championnat.
        if (
            row.competition_kind != "league"
            or not row.competition_id
            or not row.season_id
        ):
            continue
        groups[(row.player_id, row.club_id, row.competition_id, row.season_id)].append(row)

    profiles = []
    for (player_id, club_id, competition_id, season_id), items in sorted(
        groups.items(), key=lambda item: tuple("" if value is None else value for value in item[0])
    ):
        def sum_optional(field: str) -> int | None:
            vals = [getattr(x, field) for x in items]
            return sum(vals) if all(v is not None for v in vals) else None

        xg: dict[str, float] = defaultdict(float)
        xa: dict[str, float] = defaultdict(float)
        for item in items:
            if item.xg is not None:
                xg[item.xg_provider] += item.xg
            if item.xa is not None:
                xa[item.xa_provider] += item.xa
        missing = tuple(
            field for field in ("shots", "key_passes", "chances_created", "duels_won")
            if sum_optional(field) is None
        )
        profiles.append(PlayerClubProfile(
            player_id, club_id, len(items), sum(x.starts for x in items),
            sum(x.minutes for x in items), sum(x.goals for x in items),
            sum(x.assists for x in items), sum_optional("shots"),
            sum_optional("key_passes"), sum_optional("chances_created"),
            sum_optional("duels_won"), dict(xg), dict(xa), missing,
            competition_id, items[0].competition_kind, season_id,
        ))
    return tuple(profiles)


@dataclass(frozen=True, slots=True)
class ClubFactorObservation:
    club_id: str
    factor: str
    value: float | str
    effective_at: datetime
    provenance: Provenance

    def __post_init__(self) -> None:
        _required(self.club_id, "club_id")
        _required(self.factor, "factor")
        _aware(self.effective_at, "effective_at")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("factor_value_not_finite")


@dataclass(frozen=True, slots=True)
class FactorAssessment:
    factor: str
    observations: tuple[ClubFactorObservation, ...]
    interpretation: str


def assess_club_factors(
    observations: Sequence[ClubFactorObservation],
    club_id: str,
    decision_time: datetime,
) -> tuple[FactorAssessment, ...]:
    """Classe les faits documentés; ne transforme pas une corrélation en cause."""
    _aware(decision_time, "decision_time")
    groups: dict[str, list[ClubFactorObservation]] = defaultdict(list)
    for item in observations:
        if (
            item.club_id == club_id
            and item.effective_at <= decision_time
            and admissible_before(item.provenance, decision_time)
        ):
            groups[item.factor].append(item)
    return tuple(
        FactorAssessment(name, tuple(sorted(items, key=lambda x: x.effective_at)),
                         "observed_factor_not_proven_cause")
        for name, items in sorted(groups.items())
    )


@dataclass(frozen=True, slots=True)
class LeagueMatchObservation:
    competition_id: str
    season_id: str
    match_id: str
    kickoff: datetime
    home_goals: int
    away_goals: int
    provenance: Provenance

    def __post_init__(self) -> None:
        for name in ("competition_id", "season_id", "match_id"):
            _required(getattr(self, name), name)
        _aware(self.kickoff, "kickoff")
        if self.home_goals < 0 or self.away_goals < 0:
            raise ValueError("goals_must_be_nonnegative")


@dataclass(frozen=True, slots=True)
class ChampionshipProfile:
    competition_id: str
    season_id: str
    matches: int
    home_wins: int
    draws: int
    away_wins: int
    goals_per_match: float
    home_goals_per_match: float
    away_goals_per_match: float
    btts_frequency: float
    missing_count: int


def build_championship_profiles(
    observations: Sequence[LeagueMatchObservation], decision_time: datetime
) -> tuple[ChampionshipProfile, ...]:
    """Profils séparés par compétition/saison à partir de FT certifiés et connus."""
    _aware(decision_time, "decision_time")
    groups: dict[tuple[str, str], list[LeagueMatchObservation]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for item in observations:
        key = (item.competition_id, item.match_id)
        if key in seen:
            raise ValueError("duplicate_competition_match")
        seen.add(key)
        if item.kickoff < decision_time and admissible_before(item.provenance, decision_time):
            groups[(item.competition_id, item.season_id)].append(item)
    output = []
    for (competition, season), rows in sorted(groups.items()):
        n = len(rows)
        if not n:
            continue
        output.append(ChampionshipProfile(
            competition, season, n,
            sum(x.home_goals > x.away_goals for x in rows),
            sum(x.home_goals == x.away_goals for x in rows),
            sum(x.home_goals < x.away_goals for x in rows),
            sum(x.home_goals + x.away_goals for x in rows) / n,
            sum(x.home_goals for x in rows) / n,
            sum(x.away_goals for x in rows) / n,
            sum(x.home_goals > 0 and x.away_goals > 0 for x in rows) / n,
            0,
        ))
    return tuple(output)


@dataclass(frozen=True, slots=True)
class InMatchEvent:
    match_id: str
    team_id: str
    period: str
    minute: int
    event_type: str
    value: str | float | None
    provenance: Provenance

    def __post_init__(self) -> None:
        for name in ("match_id", "team_id", "period", "event_type"):
            _required(getattr(self, name), name)
        if self.minute < 0 or self.minute > 130:
            raise ValueError("event_minute_out_of_range")


def admit_in_match_events(
    events: Iterable[InMatchEvent], match_id: str, decision_time: datetime
) -> tuple[InMatchEvent, ...]:
    """Événements de match disponibles avant décision; jamais d'événement futur."""
    _aware(decision_time, "decision_time")
    admitted = [
        event for event in events
        if event.match_id == match_id
        and admissible_before(event.provenance, decision_time)
    ]
    return tuple(sorted(admitted, key=lambda e: (e.minute, e.period, e.team_id, e.event_type)))
