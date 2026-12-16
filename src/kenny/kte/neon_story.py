"""Append-only, ordered Neon writer for the five KTE memory engines.

The module accepts already-normalized engine outputs. It never collects or
certifies source data, never fits a predictive model, and never writes odds/H2H.
A DB-API connection factory is injected so tests and dry-runs need no Neon URL.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import json
from typing import Any, Callable, Mapping, Sequence
from uuid import UUID, uuid4


ENGINE_DOMAINS = frozenset({
    "championship", "clubs", "mercato", "players", "longitudinal"
})
HISTORICAL_SEASONS = ("2023/24", "2024/25", "2025/26")
CURRENT_SEASON = "2026/27"
FORBIDDEN_KEYS = frozenset({
    "odds", "odd", "cote", "cotes", "h2h", "head_to_head",
    "headtohead", "betting_odds", "market_odds"
})


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _fingerprint(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name}_must_be_timezone_aware")


def _reject_forbidden_keys(value: Any, path: str = "payload") -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if normalized in FORBIDDEN_KEYS or normalized.startswith(("odds_", "cote_", "h2h_")):
                raise ValueError(f"forbidden_market_or_h2h_field:{path}.{key}")
            _reject_forbidden_keys(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _reject_forbidden_keys(nested, f"{path}[{index}]")


@dataclass(frozen=True, slots=True)
class EngineWrite:
    engine_domain: str
    scope_type: str
    scope_id: str
    dimension: str
    payload: Mapping[str, Any]
    source_fingerprint: str
    source_name: str
    evidence_refs: tuple[str, ...]
    temporal_classification: str
    title: str
    narrative: str
    observed_at: datetime | None = None
    available_at: datetime | None = None

    def validate(self, decision_time: datetime) -> None:
        if self.engine_domain not in ENGINE_DOMAINS:
            raise ValueError("unknown_engine_domain")
        for name in ("scope_type", "scope_id", "dimension", "source_fingerprint",
                     "source_name", "title", "narrative"):
            if not str(getattr(self, name)).strip():
                raise ValueError(f"{name}_required")
        if not isinstance(self.payload, Mapping):
            raise ValueError("engine_payload_must_be_an_object")
        _reject_forbidden_keys(self.payload)
        if self.temporal_classification not in {
            "pre_match_certified", "retrospective_only", "availability_unknown"
        }:
            raise ValueError("invalid_temporal_classification")
        if self.temporal_classification == "pre_match_certified":
            if self.observed_at is None or self.available_at is None:
                raise ValueError("pre_match_write_requires_observed_and_available_at")
            _aware(self.observed_at, "observed_at")
            _aware(self.available_at, "available_at")
            if self.available_at < self.observed_at:
                raise ValueError("available_at_before_observed_at")
            if self.available_at > decision_time - timedelta(hours=3):
                raise ValueError("pre_match_evidence_must_be_available_3h_before_decision")
        elif self.available_at is not None:
            _aware(self.available_at, "available_at")
        if self.observed_at is not None:
            _aware(self.observed_at, "observed_at")


@dataclass(frozen=True, slots=True)
class StoryStep:
    step_order: int
    stage_key: str
    event_time: datetime
    decision_time: datetime
    input_fingerprint: str
    title: str
    narrative: str
    metadata: Mapping[str, Any]

    def validate(self) -> None:
        if self.step_order < 0:
            raise ValueError("step_order_must_be_nonnegative")
        for name in ("stage_key", "input_fingerprint", "title", "narrative"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        _aware(self.event_time, "event_time")
        _aware(self.decision_time, "decision_time")
        if self.event_time > self.decision_time:
            raise ValueError("event_time_after_decision_time")
        _reject_forbidden_keys(self.metadata, "metadata")


def validate_step_payload(step: StoryStep, writes: Sequence[EngineWrite]) -> None:
    """Every engine must publish a state at every checkpoint, even if not yet observable."""
    step.validate()
    if not writes:
        raise ValueError("each_story_step_requires_all_five_engine_writes")
    domains = {write.engine_domain for write in writes}
    if domains != ENGINE_DOMAINS:
        missing = sorted(ENGINE_DOMAINS - domains)
        extra = sorted(domains - ENGINE_DOMAINS)
        raise ValueError(f"five_engine_checkpoint_incomplete:missing={missing}:extra={extra}")
    for write in writes:
        write.validate(step.decision_time)


def validate_stage_transition(step_order: int, stage_key: str, previous_stage_key: str | None) -> None:
    """Locks the opening sequence and then requires every Serie A matchday in order."""
    if step_order == 0:
        if stage_key != "preseason_mercato":
            raise ValueError("first_story_step_must_be_preseason_mercato")
        return
    if previous_stage_key is None:
        raise ValueError("previous_story_stage_required")
    if step_order == 1 and (previous_stage_key, stage_key) != (
        "preseason_mercato", "post_mercato_club_baseline"
    ):
        raise ValueError("mercato_must_precede_post_mercato_club_baseline")
    if step_order == 2 and (previous_stage_key, stage_key) != (
        "post_mercato_club_baseline", "season_day_001"
    ):
        raise ValueError("club_baseline_must_precede_season_day_001")
    if step_order == 3 and (previous_stage_key, stage_key) != (
        "season_day_001", "matchday_001"
    ):
        raise ValueError("season_day_001_must_precede_matchday_001")
    if previous_stage_key.startswith("matchday_"):
        try:
            previous_number = int(previous_stage_key.removeprefix("matchday_"))
        except ValueError as exc:
            raise ValueError("invalid_previous_matchday_stage") from exc
        if previous_number == 10:
            if stage_key != "checkpoint_first_10_matchdays":
                raise ValueError("first_10_matchdays_checkpoint_required")
        elif previous_number < 38:
            expected = f"matchday_{previous_number + 1:03d}"
            if stage_key != expected:
                raise ValueError(f"matchdays_must_be_written_in_order_expected:{expected}")
        elif previous_number == 38 and stage_key != "season_final":
            raise ValueError("season_final_checkpoint_required_after_matchday_038")
    if previous_stage_key == "checkpoint_first_10_matchdays" and stage_key != "matchday_011":
        raise ValueError("matchday_011_must_follow_first_10_matchdays_checkpoint")
    if previous_stage_key == "matchday_038" and stage_key != "season_final":
        raise ValueError("season_final_checkpoint_required_after_matchday_038")


class ChronologicalStoryWriter:
    """Persists one complete five-engine checkpoint atomically and idempotently."""

    def __init__(self, connection_factory: Callable[[], Any]):
        self._connection_factory = connection_factory

    def create_run(
        self,
        *,
        competition_id: str,
        competition_name: str,
        season_id: str,
        season_order: int,
        season_track: str,
        source_manifest_fingerprint: str,
        run_version: int = 1,
        run_id: UUID | None = None,
    ) -> UUID:
        if not competition_id.strip() or not competition_name.strip():
            raise ValueError("competition_identity_required")
        if season_track == "historical":
            if season_id not in HISTORICAL_SEASONS or season_order != HISTORICAL_SEASONS.index(season_id):
                raise ValueError("historical_season_order_mismatch")
        elif season_track == "current":
            if season_id != CURRENT_SEASON or season_order != 3:
                raise ValueError("current_season_must_be_separate_2026_27_track")
        else:
            raise ValueError("invalid_season_track")
        if not source_manifest_fingerprint.strip():
            raise ValueError("source_manifest_fingerprint_required")
        if run_version < 1:
            raise ValueError("run_version_must_be_positive")
        identifier = run_id or uuid4()
        connection = self._connection_factory()
        try:
            cursor = connection.cursor()
            cursor.execute(
                """INSERT INTO public.kte_story_runs
                   (run_id, competition_id, competition_name, season_id, season_order,
                    season_track, run_version, source_manifest_fingerprint)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (competition_id, season_id, season_track, run_version) DO NOTHING""",
                (str(identifier), competition_id, competition_name, season_id,
                 season_order, season_track, run_version, source_manifest_fingerprint),
            )
            cursor.execute(
                """SELECT run_id, source_manifest_fingerprint
                   FROM public.kte_story_runs
                   WHERE competition_id = %s AND season_id = %s AND season_track = %s
                     AND run_version = %s""",
                (competition_id, season_id, season_track, run_version),
            )
            row = cursor.fetchone()
            if row is None:
                raise RuntimeError("story_run_insert_not_visible")
            stored_id, stored_fingerprint = row
            if stored_fingerprint != source_manifest_fingerprint:
                raise ValueError("source_manifest_changed_create_a_new_versioned_run")
            connection.commit()
            return UUID(str(stored_id))
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def persist_step(
        self,
        *,
        run_id: UUID,
        competition_id: str,
        season_id: str,
        season_order: int,
        step: StoryStep,
        writes: Sequence[EngineWrite],
    ) -> str:
        validate_step_payload(step, writes)
        connection = self._connection_factory()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (str(run_id),))
            cursor.execute(
                """SELECT competition_id, season_id, season_order, status
                   FROM public.kte_story_runs WHERE run_id = %s FOR UPDATE""",
                (str(run_id),),
            )
            run = cursor.fetchone()
            if run is None:
                raise ValueError("unknown_story_run")
            if (run[0], run[1], int(run[2])) != (competition_id, season_id, season_order):
                raise ValueError("story_run_scope_mismatch")
            if run[3] != "building":
                raise ValueError("story_run_not_open_for_writes")

            cursor.execute(
                """SELECT step_id, status, input_fingerprint
                   FROM public.kte_story_steps
                   WHERE run_id = %s AND step_order = %s""",
                (str(run_id), step.step_order),
            )
            existing = cursor.fetchone()
            if existing is not None:
                if existing[1] == "completed" and existing[2] == step.input_fingerprint:
                    connection.commit()
                    return "already_persisted"
                raise ValueError("step_exists_with_different_or_incomplete_content")

            previous_stage_key = None
            if step.step_order > 0:
                cursor.execute(
                    """SELECT step_order, status, event_time, stage_key
                       FROM public.kte_story_steps
                       WHERE run_id = %s AND step_order = %s""",
                    (str(run_id), step.step_order - 1),
                )
                previous = cursor.fetchone()
                if previous is None or previous[1] != "completed":
                    raise ValueError("previous_story_step_not_completed")
                if step.event_time < previous[2]:
                    raise ValueError("story_event_time_must_be_chronological")
                previous_stage_key = previous[3]
            validate_stage_transition(step.step_order, step.stage_key, previous_stage_key)

            step_id = uuid4()
            cursor.execute(
                """INSERT INTO public.kte_story_steps
                   (step_id, run_id, step_order, stage_key, event_time, decision_time,
                    input_fingerprint, status, title, narrative, metadata)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'running', %s, %s, %s::jsonb)""",
                (str(step_id), str(run_id), step.step_order, step.stage_key,
                 step.event_time, step.decision_time, step.input_fingerprint,
                 step.title, step.narrative, _canonical(step.metadata)),
            )

            by_domain: dict[str, list[EngineWrite]] = {}
            for write in writes:
                by_domain.setdefault(write.engine_domain, []).append(write)

            for domain in sorted(ENGINE_DOMAINS):
                engine_key = f"{competition_id}:{domain}"
                cursor.execute(
                    """INSERT INTO public.kte_story_engine_registry
                       (engine_key, competition_id, engine_domain, display_name)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (competition_id, engine_domain)
                       DO UPDATE SET updated_at = now()""",
                    (engine_key, competition_id, domain, f"KTE {competition_name_for(domain)}"),
                )
                domain_writes = by_domain[domain]
                event_refs: set[str] = set()
                event_narrative: list[str] = []
                for write in domain_writes:
                    body = {
                        "payload": dict(write.payload),
                        "evidence_refs": list(write.evidence_refs),
                        "source_name": write.source_name,
                        "source_fingerprint": write.source_fingerprint,
                        "temporal_classification": write.temporal_classification,
                        "observed_at": write.observed_at.isoformat() if write.observed_at else None,
                        "available_at": write.available_at.isoformat() if write.available_at else None,
                    }
                    write_id = _fingerprint({
                        "run_id": str(run_id), "step_key": step.stage_key,
                        "engine_domain": domain, "scope_type": write.scope_type,
                        "scope_id": write.scope_id, "dimension": write.dimension,
                        "source_fingerprint": write.source_fingerprint,
                    })
                    cursor.execute(
                        """INSERT INTO public.kte_engine_story_writes
                           (write_id, run_id, step_id, engine_key, engine_domain,
                            competition_id, season_id, season_order, scope_type, scope_id,
                            dimension, payload, evidence_refs, source_fingerprint, source_name,
                            observed_at, available_at, temporal_classification)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                                   %s::jsonb, %s::jsonb, %s, %s, %s, %s, %s)
                           ON CONFLICT (write_id) DO NOTHING""",
                        (write_id, str(run_id), str(step_id), engine_key, domain,
                         competition_id, season_id, season_order, write.scope_type,
                         write.scope_id, write.dimension, _canonical(body["payload"]),
                         _canonical(body["evidence_refs"]), write.source_fingerprint,
                         write.source_name, write.observed_at, write.available_at,
                         write.temporal_classification),
                    )
                    event_refs.update(write.evidence_refs)
                    event_narrative.append(write.narrative)

                event_id = _fingerprint({
                    "run_id": str(run_id), "step_key": step.stage_key,
                    "engine_key": engine_key, "event_type": step.stage_key,
                    "input_fingerprint": step.input_fingerprint,
                })
                cursor.execute(
                    """INSERT INTO public.kte_engine_story_events
                       (story_event_id, run_id, step_id, engine_key, engine_domain,
                        step_order, event_time, event_type, title, narrative,
                        evidence_refs, metadata)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                       ON CONFLICT (story_event_id) DO NOTHING""",
                    (event_id, str(run_id), str(step_id), engine_key, domain,
                     step.step_order, step.event_time, step.stage_key, step.title,
                     " | ".join(event_narrative), _canonical(sorted(event_refs)),
                     _canonical({"stage_key": step.stage_key, "engine_domain": domain})),
                )

            cursor.execute(
                """UPDATE public.kte_story_steps
                   SET status = 'completed', completed_at = now()
                   WHERE step_id = %s""",
                (str(step_id),),
            )
            connection.commit()
            return "persisted"
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


def competition_name_for(domain: str) -> str:
    return {
        "championship": "Championship Memory",
        "clubs": "Club Memory",
        "mercato": "Mercato Memory",
        "players": "Player Memory",
        "longitudinal": "Longitudinal Memory",
    }[domain]
