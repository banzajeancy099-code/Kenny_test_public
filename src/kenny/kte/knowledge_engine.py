"""Moteur de connaissances longitudinales KTE.

Construit une mémoire descriptive et versionnée à partir d'observations
certifiées. Ce composant n'entraîne pas de modèle prédictif et ne déduit
jamais de causalité. Les connaissances restent séparées par championnat,
type de périmètre, entité, dimension, saison et phase.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Mapping, Sequence

from .longitudinal_engines import Provenance, admissible_before


SCOPE_TYPES = frozenset({"championship", "club", "player"})


@dataclass(frozen=True, slots=True)
class KnowledgeObservation:
    observation_id: str
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    season_id: str
    season_order: int
    value: float | int | str
    provenance: Provenance
    phase: int | None = None

    def __post_init__(self) -> None:
        for name in ("observation_id", "competition_id", "scope_type",
                     "scope_id", "dimension", "season_id"):
            value = getattr(self, name)
            if not value or not value.strip():
                raise ValueError(f"{name}_required")
        if self.scope_type not in SCOPE_TYPES:
            raise ValueError("invalid_scope_type")
        if self.scope_type == "championship" and self.scope_id != self.competition_id:
            raise ValueError("championship_scope_must_match_competition")
        if self.season_order < 0:
            raise ValueError("season_order_must_be_nonnegative")
        if self.phase is not None and self.phase not in range(1, 7):
            raise ValueError("phase_must_be_between_1_and_6")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float, str)):
            raise ValueError("unsupported_observation_value")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("observation_value_must_be_finite")
        if isinstance(self.value, str) and not self.value.strip():
            raise ValueError("observation_value_required")


@dataclass(frozen=True, slots=True)
class LearnedKnowledge:
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    season_id: str
    season_order: int
    phase: int | None
    observations: int
    numeric_mean: float | None
    numeric_min: float | None
    numeric_max: float | None
    category_counts: Mapping[str, int]
    evidence_ids: tuple[str, ...]
    status: str = "descriptive_knowledge_not_causal"


@dataclass(frozen=True, slots=True)
class KnowledgeChange:
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    phase: int | None
    from_season: str
    to_season: str
    from_observations: int
    to_observations: int
    numeric_mean_delta: float | None
    category_counts_changed: bool
    status: str = "observed_change_not_causal"


@dataclass(frozen=True, slots=True)
class KnowledgeSnapshot:
    snapshot_id: str
    decision_time: datetime
    knowledge: tuple[LearnedKnowledge, ...]
    changes: tuple[KnowledgeChange, ...]
    accepted_observations: int
    rejected_observations: int
    status: str = "KNOWLEDGE_BUILD_NOT_PREDICTIVE_TRAINING"


def build_knowledge_snapshot(
    observations: Sequence[KnowledgeObservation],
    decision_time: datetime,
) -> KnowledgeSnapshot:
    """Construit les connaissances à partir des seules preuves certifiées disponibles.

    Les observations non certifiées ou publiées à/ après decision_time sont
    écartées. Les comparaisons se font entre saisons consécutives présentes,
    dans le même championnat, périmètre, dimension et phase.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")

    seen: set[str] = set()
    groups: dict[tuple[str, str, str, str, str, int, int | None],
                 list[KnowledgeObservation]] = defaultdict(list)
    rejected = 0
    for row in observations:
        if row.observation_id in seen:
            raise ValueError("duplicate_observation_id")
        seen.add(row.observation_id)
        if not admissible_before(row.provenance, decision_time):
            rejected += 1
            continue
        key = (row.competition_id, row.scope_type, row.scope_id,
               row.dimension, row.season_id, row.season_order, row.phase)
        groups[key].append(row)

    knowledge: list[LearnedKnowledge] = []
    for key, rows in sorted(groups.items(), key=lambda item: tuple(
        "" if value is None else str(value) for value in item[0]
    )):
        competition, scope_type, scope_id, dimension, season, order, phase = key
        numeric = [float(row.value) for row in rows
                   if isinstance(row.value, (int, float)) and not isinstance(row.value, bool)]
        categories = Counter(str(row.value) for row in rows if isinstance(row.value, str))
        knowledge.append(LearnedKnowledge(
            competition, scope_type, scope_id, dimension, season, order, phase,
            len(rows),
            sum(numeric) / len(numeric) if numeric else None,
            min(numeric) if numeric else None,
            max(numeric) if numeric else None,
            dict(sorted(categories.items())),
            tuple(sorted(row.observation_id for row in rows)),
        ))

    by_series: dict[tuple[str, str, str, str, int | None],
                    list[LearnedKnowledge]] = defaultdict(list)
    for item in knowledge:
        by_series[(item.competition_id, item.scope_type, item.scope_id,
                   item.dimension, item.phase)].append(item)

    changes: list[KnowledgeChange] = []
    for series, rows in sorted(by_series.items()):
        rows.sort(key=lambda item: (item.season_order, item.season_id))
        if len({row.season_order for row in rows}) != len(rows):
            raise ValueError("duplicate_season_order_in_knowledge_series")
        for previous, current in zip(rows, rows[1:]):
            # Ne pas présenter 2023/24 -> 2025/26 comme une évolution
            # consécutive si la saison intermédiaire manque.
            if current.season_order != previous.season_order + 1:
                continue
            delta = None
            if previous.numeric_mean is not None and current.numeric_mean is not None:
                delta = current.numeric_mean - previous.numeric_mean
            changes.append(KnowledgeChange(
                series[0], series[1], series[2], series[3], series[4],
                previous.season_id, current.season_id,
                previous.observations, current.observations, delta,
                dict(previous.category_counts) != dict(current.category_counts),
            ))

    accepted = sum(item.observations for item in knowledge)
    fingerprint_rows = []
    for row in sorted(observations, key=lambda item: item.observation_id):
        fingerprint_rows.append({
            "observation_id": row.observation_id,
            "competition_id": row.competition_id,
            "scope_type": row.scope_type,
            "scope_id": row.scope_id,
            "dimension": row.dimension,
            "season_id": row.season_id,
            "season_order": row.season_order,
            "phase": row.phase,
            "value": row.value,
            "source": row.provenance.source,
            "observed_at": row.provenance.observed_at.isoformat(),
            "available_at": row.provenance.available_at.isoformat(),
            "certified": row.provenance.certified,
            "definition_version": row.provenance.definition_version,
        })
    fingerprint_payload = {
        "decision_time": decision_time.isoformat(),
        "observations": fingerprint_rows,
    }
    snapshot_id = hashlib.sha256(json.dumps(
        fingerprint_payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    return KnowledgeSnapshot(
        snapshot_id, decision_time, tuple(knowledge), tuple(changes), accepted, rejected
    )


@dataclass(frozen=True, slots=True)
class MemoryRevision:
    previous_snapshot_id: str | None
    current_snapshot_id: str
    added_evidence_ids: tuple[str, ...]
    removed_evidence_ids: tuple[str, ...]
    changed_evidence_ids: tuple[str, ...]
    status: str


@dataclass(frozen=True, slots=True)
class FiveMemorySnapshot:
    """Vue cohérente des cinq mémoires construites sur le même jeu de preuves."""
    knowledge_snapshot: KnowledgeSnapshot
    championship: tuple[LearnedKnowledge, ...]
    clubs: tuple[LearnedKnowledge, ...]
    mercato: tuple[LearnedKnowledge, ...]
    players: tuple[LearnedKnowledge, ...]
    longitudinal_changes: tuple[KnowledgeChange, ...]
    revision: MemoryRevision
    evidence_fingerprints: tuple[tuple[str, str], ...]


def build_five_memory_snapshot(
    observations: Sequence[KnowledgeObservation],
    decision_time: datetime,
    *,
    previous_snapshot: FiveMemorySnapshot | None = None,
) -> FiveMemorySnapshot:
    """Construit les cinq mémoires sur un même instantané de preuves certifiées.

    Les quatre mémoires métier sont des vues strictement séparées. La cinquième,
    longitudinale, compare les connaissances entre saisons/phases consécutives.
    Si de nouvelles preuves arrivent, un nouvel instantané est recalculé et une
    révision explicite indique les preuves ajoutées, retirées ou corrigées.
    Aucun ancien instantané n'est modifié ni persisté automatiquement.
    """
    snapshot = build_knowledge_snapshot(observations, decision_time)
    groups: dict[str, list[LearnedKnowledge]] = {
        "championship": [], "clubs": [], "mercato": [], "players": []
    }
    for item in snapshot.knowledge:
        if item.scope_type == "championship":
            groups["championship"].append(item)
        elif item.scope_type == "player":
            groups["players"].append(item)
        elif item.dimension.startswith("mercato."):
            groups["mercato"].append(item)
        else:
            groups["clubs"].append(item)

    accepted = [
        row for row in observations
        if admissible_before(row.provenance, decision_time)
    ]
    fingerprints: dict[str, str] = {}
    for row in accepted:
        payload = {
            "competition_id": row.competition_id,
            "scope_type": row.scope_type,
            "scope_id": row.scope_id,
            "dimension": row.dimension,
            "season_id": row.season_id,
            "season_order": row.season_order,
            "phase": row.phase,
            "value": row.value,
            "source": row.provenance.source,
            "observed_at": row.provenance.observed_at.isoformat(),
            "available_at": row.provenance.available_at.isoformat(),
            "certified": row.provenance.certified,
            "definition_version": row.provenance.definition_version,
        }
        fingerprints[row.observation_id] = hashlib.sha256(json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()

    previous = dict(previous_snapshot.evidence_fingerprints) if previous_snapshot else {}
    current_ids, previous_ids = set(fingerprints), set(previous)
    added = tuple(sorted(current_ids - previous_ids))
    removed = tuple(sorted(previous_ids - current_ids))
    changed = tuple(sorted(
        key for key in current_ids & previous_ids
        if fingerprints[key] != previous[key]
    ))
    if previous_snapshot is None:
        status = "initial_snapshot"
    elif snapshot.snapshot_id == previous_snapshot.knowledge_snapshot.snapshot_id:
        status = "unchanged"
    elif added or removed or changed:
        status = "revised_with_new_or_corrected_evidence"
    else:
        status = "recomputed_without_evidence_change"
    revision = MemoryRevision(
        previous_snapshot.knowledge_snapshot.snapshot_id if previous_snapshot else None,
        snapshot.snapshot_id, added, removed, changed, status,
    )
    return FiveMemorySnapshot(
        snapshot, tuple(groups["championship"]), tuple(groups["clubs"]),
        tuple(groups["mercato"]), tuple(groups["players"]),
        snapshot.changes, revision, tuple(sorted(fingerprints.items())),
    )


def revise_five_memory_snapshot_incremental(
    previous_snapshot: FiveMemorySnapshot,
    observations: Sequence[KnowledgeObservation],
    decision_time: datetime,
    affected_series: set[tuple[str, str, str, str, int | None]],
) -> FiveMemorySnapshot:
    """Reconstruit uniquement les séries touchées et réutilise les autres connaissances."""
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    affected_rows = tuple(
        row for row in observations
        if (row.competition_id, row.scope_type, row.scope_id,
            row.dimension, row.phase) in affected_series
    )
    partial = build_knowledge_snapshot(affected_rows, decision_time)
    old = previous_snapshot.knowledge_snapshot
    old_knowledge = [
        x for x in old.knowledge
        if (x.competition_id, x.scope_type, x.scope_id, x.dimension, x.phase) not in affected_series
    ]
    old_changes = [
        x for x in old.changes
        if (x.competition_id, x.scope_type, x.scope_id, x.dimension, x.phase) not in affected_series
    ]
    knowledge = tuple(sorted(old_knowledge + list(partial.knowledge), key=lambda x: (
        x.competition_id, x.scope_type, x.scope_id, x.dimension, x.season_id,
        x.season_order, -1 if x.phase is None else x.phase
    )))
    changes = tuple(sorted(old_changes + list(partial.changes), key=lambda x: (
        x.competition_id, x.scope_type, x.scope_id, x.dimension,
        -1 if x.phase is None else x.phase, x.from_season, x.to_season
    )))

    # L'identifiant global conserve exactement l'algorithme du constructeur complet.
    rows_for_id = []
    fingerprints: dict[str, str] = {}
    accepted = rejected = 0
    for row in sorted(observations, key=lambda x: x.observation_id):
        payload = {
            "competition_id": row.competition_id, "scope_type": row.scope_type,
            "scope_id": row.scope_id, "dimension": row.dimension,
            "season_id": row.season_id, "season_order": row.season_order,
            "phase": row.phase, "value": row.value, "source": row.provenance.source,
            "observed_at": row.provenance.observed_at.isoformat(),
            "available_at": row.provenance.available_at.isoformat(),
            "certified": row.provenance.certified,
            "definition_version": row.provenance.definition_version,
        }
        rows_for_id.append({"observation_id": row.observation_id, **payload})
        if admissible_before(row.provenance, decision_time):
            fingerprints[row.observation_id] = hashlib.sha256(json.dumps(
                payload, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            accepted += 1
        else:
            rejected += 1
    identity = hashlib.sha256(json.dumps({
        "decision_time": decision_time.isoformat(), "observations": rows_for_id
    }, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    previous_fingerprints = dict(previous_snapshot.evidence_fingerprints)
    current_ids, previous_ids = set(fingerprints), set(previous_fingerprints)
    added = tuple(sorted(current_ids - previous_ids))
    removed = tuple(sorted(previous_ids - current_ids))
    changed = tuple(sorted(
        oid for oid in current_ids & previous_ids
        if fingerprints[oid] != previous_fingerprints[oid]
    ))
    status = ("unchanged" if identity == old.snapshot_id else
              "revised_with_new_or_corrected_evidence" if added or removed or changed else
              "recomputed_without_evidence_change")
    revision = MemoryRevision(old.snapshot_id, identity, added, removed, changed, status)
    base = KnowledgeSnapshot(identity, decision_time, knowledge, changes,
                              accepted, rejected, partial.status)
    groups = {"championship": [], "clubs": [], "mercato": [], "players": []}
    for item in knowledge:
        if item.scope_type == "championship":
            groups["championship"].append(item)
        elif item.scope_type == "player":
            groups["players"].append(item)
        elif item.dimension.startswith("mercato."):
            groups["mercato"].append(item)
        else:
            groups["clubs"].append(item)
    return FiveMemorySnapshot(
        base, tuple(groups["championship"]), tuple(groups["clubs"]),
        tuple(groups["mercato"]), tuple(groups["players"]), changes,
        revision, tuple(sorted(fingerprints.items())),
    )


@dataclass(frozen=True, slots=True)
class ConsolidatedKnowledge:
    """Classification descriptive d'une tendance, avec traçabilité complète."""
    competition_id: str
    scope_type: str
    scope_id: str
    dimension: str
    phase: int | None
    classification: str
    seasons: tuple[str, ...]
    seasonal_values: tuple[tuple[str, float | None, str | None, int], ...]
    evidence_ids: tuple[str, ...]
    status: str = "descriptive_pattern_not_causal"


def build_consolidated_knowledge(
    observations: Sequence[KnowledgeObservation],
    decision_time: datetime,
    *,
    minimum_observations_per_season: int = 2,
    category_share_threshold: float = 0.6,
    numeric_relative_tolerance: float = 0.1,
    minimum_numeric_delta: float = 0.05,
) -> tuple[ConsolidatedKnowledge, ...]:
    """Consolide des tendances sans franchir les saisons absentes.

    Les comparaisons sont isolées par compétition, entité, dimension et phase.
    Une classification durable exige au moins deux saisons consécutives
    suffisamment documentées. Une tendance directionnelle numérique exige
    trois saisons consécutives. Les saisons peu documentées ou non consécutives
    interrompent une série : elles ne sont jamais sautées.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    if minimum_observations_per_season < 1:
        raise ValueError("minimum_observations_per_season_must_be_positive")
    if not 0.5 < category_share_threshold <= 1:
        raise ValueError("category_share_threshold_out_of_range")
    if numeric_relative_tolerance < 0 or minimum_numeric_delta < 0:
        raise ValueError("numeric_thresholds_must_be_nonnegative")

    grouped: dict[tuple[str, str, str, str, int | None], dict[str, list[KnowledgeObservation]]] = defaultdict(lambda: defaultdict(list))
    seen: set[str] = set()
    for row in observations:
        if row.observation_id in seen:
            raise ValueError("duplicate_observation_id")
        seen.add(row.observation_id)
        if not admissible_before(row.provenance, decision_time):
            continue
        key = (row.competition_id, row.scope_type, row.scope_id, row.dimension, row.phase)
        grouped[key][row.season_id].append(row)

    def contiguous_runs(rows):
        runs = []
        current = []
        for item in rows:
            if current and item[2] != current[-1][2] + 1:
                runs.append(current)
                current = []
            current.append(item)
        if current:
            runs.append(current)
        return runs

    output = []
    for key, seasons_map in sorted(grouped.items(), key=lambda item: tuple("" if x is None else str(x) for x in item[0])):
        season_rows = []
        for season, rows in seasons_map.items():
            orders = {x.season_order for x in rows}
            if len(orders) != 1:
                raise ValueError("inconsistent_season_order_within_season")
            order = next(iter(orders))
            nums = [float(x.value) for x in rows if isinstance(x.value, (int, float)) and not isinstance(x.value, bool)]
            cats = Counter(str(x.value) for x in rows if isinstance(x.value, str))
            dominant = None
            if cats:
                category, count = sorted(cats.items(), key=lambda x: (-x[1], x[0]))[0]
                if count / sum(cats.values()) >= category_share_threshold:
                    dominant = category
            mean = sum(nums) / len(nums) if nums else None
            enough = len(rows) >= minimum_observations_per_season
            season_rows.append((season, mean, dominant, order, len(rows), enough))
        season_rows.sort(key=lambda x: (x[3], x[0]))
        orders = [x[3] for x in season_rows]
        if len(set(orders)) != len(orders):
            raise ValueError("duplicate_season_order_in_consolidation_series")

        seasonal_values = tuple((s, mean, category, count)
                                for s, mean, category, _, count, _ in season_rows)
        valid_categories = [(s, category, order) for s, _, category, order, _, enough
                            in season_rows if enough and category is not None]
        valid_numeric = [(s, mean, order) for s, mean, _, order, _, enough
                         in season_rows if enough and mean is not None]
        classification = "insufficient_evidence"

        category_runs = contiguous_runs(valid_categories)
        if any(len(run) >= 2 and any(run[i][1] == run[i + 1][1]
                                     for i in range(len(run) - 1))
               for run in category_runs):
            classification = "recurring_category"
        elif any(len(run) >= 2 and any(run[i][1] != run[i + 1][1]
                                       for i in range(len(run) - 1))
                 for run in category_runs):
            classification = "temporary_or_changing_category"

        if classification == "insufficient_evidence":
            numeric_runs = contiguous_runs(valid_numeric)
            numeric_runs.sort(key=len, reverse=True)
            for run in numeric_runs:
                if len(run) < 2:
                    continue
                means = [x[1] for x in run]
                scale = max(max(abs(x) for x in means), 1.0)
                if max(means) - min(means) <= numeric_relative_tolerance * scale:
                    classification = "stable_numeric_level"
                    break
                if len(run) >= 3:
                    deltas = [b - a for a, b in zip(means, means[1:])]
                    if all(x >= minimum_numeric_delta for x in deltas):
                        classification = "increasing_numeric_trend"
                        break
                    if all(x <= -minimum_numeric_delta for x in deltas):
                        classification = "decreasing_numeric_trend"
                        break
                    classification = "changing_numeric_pattern"
                    break
                classification = "changing_numeric_pattern"
                break

        evidence = tuple(sorted(
            row.observation_id for rows in seasons_map.values() for row in rows
            if admissible_before(row.provenance, decision_time)
        ))
        output.append(ConsolidatedKnowledge(
            key[0], key[1], key[2], key[3], key[4], classification,
            tuple(x[0] for x in season_rows), seasonal_values, evidence,
        ))
    return tuple(output)
