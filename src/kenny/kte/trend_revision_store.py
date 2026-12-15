"""Révisions dérivées append-only de la cinquième mémoire longitudinale.

Les patterns ne deviennent jamais des preuves primaires certifiées : ils restent
des artefacts dérivés, liés à un snapshot parent et à ses identifiants de preuves.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
from typing import Sequence

from .memory_store import FiveMemoryStore
from .trend_detection import LongitudinalPattern


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field}_must_be_timezone_aware")


def _pattern_dict(pattern: LongitudinalPattern) -> dict:
    return {
        "competition_id": pattern.competition_id,
        "scope_type": pattern.scope_type,
        "scope_id": pattern.scope_id,
        "dimension": pattern.dimension,
        "classification": pattern.classification,
        "windows": list(pattern.windows),
        "window_values": [list(row) for row in pattern.window_values],
        "evidence_ids": list(pattern.evidence_ids),
        "related_events": [list(row) for row in pattern.related_events],
        "interpretation": pattern.interpretation,
    }


def _pattern_from_dict(data: dict) -> LongitudinalPattern:
    return LongitudinalPattern(
        data["competition_id"], data["scope_type"], data["scope_id"],
        data["dimension"], data["classification"], tuple(data["windows"]),
        tuple((row[0], row[1], row[2], row[3]) for row in data["window_values"]),
        tuple(data["evidence_ids"]), tuple(tuple(row) for row in data["related_events"]),
        data["interpretation"],
    )


@dataclass(frozen=True, slots=True)
class TrendMemoryRevision:
    revision_id: str
    parent_snapshot_id: str
    generated_at: datetime
    patterns: tuple[LongitudinalPattern, ...]
    source_evidence_ids: tuple[str, ...]
    status: str = "DERIVED_LONGITUDINAL_REVISION_NOT_PRIMARY_EVIDENCE"


class TrendRevisionStore:
    """Ajoute des révisions descriptives au longitudinal sans modifier le snapshot parent."""

    def __init__(self, memory_store: FiveMemoryStore):
        self.memory_store = memory_store

    def save(
        self, parent_snapshot_id: str, patterns: Sequence[LongitudinalPattern],
        generated_at: datetime,
    ) -> TrendMemoryRevision:
        _aware(generated_at, "generated_at")
        parent = self.memory_store.load(parent_snapshot_id)
        if generated_at < parent.snapshot.knowledge_snapshot.decision_time:
            raise ValueError("trend_revision_generated_before_parent_decision")
        accepted_ids = {
            row.observation_id for row in parent.observations
            if row.observation_id in dict(parent.snapshot.evidence_fingerprints)
        }
        ordered_patterns = tuple(patterns)
        evidence_ids = tuple(sorted({oid for item in ordered_patterns for oid in item.evidence_ids}))
        if not set(evidence_ids).issubset(accepted_ids):
            raise ValueError("trend_revision_references_unknown_or_uncertified_evidence")
        for item in ordered_patterns:
            if not item.evidence_ids:
                raise ValueError("trend_pattern_requires_source_evidence")
            if item.scope_type not in {"championship", "club"}:
                raise ValueError("invalid_derived_trend_scope")
            if item.interpretation != "descriptive_observation_not_causal":
                raise ValueError("causal_trend_interpretation_forbidden")

        body = {
            "format": "kte-derived-trend-memory-revision",
            "schema_version": 1,
            "parent_snapshot_id": parent_snapshot_id,
            "generated_at": generated_at.isoformat(),
            "status": "DERIVED_LONGITUDINAL_REVISION_NOT_PRIMARY_EVIDENCE",
            "patterns": [_pattern_dict(item) for item in ordered_patterns],
            "source_evidence_ids": list(evidence_ids),
            "evidence_role": "references_only_never_promoted_to_certified_observation",
            "domain": "longitudinal",
        }
        revision_id = hashlib.sha256(_canonical(body)).hexdigest()
        envelope = {**body, "revision_id": revision_id,
                    "checksum_sha256": hashlib.sha256(_canonical(body)).hexdigest()}
        destination = (self.memory_store.root / "trend_revisions" /
                       parent_snapshot_id / f"{revision_id}.json")
        encoded = _canonical(envelope) + b"\\n"
        if destination.exists():
            if json.loads(destination.read_text(encoding="utf-8")) != envelope:
                raise FileExistsError("immutable_trend_revision_conflict")
        else:
            self.memory_store._atomic_write(destination, encoded)
        return TrendMemoryRevision(revision_id, parent_snapshot_id, generated_at,
                                   ordered_patterns, evidence_ids)

    def load(self, parent_snapshot_id: str) -> tuple[TrendMemoryRevision, ...]:
        parent = self.memory_store.load(parent_snapshot_id)
        accepted_ids = set(dict(parent.snapshot.evidence_fingerprints))
        directory = self.memory_store.root / "trend_revisions" / parent_snapshot_id
        if not directory.exists():
            return ()
        output = []
        for path in sorted(directory.glob("*.json")):
            envelope = json.loads(path.read_text(encoding="utf-8"))
            body = {key: value for key, value in envelope.items()
                    if key not in {"revision_id", "checksum_sha256"}}
            checksum = hashlib.sha256(_canonical(body)).hexdigest()
            if (envelope.get("format") != "kte-derived-trend-memory-revision"
                    or envelope.get("schema_version") != 1
                    or envelope.get("parent_snapshot_id") != parent_snapshot_id
                    or checksum != envelope.get("checksum_sha256")
                    or checksum != envelope.get("revision_id")
                    or path.stem != checksum):
                raise ValueError("trend_revision_integrity_failure")
            evidence = tuple(envelope["source_evidence_ids"])
            if not set(evidence).issubset(accepted_ids):
                raise ValueError("trend_revision_evidence_manifest_mismatch")
            patterns = tuple(_pattern_from_dict(row) for row in envelope["patterns"])
            if tuple(sorted({oid for row in patterns for oid in row.evidence_ids})) != evidence:
                raise ValueError("trend_revision_pattern_evidence_mismatch")
            output.append(TrendMemoryRevision(
                checksum, parent_snapshot_id,
                datetime.fromisoformat(envelope["generated_at"]),
                patterns, evidence, envelope["status"],
            ))
        return tuple(output)
