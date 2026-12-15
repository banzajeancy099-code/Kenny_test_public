"""Stockage local immuable et vérifiable des instantanés de mémoire KTE.

Aucun accès réseau/Neon. Chaque version est un fichier JSON immuable avec
empreinte SHA-256, manifeste complet des observations et pointeur latest atomique.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Sequence

from .knowledge_engine import (
    FiveMemorySnapshot, KnowledgeChange, KnowledgeObservation, KnowledgeSnapshot,
    LearnedKnowledge, MemoryRevision, build_five_memory_snapshot,
)
from .longitudinal_engines import Provenance, admissible_before

SCHEMA_VERSION = 1
STORE_FORMAT = "kte-five-memory-snapshot"


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _dt(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("stored_datetime_must_be_timezone_aware")
    return value.isoformat()


def _observation_to_dict(row: KnowledgeObservation) -> dict[str, Any]:
    return {
        "observation_id": row.observation_id,
        "competition_id": row.competition_id,
        "scope_type": row.scope_type,
        "scope_id": row.scope_id,
        "dimension": row.dimension,
        "season_id": row.season_id,
        "season_order": row.season_order,
        "value": row.value,
        "phase": row.phase,
        "provenance": {
            "source": row.provenance.source,
            "observed_at": _dt(row.provenance.observed_at),
            "available_at": _dt(row.provenance.available_at),
            "certified": row.provenance.certified,
            "definition_version": row.provenance.definition_version,
        },
    }


def _observation_from_dict(data: dict[str, Any]) -> KnowledgeObservation:
    p = data["provenance"]
    return KnowledgeObservation(
        data["observation_id"], data["competition_id"], data["scope_type"],
        data["scope_id"], data["dimension"], data["season_id"],
        data["season_order"], data["value"],
        Provenance(p["source"], datetime.fromisoformat(p["observed_at"]),
                   datetime.fromisoformat(p["available_at"]), p["certified"],
                   p["definition_version"]),
        data.get("phase"),
    )


def _knowledge_to_dict(row: LearnedKnowledge) -> dict[str, Any]:
    return {
        "competition_id": row.competition_id, "scope_type": row.scope_type,
        "scope_id": row.scope_id, "dimension": row.dimension,
        "season_id": row.season_id, "season_order": row.season_order,
        "phase": row.phase, "observations": row.observations,
        "numeric_mean": row.numeric_mean, "numeric_min": row.numeric_min,
        "numeric_max": row.numeric_max, "category_counts": dict(row.category_counts),
        "evidence_ids": list(row.evidence_ids), "status": row.status,
    }


def _knowledge_from_dict(data: dict[str, Any]) -> LearnedKnowledge:
    return LearnedKnowledge(
        data["competition_id"], data["scope_type"], data["scope_id"],
        data["dimension"], data["season_id"], data["season_order"],
        data["phase"], data["observations"], data["numeric_mean"],
        data["numeric_min"], data["numeric_max"], dict(data["category_counts"]),
        tuple(data["evidence_ids"]), data["status"],
    )


def _change_to_dict(row: KnowledgeChange) -> dict[str, Any]:
    return {
        "competition_id": row.competition_id, "scope_type": row.scope_type,
        "scope_id": row.scope_id, "dimension": row.dimension, "phase": row.phase,
        "from_season": row.from_season, "to_season": row.to_season,
        "from_observations": row.from_observations, "to_observations": row.to_observations,
        "numeric_mean_delta": row.numeric_mean_delta,
        "category_counts_changed": row.category_counts_changed, "status": row.status,
    }


def _change_from_dict(data: dict[str, Any]) -> KnowledgeChange:
    return KnowledgeChange(
        data["competition_id"], data["scope_type"], data["scope_id"],
        data["dimension"], data["phase"], data["from_season"], data["to_season"],
        data["from_observations"], data["to_observations"],
        data["numeric_mean_delta"], data["category_counts_changed"], data["status"],
    )


def _snapshot_to_dict(snapshot: FiveMemorySnapshot) -> dict[str, Any]:
    base = snapshot.knowledge_snapshot
    return {
        "knowledge_snapshot": {
            "snapshot_id": base.snapshot_id, "decision_time": _dt(base.decision_time),
            "knowledge": [_knowledge_to_dict(x) for x in base.knowledge],
            "changes": [_change_to_dict(x) for x in base.changes],
            "accepted_observations": base.accepted_observations,
            "rejected_observations": base.rejected_observations, "status": base.status,
        },
        "championship": [_knowledge_to_dict(x) for x in snapshot.championship],
        "clubs": [_knowledge_to_dict(x) for x in snapshot.clubs],
        "mercato": [_knowledge_to_dict(x) for x in snapshot.mercato],
        "players": [_knowledge_to_dict(x) for x in snapshot.players],
        "longitudinal_changes": [_change_to_dict(x) for x in snapshot.longitudinal_changes],
        "revision": {
            "previous_snapshot_id": snapshot.revision.previous_snapshot_id,
            "current_snapshot_id": snapshot.revision.current_snapshot_id,
            "added_evidence_ids": list(snapshot.revision.added_evidence_ids),
            "removed_evidence_ids": list(snapshot.revision.removed_evidence_ids),
            "changed_evidence_ids": list(snapshot.revision.changed_evidence_ids),
            "status": snapshot.revision.status,
        },
        "evidence_fingerprints": [list(x) for x in snapshot.evidence_fingerprints],
    }


def _snapshot_from_dict(data: dict[str, Any]) -> FiveMemorySnapshot:
    base = data["knowledge_snapshot"]
    knowledge = tuple(_knowledge_from_dict(x) for x in base["knowledge"])
    changes = tuple(_change_from_dict(x) for x in base["changes"])
    base_snapshot = KnowledgeSnapshot(
        base["snapshot_id"], datetime.fromisoformat(base["decision_time"]),
        knowledge, changes, base["accepted_observations"],
        base["rejected_observations"], base["status"],
    )
    rev = data["revision"]
    revision = MemoryRevision(
        rev["previous_snapshot_id"], rev["current_snapshot_id"],
        tuple(rev["added_evidence_ids"]), tuple(rev["removed_evidence_ids"]),
        tuple(rev["changed_evidence_ids"]), rev["status"],
    )
    return FiveMemorySnapshot(
        base_snapshot,
        tuple(_knowledge_from_dict(x) for x in data["championship"]),
        tuple(_knowledge_from_dict(x) for x in data["clubs"]),
        tuple(_knowledge_from_dict(x) for x in data["mercato"]),
        tuple(_knowledge_from_dict(x) for x in data["players"]),
        tuple(_change_from_dict(x) for x in data["longitudinal_changes"]),
        revision, tuple((x[0], x[1]) for x in data["evidence_fingerprints"]),
    )


@dataclass(frozen=True, slots=True)
class StoredMemoryArtifact:
    snapshot: FiveMemorySnapshot
    observations: tuple[KnowledgeObservation, ...]
    checksum: str
    schema_version: int


class FiveMemoryStore:
    """Dépôt local append-only. Le chemin doit être fourni explicitement."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _atomic_write(self, destination: Path, data: bytes) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=".kte-tmp-", dir=str(destination.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, destination)
            try:
                dir_fd = os.open(destination.parent, os.O_RDONLY)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
            except OSError:
                pass
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def save(
        self, snapshot: FiveMemorySnapshot, observations: Sequence[KnowledgeObservation]
    ) -> StoredMemoryArtifact:
        decision_time = snapshot.knowledge_snapshot.decision_time
        seen: set[str] = set()
        for row in observations:
            if row.observation_id in seen:
                raise ValueError("duplicate_observation_id")
            seen.add(row.observation_id)
        accepted = {
            row.observation_id: row for row in observations
            if admissible_before(row.provenance, decision_time)
        }
        expected = dict(snapshot.evidence_fingerprints)
        if set(accepted) != set(expected):
            raise ValueError("evidence_manifest_does_not_match_snapshot")
        # Recompute to ensure the caller did not pair unrelated proof with a snapshot.
        rebuilt = build_five_memory_snapshot(observations, decision_time)
        if rebuilt.knowledge_snapshot.snapshot_id != snapshot.knowledge_snapshot.snapshot_id:
            raise ValueError("snapshot_does_not_match_evidence")
        for oid, fingerprint in expected.items():
            if dict(rebuilt.evidence_fingerprints).get(oid) != fingerprint:
                raise ValueError("evidence_fingerprint_mismatch")

        payload = {
            "snapshot": _snapshot_to_dict(snapshot),
            "observations": [_observation_to_dict(row) for row in observations],
        }
        checksum = hashlib.sha256(_canonical(payload)).hexdigest()
        envelope = {
            "format": STORE_FORMAT, "schema_version": SCHEMA_VERSION,
            "snapshot_id": snapshot.knowledge_snapshot.snapshot_id,
            "checksum_sha256": checksum, "payload": payload,
        }
        destination = self.root / "snapshots" / f"{snapshot.knowledge_snapshot.snapshot_id}.json"
        encoded = _canonical(envelope) + b"\n"
        if destination.exists():
            existing = json.loads(destination.read_text(encoding="utf-8"))
            if existing != envelope:
                raise FileExistsError("immutable_snapshot_id_conflict")
        else:
            self._atomic_write(destination, encoded)
        pointer = {
            "format": STORE_FORMAT, "schema_version": SCHEMA_VERSION,
            "snapshot_id": snapshot.knowledge_snapshot.snapshot_id,
            "checksum_sha256": checksum,
        }
        self._atomic_write(self.root / "latest.json", _canonical(pointer) + b"\n")
        return StoredMemoryArtifact(snapshot, tuple(observations), checksum, SCHEMA_VERSION)

    def load(self, snapshot_id: str | None = None) -> StoredMemoryArtifact:
        if snapshot_id is None:
            pointer_path = self.root / "latest.json"
            if not pointer_path.is_file():
                raise FileNotFoundError("latest_snapshot_not_found")
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            if pointer.get("format") != STORE_FORMAT or pointer.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("unsupported_latest_pointer_format")
            snapshot_id = pointer["snapshot_id"]
            expected_checksum = pointer["checksum_sha256"]
        else:
            expected_checksum = None
        if not snapshot_id or any(ch not in "0123456789abcdef" for ch in snapshot_id) or len(snapshot_id) != 64:
            raise ValueError("invalid_snapshot_id")
        path = self.root / "snapshots" / f"{snapshot_id}.json"
        envelope = json.loads(path.read_text(encoding="utf-8"))
        if envelope.get("format") != STORE_FORMAT or envelope.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported_snapshot_format")
        if envelope.get("snapshot_id") != snapshot_id:
            raise ValueError("snapshot_id_mismatch")
        payload = envelope["payload"]
        checksum = hashlib.sha256(_canonical(payload)).hexdigest()
        if checksum != envelope.get("checksum_sha256") or (
            expected_checksum is not None and checksum != expected_checksum
        ):
            raise ValueError("snapshot_checksum_mismatch")
        snapshot = _snapshot_from_dict(payload["snapshot"])
        observations = tuple(_observation_from_dict(x) for x in payload["observations"])
        if snapshot.knowledge_snapshot.snapshot_id != snapshot_id:
            raise ValueError("snapshot_payload_id_mismatch")
        rebuilt = build_five_memory_snapshot(observations, snapshot.knowledge_snapshot.decision_time)
        if rebuilt.knowledge_snapshot.snapshot_id != snapshot_id:
            raise ValueError("snapshot_evidence_reconstruction_failed")
        if dict(rebuilt.evidence_fingerprints) != dict(snapshot.evidence_fingerprints):
            raise ValueError("snapshot_evidence_manifest_mismatch")
        return StoredMemoryArtifact(snapshot, observations, checksum, SCHEMA_VERSION)
