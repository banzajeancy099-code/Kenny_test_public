"""Strict adapter from Neon raw events to certified KTE knowledge observations.

This is a reader/normalizer only: it never writes to Neon, certifies evidence,
or authorizes predictive training. Raw source payloads must carry an explicit
canonical `kte_observations` array with per-observation provenance.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Mapping, Sequence

from .knowledge_engine import KnowledgeObservation
from .longitudinal_engines import Provenance, admissible_before


SEASON_ORDER = {
    "2023/24": 0,
    "2024/25": 1,
    "2025/26": 2,
    "2026/27": 3,
}


@dataclass(frozen=True, slots=True)
class RawEventRejection:
    event_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class NeonAdaptationReport:
    observations: tuple[KnowledgeObservation, ...]
    rejected: tuple[RawEventRejection, ...]
    scanned_events: int

    @property
    def accepted_observations(self) -> int:
        return len(self.observations)

    @property
    def rejected_events(self) -> int:
        return len(self.rejected)


def _parse_aware(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}_missing")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field}_invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field}_must_be_timezone_aware")
    return parsed


def _adapt_one(
    row: Mapping[str, Any], decision_time: datetime,
    certification_validator: Callable[[str, Mapping[str, Any]], bool] | None,
) -> tuple[KnowledgeObservation, ...]:
    event_id = str(row.get("event_id_text") or "").strip()
    if not event_id:
        raise ValueError("raw_event_id_missing")
    payload = row.get("payload")
    if not isinstance(payload, Mapping):
        raise ValueError("payload_not_object")

    if row.get("source") == "synthetic_test" or payload.get("synthetic_test") is True:
        raise ValueError("synthetic_event_forbidden")
    # Knowledge snapshots are descriptive and distinct from predictive training.
    # Training authorization is intentionally not inferred by this reader.
    if payload.get("odds_included") is True:
        raise ValueError("odds_contamination_forbidden")

    competition = payload.get("competition")
    if not isinstance(competition, Mapping):
        raise ValueError("competition_metadata_missing")
    if str(competition.get("id")) != str(row.get("league_id")):
        raise ValueError("competition_id_mismatch")
    if competition.get("competition_type") != "league":
        raise ValueError("non_league_event_forbidden")

    raw_observations = payload.get("kte_observations")
    if not isinstance(raw_observations, list) or not raw_observations:
        raise ValueError("normalized_kte_observations_missing")

    output: list[KnowledgeObservation] = []
    for index, item in enumerate(raw_observations):
        if not isinstance(item, Mapping):
            raise ValueError("observation_not_object")
        dimension = item.get("dimension")
        if not isinstance(dimension, str) or not dimension.strip():
            raise ValueError("observation_dimension_missing")
        if "odds" in dimension.lower() or "cote" in dimension.lower():
            raise ValueError("odds_dimension_forbidden")

        season_id = item.get("season_id", payload.get("season"))
        if season_id not in SEASON_ORDER:
            raise ValueError("unsupported_or_missing_season")
        season_order = item.get("season_order", SEASON_ORDER[season_id])
        if isinstance(season_order, bool) or season_order != SEASON_ORDER[season_id]:
            raise ValueError("season_order_mismatch")

        p = item.get("provenance")
        if not isinstance(p, Mapping):
            raise ValueError("observation_provenance_missing")
        if p.get("certified") is not True:
            raise ValueError("uncertified_provenance")
        if not isinstance(p.get("certification_ref"), str) or not p["certification_ref"].strip():
            raise ValueError("certification_reference_missing")
        if certification_validator is None:
            raise ValueError("independent_certification_validator_required")
        if certification_validator(p["certification_ref"], p) is not True:
            raise ValueError("certification_reference_not_verified")
        if p.get("source") != row.get("source"):
            raise ValueError("provenance_source_mismatch")
        observed_at = _parse_aware(p.get("observed_at"), "observed_at")
        available_at = _parse_aware(p.get("available_at"), "available_at")
        provenance = Provenance(
            str(p.get("source") or row.get("source") or ""),
            observed_at,
            available_at,
            True,
            str(p.get("definition_version") or ""),
        )
        if not admissible_before(provenance, decision_time):
            raise ValueError("evidence_not_available_at_decision_time")

        scope_type = item.get("scope_type")
        scope_id = item.get("scope_id")
        observation_id = item.get("observation_id") or f"{event_id}:{index}"
        output.append(KnowledgeObservation(
            str(observation_id),
            str(competition.get("id")),
            str(scope_type),
            str(scope_id),
            dimension,
            str(season_id),
            int(season_order),
            item.get("value"),
            provenance,
            item.get("phase"),
        ))
    return tuple(output)


def adapt_raw_events(
    rows: Sequence[Mapping[str, Any]],
    decision_time: datetime,
    *,
    certification_validator: Callable[[str, Mapping[str, Any]], bool] | None = None,
) -> NeonAdaptationReport:
    """Convert canonical Neon raw-event envelopes; reject unsafe rows explicitly."""
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    accepted: list[KnowledgeObservation] = []
    rejected: list[RawEventRejection] = []
    seen: set[str] = set()
    for row in rows:
        event_id = str(row.get("event_id_text") or "<missing-event-id>")
        try:
            batch = _adapt_one(row, decision_time, certification_validator)
            duplicate = next((x.observation_id for x in batch if x.observation_id in seen), None)
            if duplicate is not None:
                raise ValueError("duplicate_observation_id")
            seen.update(x.observation_id for x in batch)
            accepted.extend(batch)
        except (TypeError, ValueError, KeyError) as exc:
            rejected.append(RawEventRejection(event_id, str(exc)))
    return NeonAdaptationReport(tuple(accepted), tuple(rejected), len(rows))


def read_neon_raw_events(
    connection: Any,
    run_ids: Sequence[int],
    decision_time: datetime,
    *,
    certification_validator: Callable[[str, Mapping[str, Any]], bool] | None = None,
) -> NeonAdaptationReport:
    """Read only the requested collection runs and adapt them without writing."""
    if not run_ids or any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in run_ids):
        raise ValueError("positive_run_ids_required")
    if len(set(run_ids)) != len(run_ids):
        raise ValueError("duplicate_run_ids")
    with connection.cursor() as cur:
        cur.execute(
            """SELECT raw_event_id,run_id,league_id,archived_at,source,
                      event_id_type,event_id_text,payload
               FROM public.kte_raw_events
               WHERE run_id = ANY(%s)
               ORDER BY run_id,raw_event_id""",
            (list(run_ids),),
        )
        names = [column[0] for column in cur.description]
        rows = [dict(zip(names, values)) for values in cur.fetchall()]
    return adapt_raw_events(rows, decision_time, certification_validator=certification_validator)
