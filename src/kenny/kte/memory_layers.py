"""Adaptateurs stricts vers les cinq mémoires longitudinales KTE.

Les adaptateurs ne collectent ni ne certifient les sources : ils exigent une
provenance fournie par l'auditeur et conservent les périmètres/saisons/phases.
Aucun accès réseau, stockage externe, Neon ou entraînement prédictif.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Sequence

from .knowledge_engine import KnowledgeObservation
from .longitudinal_engines import Provenance, admissible_before

HISTORICAL_SEASONS = ("2023/24", "2024/25", "2025/26")
CURRENT_SEASON = "2026/27"


@dataclass(frozen=True, slots=True)
class SeasonProgress:
    """Progression d'une compétition dans une saison, calculée sur son calendrier."""
    season_id: str
    season_order: int
    completed_league_matches: int
    scheduled_league_matches: int

    def __post_init__(self) -> None:
        if not self.season_id.strip():
            raise ValueError("season_id_required")
        if self.season_order < 0 or self.completed_league_matches < 0:
            raise ValueError("invalid_season_progress")
        if self.scheduled_league_matches <= 0:
            raise ValueError("scheduled_league_matches_must_be_positive")
        if self.completed_league_matches > self.scheduled_league_matches:
            raise ValueError("completed_matches_exceed_schedule")


def season_phase(completed: int, scheduled: int) -> int:
    """Six phases KTE : [0,10), [10,25), [25,50), [50,65), [65,90), [90,100]."""
    if scheduled <= 0 or completed < 0 or completed > scheduled:
        raise ValueError("invalid_season_progress")
    ratio = completed / scheduled
    if ratio < 0.10:
        return 1
    if ratio < 0.25:
        return 2
    if ratio < 0.50:
        return 3
    if ratio < 0.65:
        return 4
    if ratio < 0.90:
        return 5
    return 6


@dataclass(frozen=True, slots=True)
class MemoryFact:
    """Fait normalisé par un adaptateur métier, avec provenance explicite."""
    observation_id: str
    competition_id: str
    layer: str
    entity_id: str
    dimension: str
    season_id: str
    season_order: int
    value: float | int | str
    provenance: Provenance
    phase: int | None = None

    def __post_init__(self) -> None:
        for name in ("observation_id", "competition_id", "layer", "entity_id",
                     "dimension", "season_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        if self.layer not in {"championship", "club", "mercato", "player"}:
            raise ValueError("unsupported_memory_layer")
        if self.season_order < 0:
            raise ValueError("season_order_must_be_nonnegative")
        if self.phase is not None and self.phase not in range(1, 7):
            raise ValueError("phase_must_be_between_1_and_6")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float, str)):
            raise ValueError("unsupported_memory_value")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("memory_value_must_be_finite")
        if isinstance(self.value, str) and not self.value.strip():
            raise ValueError("memory_value_required")


def adapt_memory_facts(
    facts: Sequence[MemoryFact], decision_time: datetime
) -> tuple[KnowledgeObservation, ...]:
    """Convertit les faits certifiés en observations du moteur longitudinal.

    2023/24–2025/26 constituent l'historique. 2026/27 est admise uniquement
    comme suivi courant distinct ; les deux groupes ne sont jamais mélangés.
    Les observations non certifiées/tardives sont ignorées ici et seront
    comptabilisées comme rejetées si elles sont passées directement au moteur.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    seen: set[str] = set()
    output: list[KnowledgeObservation] = []
    for fact in facts:
        if fact.observation_id in seen:
            raise ValueError("duplicate_observation_id")
        seen.add(fact.observation_id)
        if not admissible_before(fact.provenance, decision_time):
            continue
        if fact.layer == "championship" and fact.phase is None:
            raise ValueError("championship_fact_requires_one_of_six_phases")
        # Le moteur général conserve l'identifiant de saison. Le rapport de
        # couches peut ainsi isoler 2026/27 sans contaminer les saisons apprises.
        scope_type = "championship" if fact.layer == "championship" else (
            "player" if fact.layer == "player" else "club"
        )
        scope_id = fact.competition_id if scope_type == "championship" else fact.entity_id
        output.append(KnowledgeObservation(
            fact.observation_id, fact.competition_id, scope_type, scope_id,
            f"{fact.layer}.{fact.dimension}", fact.season_id, fact.season_order,
            fact.value, fact.provenance, fact.phase,
        ))
    return tuple(output)


def assert_season_track(season_id: str, track: str) -> None:
    """Empêche les erreurs de périmètre entre mémoire historique et suivi courant."""
    if track == "historical" and season_id not in HISTORICAL_SEASONS:
        raise ValueError("season_not_in_historical_training_window")
    if track == "current" and season_id != CURRENT_SEASON:
        raise ValueError("current_tracking_requires_2026_27")
    if track not in {"historical", "current"}:
        raise ValueError("invalid_season_track")
