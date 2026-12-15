"""Détection prudente des tendances, changements durables et ruptures temporelles.

Les fenêtres doivent être construites à partir de matchs de championnat certifiés.
Ce module agrège des observations disponibles avant decision_time et produit
uniquement des descriptions : une proximité avec un changement de staff/effectif
n'établit jamais une causalité.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from typing import Sequence

from .longitudinal_engines import Provenance, admissible_before

SCOPES = frozenset({"championship", "club"})
STRUCTURAL_EVENT_TYPES = frozenset({"coach_change", "squad_change"})


def _aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field}_must_be_timezone_aware")


@dataclass(frozen=True, slots=True)
class TrendObservation:
    observation_id: str
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    window_id: str
    window_order: int
    window_start: datetime
    window_end: datetime
    value: float | int | str
    provenance: Provenance

    def __post_init__(self) -> None:
        for field in ("observation_id", "competition_id", "scope_type", "scope_id",
                      "dimension", "window_id"):
            if not getattr(self, field).strip():
                raise ValueError(f"{field}_required")
        if self.scope_type not in SCOPES:
            raise ValueError("invalid_trend_scope")
        if self.scope_type == "championship" and self.scope_id != self.competition_id:
            raise ValueError("championship_scope_must_match_competition")
        if self.window_order < 0:
            raise ValueError("window_order_must_be_nonnegative")
        _aware(self.window_start, "window_start")
        _aware(self.window_end, "window_end")
        if self.window_end < self.window_start:
            raise ValueError("window_end_before_start")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float, str)):
            raise ValueError("unsupported_trend_value")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("trend_value_must_be_finite")
        if isinstance(self.value, str) and not self.value.strip():
            raise ValueError("trend_value_required")


@dataclass(frozen=True, slots=True)
class StructuralChangeMarker:
    competition_id: str
    scope_id: str
    event_type: str
    occurred_at: datetime
    reference_id: str
    provenance: Provenance

    def __post_init__(self) -> None:
        for field in ("competition_id", "scope_id", "reference_id"):
            if not getattr(self, field).strip():
                raise ValueError(f"{field}_required")
        if self.event_type not in STRUCTURAL_EVENT_TYPES:
            raise ValueError("invalid_structural_event_type")
        _aware(self.occurred_at, "occurred_at")


@dataclass(frozen=True, slots=True)
class LongitudinalPattern:
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    classification: str
    windows: tuple[str, ...]
    window_values: tuple[tuple[str, float | None, str | None, int], ...]
    evidence_ids: tuple[str, ...]
    related_events: tuple[tuple[str, str], ...]
    interpretation: str = "descriptive_observation_not_causal"


def detect_longitudinal_patterns(
    observations: Sequence[TrendObservation],
    decision_time: datetime,
    *,
    structural_events: Sequence[StructuralChangeMarker] = (),
    club_metric_directions: dict[str, str] | None = None,
    minimum_observations_per_window: int = 2,
    minimum_consecutive_windows: int = 3,
    minimum_numeric_delta: float = 0.05,
    structural_event_window_days: int = 30,
) -> tuple[LongitudinalPattern, ...]:
    """Détecte tendances et ruptures sur des fenêtres consécutives et certifiées.

    Une fenêtre est admissible uniquement si toutes ses observations ont été
    publiées avant decision_time. Les fenêtres sous-documentées interrompent
    la série. Les valeurs catégorielles servent notamment au style tactique ;
    les valeurs numériques décrivent les indicateurs de championnat/club.
    """
    _aware(decision_time, "decision_time")
    if minimum_observations_per_window < 1 or minimum_consecutive_windows < 2:
        raise ValueError("invalid_minimum_window_configuration")
    if minimum_numeric_delta < 0 or structural_event_window_days < 0:
        raise ValueError("invalid_change_threshold")
    directions = club_metric_directions or {}
    if any(value not in {"higher_is_better", "lower_is_better"} for value in directions.values()):
        raise ValueError("invalid_club_metric_direction")

    seen: set[str] = set()
    grouped: dict[tuple[str, str, str, str], dict[str, list[TrendObservation]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in observations:
        if row.observation_id in seen:
            raise ValueError("duplicate_trend_observation_id")
        seen.add(row.observation_id)
        if row.window_end >= decision_time or not admissible_before(row.provenance, decision_time):
            continue
        grouped[(row.competition_id, row.scope_type, row.scope_id, row.dimension)][row.window_id].append(row)

    event_groups: dict[tuple[str, str], list[StructuralChangeMarker]] = defaultdict(list)
    event_ids: set[tuple[str, str, str]] = set()
    for event in structural_events:
        key = (event.competition_id, event.scope_id, event.reference_id)
        if key in event_ids:
            raise ValueError("duplicate_structural_event")
        event_ids.add(key)
        if event.occurred_at < decision_time and admissible_before(event.provenance, decision_time):
            event_groups[(event.competition_id, event.scope_id)].append(event)

    output: list[LongitudinalPattern] = []
    for key, window_map in sorted(grouped.items()):
        comp, scope_type, scope_id, dimension = key
        windows = []
        for window_id, rows in window_map.items():
            orders = {row.window_order for row in rows}
            bounds = {(row.window_start, row.window_end) for row in rows}
            if len(orders) != 1 or len(bounds) != 1:
                raise ValueError("inconsistent_trend_window_metadata")
            if len(rows) < minimum_observations_per_window:
                continue
            order = next(iter(orders))
            start, end = next(iter(bounds))
            numeric = [float(row.value) for row in rows
                       if isinstance(row.value, (int, float)) and not isinstance(row.value, bool)]
            categories = Counter(str(row.value) for row in rows if isinstance(row.value, str))
            if numeric and categories:
                raise ValueError("mixed_numeric_and_category_values_in_window")
            mean = sum(numeric) / len(numeric) if numeric else None
            category = (sorted(categories.items(), key=lambda x: (-x[1], x[0]))[0][0]
                        if categories else None)
            windows.append((order, window_id, start, end, mean, category,
                            tuple(sorted(row.observation_id for row in rows))))
        windows.sort(key=lambda item: (item[0], item[1]))
        if len({item[0] for item in windows}) != len(windows):
            raise ValueError("duplicate_trend_window_order")
        # Missing or under-documented windows break continuity.
        runs: list[list[tuple]] = []
        for item in windows:
            if not runs or item[0] != runs[-1][-1][0] + 1:
                runs.append([item])
            else:
                runs[-1].append(item)
        if not windows:
            continue

        values = tuple((w[1], w[4], w[5], len(w[6])) for w in windows)
        evidence = tuple(sorted(oid for w in windows for oid in w[6]))
        classification = "insufficient_evidence"
        chosen = windows
        numeric_windows = [w for w in windows if w[4] is not None]
        category_windows = [w for w in windows if w[5] is not None]

        if len(category_windows) == len(windows) and len(windows) >= minimum_consecutive_windows:
            baseline = windows[0][5]
            tail = windows[-minimum_consecutive_windows:]
            if baseline is not None and all(w[5] == tail[0][5] for w in tail) and tail[0][5] != baseline:
                classification = "durable_style_change"
                chosen = [windows[0], *tail]
        elif len(numeric_windows) == len(windows):
            best_run = max(runs, key=len)
            run_numeric = [w for w in best_run if w[4] is not None]
            if len(run_numeric) >= minimum_consecutive_windows:
                deltas = [b[4] - a[4] for a, b in zip(run_numeric, run_numeric[1:])]
                if all(delta >= minimum_numeric_delta for delta in deltas):
                    if scope_type == "championship":
                        classification = "gradual_championship_change"
                    elif directions.get(dimension) == "higher_is_better":
                        classification = "sustained_club_improvement"
                    elif directions.get(dimension) == "lower_is_better":
                        classification = "sustained_club_decline"
                    else:
                        classification = "progressive_club_metric_change"
                    chosen = run_numeric
                elif all(delta <= -minimum_numeric_delta for delta in deltas):
                    if scope_type == "championship":
                        classification = "gradual_championship_change"
                    elif directions.get(dimension) == "higher_is_better":
                        classification = "sustained_club_decline"
                    elif directions.get(dimension) == "lower_is_better":
                        classification = "sustained_club_improvement"
                    else:
                        classification = "progressive_club_metric_change"
                    chosen = run_numeric
            if (classification == "insufficient_evidence" and scope_type == "club"
                    and dimension in directions and len(numeric_windows) >= 3):
                # Two improving windows followed by a return near the starting level.
                last_three = numeric_windows[-3:]
                first_delta = last_three[1][4] - last_three[0][4]
                improves = (first_delta > 0 if directions[dimension] == "higher_is_better"
                            else first_delta < 0)
                reversion = abs(last_three[2][4] - last_three[0][4])
                if improves and abs(first_delta) >= minimum_numeric_delta and reversion <= max(
                    minimum_numeric_delta, abs(last_three[0][4]) * 0.1
                ):
                    classification = "short_lived_improvement"
                    chosen = last_three

        related = []
        if len(chosen) >= 2:
            first_start = chosen[0][2]
            last_end = chosen[-1][3]
            for event in event_groups.get((comp, scope_id), ()):
                distance = min(abs((event.occurred_at - first_start).total_seconds()),
                               abs((event.occurred_at - last_end).total_seconds()))
                if distance <= structural_event_window_days * 86400:
                    related.append((event.event_type, event.reference_id))
            if related and classification not in {"insufficient_evidence"}:
                classification = "observed_break_near_structural_change"

        output.append(LongitudinalPattern(
            comp, scope_type, scope_id, dimension, classification,
            tuple(w[1] for w in chosen), values,
            tuple(sorted(oid for w in chosen for oid in w[6])),
            tuple(sorted(set(related))),
        ))
    return tuple(output)


def build_memory_trend_patterns(
    facts: Sequence[object],
    decision_time: datetime,
    *,
    window_bounds: dict[tuple[str, int | None], tuple[datetime, datetime]],
    structural_events: Sequence[StructuralChangeMarker] = (),
    club_metric_directions: dict[str, str] | None = None,
    minimum_observations_per_window: int = 2,
    minimum_consecutive_windows: int = 3,
    minimum_numeric_delta: float = 0.05,
) -> tuple[LongitudinalPattern, ...]:
    """Relie les faits des mémoires championnat/clubs au détecteur longitudinal.

    Chaque fait doit être un MemoryFact certifié, avec bornes temporelles
    explicites fournies par l'appelant pour sa saison et sa phase. Les phases
    restent isolées dans la dimension. Les faits mercato/joueurs ne sont pas
    convertis en métriques de performance ; les changements de staff/effectif
    doivent être transmis séparément comme marqueurs structurels certifiés.
    """
    from .memory_layers import MemoryFact

    _aware(decision_time, "decision_time")
    observations: list[TrendObservation] = []
    seen: set[str] = set()
    for fact in facts:
        if not isinstance(fact, MemoryFact):
            raise ValueError("trend_adapter_requires_memory_facts")
        if fact.observation_id in seen:
            raise ValueError("duplicate_memory_fact_id")
        seen.add(fact.observation_id)
        if fact.layer not in {"championship", "club"}:
            continue
        if not admissible_before(fact.provenance, decision_time):
            continue
        bounds_key = (fact.season_id, fact.phase)
        if bounds_key not in window_bounds:
            raise ValueError("missing_explicit_trend_window_bounds")
        start, end = window_bounds[bounds_key]
        _aware(start, "window_start")
        _aware(end, "window_end")
        if end >= decision_time:
            continue
        dimension = f"{fact.layer}.{fact.dimension}"
        if fact.season_id == "2026/27":
            dimension = f"current_tracking.{dimension}"
        if fact.phase is not None:
            dimension = f"{dimension}.phase_{fact.phase}"
        scope_type = "championship" if fact.layer == "championship" else "club"
        scope_id = fact.competition_id if scope_type == "championship" else fact.entity_id
        observations.append(TrendObservation(
            fact.observation_id, fact.competition_id, scope_type, scope_id,
            dimension, f"{fact.season_id}:phase-{fact.phase or 'all'}",
            fact.season_order, start, end, fact.value, fact.provenance,
        ))
    return detect_longitudinal_patterns(
        observations, decision_time, structural_events=structural_events,
        club_metric_directions=club_metric_directions,
        minimum_observations_per_window=minimum_observations_per_window,
        minimum_consecutive_windows=minimum_consecutive_windows,
        minimum_numeric_delta=minimum_numeric_delta,
    )
