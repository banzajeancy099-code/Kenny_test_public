"""Observations tactiques certifiées et chronologie des changements d'un club.

Ce module n'est pas un moteur d'analyse tactique complet : il admet des
observations explicites, documentées et disponibles à l'instant de décision.
Il relie descriptivement les changements observés aux buts, à la pause et aux
changements, sans déduire une tactique du score ou prétendre à une causalité.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping, Sequence

from .longitudinal_engines import Provenance, admissible_before

TACTICAL_BEHAVIORS = frozenset({"low_block", "open_game", "protective_defending"})
BEHAVIOR_EVIDENCE = {
    "low_block": frozenset({"defensive_line_height", "deep_defensive_actions"}),
    "open_game": frozenset({"combined_shots", "transition_attacks"}),
    "protective_defending": frozenset({"score_state", "defensive_actions_after_lead"}),
}
CONTEXT_EVENTS = frozenset({"goal", "half_time", "substitution", "red_card"})


def _aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field}_must_be_timezone_aware")


@dataclass(frozen=True, slots=True)
class TacticalBehaviorObservation:
    competition_id: str
    season_id: str
    match_id: str
    club_id: str
    opponent_id: str
    kickoff: datetime
    minute: int
    phase: str
    behavior: str
    evidence: Mapping[str, float | int | str]
    provenance: Provenance

    def __post_init__(self) -> None:
        for field in ("competition_id", "season_id", "match_id", "club_id", "opponent_id", "phase"):
            if not getattr(self, field).strip():
                raise ValueError(f"{field}_required")
        _aware(self.kickoff, "kickoff")
        if self.minute < 0 or self.minute > 130:
            raise ValueError("minute_out_of_range")
        if self.behavior not in TACTICAL_BEHAVIORS:
            raise ValueError("unsupported_tactical_behavior")


@dataclass(frozen=True, slots=True)
class TacticalContextEvent:
    competition_id: str
    match_id: str
    minute: int
    event_type: str
    club_id: str | None
    score_after: str | None
    provenance: Provenance

    def __post_init__(self) -> None:
        if not self.competition_id.strip() or not self.match_id.strip():
            raise ValueError("competition_and_match_required")
        if self.minute < 0 or self.minute > 130:
            raise ValueError("minute_out_of_range")
        if self.event_type not in CONTEXT_EVENTS:
            raise ValueError("unsupported_context_event")


@dataclass(frozen=True, slots=True)
class TacticalAdmissionResult:
    accepted: tuple[TacticalBehaviorObservation, ...]
    rejected: tuple[tuple[TacticalBehaviorObservation, str], ...]


@dataclass(frozen=True, slots=True)
class TacticalChange:
    competition_id: str
    season_id: str
    match_id: str
    club_id: str
    opponent_id: str
    minute_before: int
    minute_after: int
    behavior_before: str
    behavior_after: str
    context_events: tuple[str, ...]
    score_context: tuple[str, ...]
    interpretation: str = "observed_sequence_not_proven_cause"


@dataclass(frozen=True, slots=True)
class OpponentBehaviorComparison:
    competition_id: str
    club_id: str
    opponent_id: str
    observations: int
    behavior_counts: Mapping[str, int]
    interpretation: str = "descriptive_opponent_split_not_causal"


@dataclass(frozen=True, slots=True)
class ClubTacticalProfile:
    competition_id: str
    season_id: str
    club_id: str
    observations: int
    behavior_counts: Mapping[str, int]
    opponent_comparisons: tuple[OpponentBehaviorComparison, ...]
    changes: tuple[TacticalChange, ...]
    missing_behaviors: tuple[str, ...]
    interpretation: str = "certified_observations_only"


def admit_tactical_behavior_observations(
    observations: Sequence[TacticalBehaviorObservation],
    decision_time: datetime,
) -> TacticalAdmissionResult:
    """Admet seulement les comportements certifiés et publiés avant décision."""
    _aware(decision_time, "decision_time")
    accepted = []
    rejected = []
    for item in observations:
        required = BEHAVIOR_EVIDENCE[item.behavior]
        reason = None
        if item.kickoff >= decision_time:
            reason = "match_not_started_before_decision"
        elif not admissible_before(item.provenance, decision_time):
            reason = "source_not_certified_or_not_yet_available"
        elif not required.issubset(item.evidence):
            reason = "behavior_specific_evidence_incomplete"
        elif any(
            value is None or (isinstance(value, str) and not value.strip())
            for value in item.evidence.values()
        ):
            reason = "invalid_evidence_value"
        if reason:
            rejected.append((item, reason))
        else:
            accepted.append(item)
    accepted.sort(key=lambda x: (
        x.competition_id, x.season_id, x.match_id, x.club_id, x.minute
    ))
    return TacticalAdmissionResult(tuple(accepted), tuple(rejected))


def reconstruct_tactical_changes(
    observations: Sequence[TacticalBehaviorObservation],
    context_events: Sequence[TacticalContextEvent],
    decision_time: datetime,
) -> tuple[TacticalChange, ...]:
    """Reconstitue les changements entre observations, avec contexte certifié."""
    admitted = admit_tactical_behavior_observations(observations, decision_time).accepted
    events = [
        event for event in context_events
        if admissible_before(event.provenance, decision_time)
    ]
    groups: dict[tuple[str, str, str, str, str], list[TacticalBehaviorObservation]] = defaultdict(list)
    for item in admitted:
        groups[(item.competition_id, item.season_id, item.match_id, item.club_id, item.opponent_id)].append(item)

    changes = []
    for (competition, season, match, club, opponent), rows in groups.items():
        rows.sort(key=lambda x: x.minute)
        for before, after in zip(rows, rows[1:]):
            if before.behavior == after.behavior:
                continue
            between = [
                event for event in events
                if event.competition_id == competition and event.match_id == match
                and before.minute < event.minute <= after.minute
            ]
            changes.append(TacticalChange(
                competition, season, match, club, opponent,
                before.minute, after.minute, before.behavior, after.behavior,
                tuple(event.event_type for event in sorted(between, key=lambda x: x.minute)),
                tuple(event.score_after for event in sorted(between, key=lambda x: x.minute)
                      if event.score_after is not None),
            ))
    return tuple(sorted(changes, key=lambda x: (
        x.competition_id, x.season_id, x.match_id, x.club_id, x.minute_after
    )))


def build_club_tactical_profile(
    observations: Sequence[TacticalBehaviorObservation],
    context_events: Sequence[TacticalContextEvent],
    decision_time: datetime,
    *,
    competition_id: str,
    season_id: str,
    club_id: str,
) -> ClubTacticalProfile:
    """Profil tactique descriptif d'un club dans une seule compétition/saison."""
    admitted = admit_tactical_behavior_observations(observations, decision_time).accepted
    rows = [
        row for row in admitted
        if row.competition_id == competition_id and row.season_id == season_id
        and row.club_id == club_id
    ]
    counts = {behavior: sum(row.behavior == behavior for row in rows)
              for behavior in sorted(TACTICAL_BEHAVIORS)}
    by_opponent: dict[str, list[TacticalBehaviorObservation]] = defaultdict(list)
    for row in rows:
        by_opponent[row.opponent_id].append(row)
    comparisons = tuple(
        OpponentBehaviorComparison(
            competition_id, club_id, opponent, len(items),
            {behavior: sum(row.behavior == behavior for row in items)
             for behavior in sorted(TACTICAL_BEHAVIORS)},
        )
        for opponent, items in sorted(by_opponent.items())
    )
    changes = tuple(
        change for change in reconstruct_tactical_changes(rows, context_events, decision_time)
        if change.competition_id == competition_id and change.season_id == season_id
        and change.club_id == club_id
    )
    return ClubTacticalProfile(
        competition_id, season_id, club_id, len(rows), counts, comparisons, changes,
        tuple(behavior for behavior, count in counts.items() if count == 0),
    )
