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
    revise_five_memory_snapshot_incremental,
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




def _snapshot_identity_and_fingerprints(
    observations: Sequence[KnowledgeObservation], decision_time: datetime
) -> tuple[str, dict[str, str]]:
    """Vérifie l'identité globale sans recalculer les agrégats des connaissances."""
    rows_for_id = []
    fingerprints: dict[str, str] = {}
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
    identity = hashlib.sha256(json.dumps(
        {"decision_time": decision_time.isoformat(), "observations": rows_for_id},
        sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    return identity, fingerprints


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
        self, snapshot: FiveMemorySnapshot, observations: Sequence[KnowledgeObservation],
        *, verify_rebuild: bool = True,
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
        if verify_rebuild:
            # Mode complet conservé pour les appels de sauvegarde ordinaires.
            rebuilt = build_five_memory_snapshot(observations, decision_time)
            rebuilt_id = rebuilt.knowledge_snapshot.snapshot_id
            rebuilt_fingerprints = dict(rebuilt.evidence_fingerprints)
        else:
            # Chemin incrémental : vérifie identité et preuves sans réagréger
            # toutes les séries de connaissances.
            rebuilt_id, rebuilt_fingerprints = _snapshot_identity_and_fingerprints(
                observations, decision_time
            )
        if rebuilt_id != snapshot.knowledge_snapshot.snapshot_id:
            raise ValueError("snapshot_does_not_match_evidence")
        for oid, fingerprint in expected.items():
            if rebuilt_fingerprints.get(oid) != fingerprint:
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

    def load(self, snapshot_id: str | None = None, *, verify_rebuild: bool = True) -> StoredMemoryArtifact:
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
        if verify_rebuild:
            rebuilt = build_five_memory_snapshot(observations, snapshot.knowledge_snapshot.decision_time)
            rebuilt_id = rebuilt.knowledge_snapshot.snapshot_id
            rebuilt_fingerprints = dict(rebuilt.evidence_fingerprints)
        else:
            rebuilt_id, rebuilt_fingerprints = _snapshot_identity_and_fingerprints(
                observations, snapshot.knowledge_snapshot.decision_time
            )
        if rebuilt_id != snapshot_id:
            raise ValueError("snapshot_evidence_reconstruction_failed")
        if rebuilt_fingerprints != dict(snapshot.evidence_fingerprints):
            raise ValueError("snapshot_evidence_manifest_mismatch")
        return StoredMemoryArtifact(snapshot, observations, checksum, SCHEMA_VERSION)


@dataclass(frozen=True, slots=True)
class SelectedMemory:
    """Résultat d'une requête ciblée dans un snapshot vérifié."""

    snapshot_id: str
    domain: str
    knowledge: tuple[LearnedKnowledge, ...]
    changes: tuple[KnowledgeChange, ...]
    observations: tuple[KnowledgeObservation, ...]


def _matches_knowledge(
    row: LearnedKnowledge, *, competition_id: str | None, scope_id: str | None,
    season_id: str | None, phase: int | None, dimension_prefix: str | None,
) -> bool:
    return (
        (competition_id is None or row.competition_id == competition_id)
        and (scope_id is None or row.scope_id == scope_id)
        and (season_id is None or row.season_id == season_id)
        and (phase is None or row.phase == phase)
        and (dimension_prefix is None or row.dimension.startswith(dimension_prefix))
    )


def _matches_change(
    row: KnowledgeChange, *, competition_id: str | None, scope_id: str | None,
    season_id: str | None, phase: int | None, dimension_prefix: str | None,
) -> bool:
    return (
        (competition_id is None or row.competition_id == competition_id)
        and (scope_id is None or row.scope_id == scope_id)
        and (season_id is None or season_id in (row.from_season, row.to_season))
        and (phase is None or row.phase == phase)
        and (dimension_prefix is None or row.dimension.startswith(dimension_prefix))
    )


def _select_memory(
    self: FiveMemoryStore, domain: str, *, snapshot_id: str | None = None,
    competition_id: str | None = None, scope_id: str | None = None,
    season_id: str | None = None, phase: int | None = None,
    dimension_prefix: str | None = None,
) -> SelectedMemory:
    """Récupère un domaine sans parcourir les autres versions du stockage.

    Le snapshot choisi est vérifié intégralement avant filtrage. Les quatre
    domaines métier restent disjoints ; la vue longitudinale est un rapport
    de changements et non une cinquième source de faits indépendante.
    """
    domains = {"championship", "clubs", "mercato", "players", "longitudinal"}
    if domain not in domains:
        raise ValueError("invalid_memory_domain")
    if phase is not None and phase not in range(1, 7):
        raise ValueError("phase_must_be_between_1_and_6")
    if domain == "mercato" and dimension_prefix is not None and not dimension_prefix.startswith("mercato."):
        raise ValueError("mercato_dimension_must_use_mercato_prefix")
    artifact = self.load(snapshot_id)
    snap = artifact.snapshot
    if domain == "championship":
        source = snap.championship
        expected_scope = "championship"
        prefix = dimension_prefix
    elif domain == "clubs":
        source = tuple(x for x in snap.clubs if not x.dimension.startswith("mercato."))
        expected_scope = "club"
        prefix = dimension_prefix
    elif domain == "mercato":
        source = snap.mercato
        expected_scope = "club"
        prefix = dimension_prefix or "mercato."
        if not prefix.startswith("mercato."):
            raise ValueError("mercato_dimension_must_use_mercato_prefix")
    elif domain == "players":
        source = snap.players
        expected_scope = "player"
        prefix = dimension_prefix
    else:
        source = ()
        expected_scope = None
        prefix = dimension_prefix

    if domain == "longitudinal":
        changes = tuple(x for x in snap.longitudinal_changes
                        if _matches_change(x, competition_id=competition_id,
                                           scope_id=scope_id, season_id=season_id,
                                           phase=phase, dimension_prefix=prefix))
        related = tuple(x for x in snap.knowledge_snapshot.knowledge
                        if _matches_knowledge(x, competition_id=competition_id,
                                              scope_id=scope_id, season_id=season_id,
                                              phase=phase, dimension_prefix=prefix))
        selected_ids = {oid for item in related for oid in item.evidence_ids}
        observations = tuple(x for x in artifact.observations if x.observation_id in selected_ids)
        return SelectedMemory(snap.knowledge_snapshot.snapshot_id, domain,
                              related, changes, observations)

    selected = tuple(x for x in source
                     if x.scope_type == expected_scope
                     and _matches_knowledge(x, competition_id=competition_id,
                                            scope_id=scope_id, season_id=season_id,
                                            phase=phase, dimension_prefix=prefix))
    selected_ids = {oid for item in selected for oid in item.evidence_ids}
    observations = tuple(x for x in artifact.observations if x.observation_id in selected_ids)
    return SelectedMemory(snap.knowledge_snapshot.snapshot_id, domain,
                          selected, (), observations)


FiveMemoryStore.select = _select_memory


def _save_sharded(
    self, snapshot: FiveMemorySnapshot, observations: Sequence[KnowledgeObservation]
) -> StoredMemoryArtifact:
    """Sauvegarde le snapshot et ses fragments physiques par connaissance."""
    artifact = self.save(snapshot, observations)
    snapshot_id = snapshot.knowledge_snapshot.snapshot_id
    shard_root = self.root / "shards" / snapshot_id
    accepted_by_id = {row.observation_id: row for row in observations}
    domains = {
        "championship": snapshot.championship,
        "clubs": tuple(x for x in snapshot.clubs if not x.dimension.startswith("mercato.")),
        "mercato": snapshot.mercato,
        "players": snapshot.players,
    }
    entries: list[dict[str, Any]] = []

    def write_shard(domain: str, metadata: dict[str, Any], payload: dict[str, Any]) -> None:
        body = {"format": "kte-memory-shard", "schema_version": SCHEMA_VERSION,
                "snapshot_id": snapshot_id, "domain": domain, "metadata": metadata,
                "payload": payload}
        checksum = hashlib.sha256(_canonical(body)).hexdigest()
        envelope = {**body, "checksum_sha256": checksum}
        shard_key = hashlib.sha256(_canonical(metadata) + domain.encode("utf-8")).hexdigest()
        relative = Path("shards") / snapshot_id / domain / f"{shard_key}.json"
        destination = self.root / relative
        encoded = _canonical(envelope) + b"\n"
        if destination.exists():
            existing = json.loads(destination.read_text(encoding="utf-8"))
            if existing != envelope:
                raise FileExistsError("immutable_memory_shard_conflict")
        else:
            self._atomic_write(destination, encoded)
        entries.append({**metadata, "domain": domain, "path": relative.as_posix(),
                        "checksum_sha256": checksum})

    knowledge_by_key: dict[tuple[Any, ...], LearnedKnowledge] = {}
    for domain, rows in domains.items():
        for row in rows:
            key = (row.competition_id, row.scope_type, row.scope_id, row.dimension,
                   row.season_id, row.phase)
            knowledge_by_key[key] = row
            linked = [accepted_by_id[x] for x in row.evidence_ids if x in accepted_by_id]
            metadata = {
                "competition_id": row.competition_id, "scope_type": row.scope_type,
                "scope_id": row.scope_id, "season_id": row.season_id,
                "phase": row.phase, "dimension": row.dimension,
            }
            write_shard(domain, metadata, {
                "knowledge": _knowledge_to_dict(row), "changes": [],
                "observations": [_observation_to_dict(x) for x in linked],
            })

    for change in snapshot.longitudinal_changes:
        related: list[KnowledgeObservation] = []
        for season in (change.from_season, change.to_season):
            key = (change.competition_id, change.scope_type, change.scope_id,
                   change.dimension, season, change.phase)
            item = knowledge_by_key.get(key)
            if item:
                related.extend(accepted_by_id[x] for x in item.evidence_ids if x in accepted_by_id)
        unique = {x.observation_id: x for x in related}
        metadata = {
            "competition_id": change.competition_id, "scope_type": change.scope_type,
            "scope_id": change.scope_id, "season_id": change.to_season,
            "from_season": change.from_season, "to_season": change.to_season,
            "phase": change.phase, "dimension": change.dimension,
        }
        write_shard("longitudinal", metadata, {
            "knowledge": [], "changes": [_change_to_dict(change)],
            "observations": [_observation_to_dict(x) for x in unique.values()],
        })

    manifest_body = {
        "format": "kte-memory-shard-manifest", "schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id, "entries": entries,
    }
    manifest_checksum = hashlib.sha256(_canonical(manifest_body)).hexdigest()
    manifest = {**manifest_body, "checksum_sha256": manifest_checksum}
    manifest_path = shard_root / "manifest.json"
    encoded_manifest = _canonical(manifest) + b"\n"
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if old != manifest:
            raise FileExistsError("immutable_memory_manifest_conflict")
    else:
        self._atomic_write(manifest_path, encoded_manifest)
    pointer = {
        "format": "kte-memory-shard-pointer", "schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "manifest_path": (Path("shards") / snapshot_id / "manifest.json").as_posix(),
        "manifest_checksum_sha256": manifest_checksum,
    }
    self._atomic_write(self.root / "sharded-latest.json", _canonical(pointer) + b"\n")
    return artifact

def _select_sharded(
    self, domain: str, *, snapshot_id: str | None = None,
    competition_id: str | None = None, scope_id: str | None = None,
    season_id: str | None = None, phase: int | None = None,
    dimension_prefix: str | None = None,
) -> SelectedMemory:
    """Lit seulement les fragments correspondant au périmètre demandé."""
    domains = {"championship", "clubs", "mercato", "players", "longitudinal"}
    if domain not in domains:
        raise ValueError("invalid_memory_domain")
    if phase is not None and phase not in range(1, 7):
        raise ValueError("phase_must_be_between_1_and_6")
    if domain == "mercato":
        prefix = dimension_prefix or "mercato."
        if not prefix.startswith("mercato."):
            raise ValueError("mercato_dimension_must_use_mercato_prefix")
    else:
        prefix = dimension_prefix
    if snapshot_id is None:
        pointer_path = self.root / "sharded-latest.json"
        if not pointer_path.is_file():
            raise FileNotFoundError("sharded_memory_pointer_not_found")
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        if pointer.get("format") != "kte-memory-shard-pointer" or pointer.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported_sharded_pointer")
        snapshot_id = pointer["snapshot_id"]
        expected_path = (Path("shards") / snapshot_id / "manifest.json").as_posix()
        if pointer.get("manifest_path") != expected_path:
            raise ValueError("invalid_sharded_manifest_path")
        manifest_path = self.root / expected_path
        expected_manifest_checksum = pointer["manifest_checksum_sha256"]
    else:
        if not snapshot_id or len(snapshot_id) != 64 or any(c not in "0123456789abcdef" for c in snapshot_id):
            raise ValueError("invalid_snapshot_id")
        manifest_path = self.root / "shards" / snapshot_id / "manifest.json"
        expected_manifest_checksum = None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    body = {k: v for k, v in manifest.items() if k != "checksum_sha256"}
    checksum = hashlib.sha256(_canonical(body)).hexdigest()
    if (manifest.get("format") != "kte-memory-shard-manifest"
            or manifest.get("schema_version") != SCHEMA_VERSION
            or manifest.get("snapshot_id") != snapshot_id
            or checksum != manifest.get("checksum_sha256")
            or (expected_manifest_checksum is not None and checksum != expected_manifest_checksum)):
        raise ValueError("sharded_manifest_integrity_failure")

    knowledge: list[LearnedKnowledge] = []
    changes: list[KnowledgeChange] = []
    observations: dict[str, KnowledgeObservation] = {}
    for entry in manifest["entries"]:
        if entry["domain"] != domain:
            continue
        if competition_id is not None and entry["competition_id"] != competition_id:
            continue
        if scope_id is not None and entry["scope_id"] != scope_id:
            continue
        if season_id is not None:
            seasons = (entry.get("from_season"), entry.get("to_season")) if domain == "longitudinal" else (entry["season_id"],)
            if season_id not in seasons:
                continue
        if phase is not None and entry["phase"] != phase:
            continue
        if prefix is not None and not entry["dimension"].startswith(prefix):
            continue
        relative_shard = Path(entry["path"])
        if relative_shard.is_absolute() or ".." in relative_shard.parts:
            raise ValueError("invalid_memory_shard_path")
        shard_path = self.root / relative_shard
        envelope = json.loads(shard_path.read_text(encoding="utf-8"))
        shard_body = {k: v for k, v in envelope.items() if k != "checksum_sha256"}
        shard_checksum = hashlib.sha256(_canonical(shard_body)).hexdigest()
        if (envelope.get("format") != "kte-memory-shard"
                or envelope.get("schema_version") != SCHEMA_VERSION
                or envelope.get("snapshot_id") != entry.get("origin_snapshot_id", snapshot_id)
                or envelope.get("domain") != domain
                or envelope.get("metadata") != {k: v for k, v in entry.items() if k not in {"domain", "path", "checksum_sha256", "origin_snapshot_id"}}
                or shard_checksum != envelope.get("checksum_sha256")
                or shard_checksum != entry["checksum_sha256"]):
            raise ValueError("memory_shard_integrity_failure")
        payload = envelope["payload"]
        if domain == "longitudinal":
            changes.extend(_change_from_dict(x) for x in payload["changes"])
        else:
            if payload["knowledge"]:
                knowledge.append(_knowledge_from_dict(payload["knowledge"]))
        for row in payload["observations"]:
            item = _observation_from_dict(row)
            observations[item.observation_id] = item
    return SelectedMemory(snapshot_id, domain, tuple(knowledge), tuple(changes),
                          tuple(observations.values()))


FiveMemoryStore.save_sharded = _save_sharded
FiveMemoryStore.select_sharded = _select_sharded


@dataclass(frozen=True, slots=True)
class MemoryRevisionResult:
    """Résultat d'une révision explicite, avec sa trace d'audit."""
    artifact: StoredMemoryArtifact
    changed: bool
    revision_path: str | None
    affected_scopes: tuple[tuple[str, str, str, str, str], ...]
    added_evidence_ids: tuple[str, ...]
    corrected_evidence_ids: tuple[str, ...]
    retracted_evidence_ids: tuple[str, ...]


def _revise_memories(
    self: FiveMemoryStore,
    incoming_observations: Sequence[KnowledgeObservation],
    decision_time: datetime,
    *,
    retracted_observation_ids: Sequence[str] = (),
    previous_snapshot_id: str | None = None,
) -> MemoryRevisionResult:
    """Applique un delta explicite sans effacer les versions antérieures.

    Un identifiant déjà présent remplace l'observation correspondante (correction).
    Une suppression exige un identifiant de rétractation explicite. Les versions
    historiques restent dans snapshots/ et shards/. Les mises à jour concurrentes
    ou fondées sur une ancienne tête sont refusées.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    latest = self.load(verify_rebuild=False)
    base_id = previous_snapshot_id or latest.snapshot.knowledge_snapshot.snapshot_id
    if base_id != latest.snapshot.knowledge_snapshot.snapshot_id:
        raise ValueError("revision_base_is_not_latest")
    base = latest
    current_by_id = {row.observation_id: row for row in base.observations}

    incoming_by_id: dict[str, KnowledgeObservation] = {}
    for row in incoming_observations:
        if row.observation_id in incoming_by_id:
            raise ValueError("duplicate_incoming_observation_id")
        incoming_by_id[row.observation_id] = row

    retracted = tuple(sorted(set(retracted_observation_ids)))
    if len(retracted) != len(tuple(retracted_observation_ids)):
        raise ValueError("duplicate_retraction_id")
    if set(retracted) & set(incoming_by_id):
        raise ValueError("observation_cannot_be_retracted_and_replaced")
    missing = set(retracted) - set(current_by_id)
    if missing:
        raise ValueError("retraction_target_not_found")

    old_fingerprints = dict(base.snapshot.evidence_fingerprints)
    added: list[str] = []
    corrected: list[str] = []
    affected: set[tuple[str, str, str, str, str]] = set()
    affected_series: set[tuple[str, str, str, str, int | None]] = set()

    for oid, row in incoming_by_id.items():
        previous = current_by_id.get(oid)
        if previous is None:
            added.append(oid)
        elif _canonical(_observation_to_dict(previous)) != _canonical(_observation_to_dict(row)):
            corrected.append(oid)
        if previous is None or _canonical(_observation_to_dict(previous)) != _canonical(_observation_to_dict(row)):
            for item in (previous, row):
                if item is not None:
                    affected.add((item.competition_id, item.scope_type, item.scope_id,
                                  item.season_id, item.dimension))
                    affected_series.add((item.competition_id, item.scope_type, item.scope_id,
                                         item.dimension, item.phase))

    for oid in retracted:
        row = current_by_id[oid]
        affected.add((row.competition_id, row.scope_type, row.scope_id,
                      row.season_id, row.dimension))
        affected_series.add((row.competition_id, row.scope_type, row.scope_id,
                             row.dimension, row.phase))
        del current_by_id[oid]

    for oid, row in incoming_by_id.items():
        current_by_id[oid] = row

    active_rows = tuple(sorted(current_by_id.values(), key=lambda x: x.observation_id))
    # Une modification de l'instant de décision peut changer l'admissibilité
    # temporelle des preuves même sans delta entrant.
    for row in active_rows:
        was = admissible_before(row.provenance, base.snapshot.knowledge_snapshot.decision_time)
        now = admissible_before(row.provenance, decision_time)
        if was != now:
            affected_series.add((row.competition_id, row.scope_type, row.scope_id,
                                 row.dimension, row.phase))
    candidate = revise_five_memory_snapshot_incremental(
        base.snapshot, active_rows, decision_time, affected_series
    )
    if candidate.knowledge_snapshot.snapshot_id == base.snapshot.knowledge_snapshot.snapshot_id:
        return MemoryRevisionResult(base, False, None, (), (), (), ())

    artifact = self.save_sharded_incremental(
        candidate, active_rows, base.snapshot.knowledge_snapshot.snapshot_id, affected_series
    )
    new_fingerprints = dict(candidate.evidence_fingerprints)
    correction_records = []
    for oid in sorted(corrected):
        correction_records.append({
            "observation_id": oid,
            "previous_fingerprint": old_fingerprints.get(oid),
            "current_fingerprint": new_fingerprints.get(oid),
        })
    retraction_records = [
        {"observation_id": oid, "previous_fingerprint": old_fingerprints.get(oid)}
        for oid in retracted
    ]
    audit_body = {
        "format": "kte-memory-revision-audit",
        "schema_version": SCHEMA_VERSION,
        "previous_snapshot_id": base.snapshot.knowledge_snapshot.snapshot_id,
        "current_snapshot_id": candidate.knowledge_snapshot.snapshot_id,
        "decision_time": _dt(decision_time),
        "added_evidence_ids": sorted(added),
        "corrected_evidence": correction_records,
        "retracted_evidence": retraction_records,
        "affected_scopes": [list(x) for x in sorted(affected)],
    }
    audit_checksum = hashlib.sha256(_canonical(audit_body)).hexdigest()
    audit_envelope = {**audit_body, "checksum_sha256": audit_checksum}
    relative = Path("revisions") / f"{candidate.knowledge_snapshot.snapshot_id}.json"
    destination = self.root / relative
    encoded = _canonical(audit_envelope) + b"\n"
    if destination.exists():
        if json.loads(destination.read_text(encoding="utf-8")) != audit_envelope:
            raise FileExistsError("immutable_revision_audit_conflict")
    else:
        self._atomic_write(destination, encoded)

    return MemoryRevisionResult(
        artifact, True, relative.as_posix(), tuple(sorted(affected)),
        tuple(sorted(added)), tuple(sorted(corrected)), retracted,
    )


FiveMemoryStore.revise = _revise_memories


def _save_sharded_incremental(
    self: FiveMemoryStore, snapshot: FiveMemorySnapshot,
    observations: Sequence[KnowledgeObservation], previous_snapshot_id: str,
    affected_series: set[tuple[str, str, str, str, int | None]],
) -> StoredMemoryArtifact:
    """Réutilise les fragments immuables hors périmètre dans le nouveau manifeste."""
    artifact = self.save(snapshot, observations, verify_rebuild=False)
    old_path = self.root / "shards" / previous_snapshot_id / "manifest.json"
    old_manifest = json.loads(old_path.read_text(encoding="utf-8"))
    old_body = {k: v for k, v in old_manifest.items() if k != "checksum_sha256"}
    old_checksum = hashlib.sha256(_canonical(old_body)).hexdigest()
    if (old_manifest.get("format") != "kte-memory-shard-manifest"
            or old_manifest.get("schema_version") != SCHEMA_VERSION
            or old_manifest.get("snapshot_id") != previous_snapshot_id
            or old_checksum != old_manifest.get("checksum_sha256")):
        raise ValueError("previous_sharded_manifest_integrity_failure")

    snapshot_id = snapshot.knowledge_snapshot.snapshot_id
    entries = []
    for entry in old_manifest["entries"]:
        series = (entry["competition_id"], entry["scope_type"], entry["scope_id"],
                  entry["dimension"], entry["phase"])
        if series not in affected_series:
            entries.append({**entry, "origin_snapshot_id": entry.get("origin_snapshot_id", previous_snapshot_id)})

    accepted_by_id = {x.observation_id: x for x in observations}
    domains = {
        "championship": snapshot.championship,
        "clubs": tuple(x for x in snapshot.clubs if not x.dimension.startswith("mercato.")),
        "mercato": snapshot.mercato, "players": snapshot.players,
    }

    def write_new(domain, metadata, payload):
        body = {"format": "kte-memory-shard", "schema_version": SCHEMA_VERSION,
                "snapshot_id": snapshot_id, "domain": domain,
                "metadata": metadata, "payload": payload}
        checksum = hashlib.sha256(_canonical(body)).hexdigest()
        envelope = {**body, "checksum_sha256": checksum}
        key = hashlib.sha256(_canonical(metadata) + domain.encode("utf-8")).hexdigest()
        relative = Path("shards") / snapshot_id / domain / f"{key}.json"
        self._atomic_write(self.root / relative, _canonical(envelope) + b"\n")
        entries.append({**metadata, "domain": domain, "path": relative.as_posix(),
                        "checksum_sha256": checksum})

    knowledge_by_key = {}
    for domain, rows in domains.items():
        for row in rows:
            series = (row.competition_id, row.scope_type, row.scope_id,
                      row.dimension, row.phase)
            if series not in affected_series:
                continue
            knowledge_by_key[(row.competition_id, row.scope_type, row.scope_id,
                              row.dimension, row.season_id, row.phase)] = row
            linked = [accepted_by_id[x] for x in row.evidence_ids if x in accepted_by_id]
            metadata = {
                "competition_id": row.competition_id, "scope_type": row.scope_type,
                "scope_id": row.scope_id, "season_id": row.season_id,
                "phase": row.phase, "dimension": row.dimension,
            }
            write_new(domain, metadata, {
                "knowledge": _knowledge_to_dict(row), "changes": [],
                "observations": [_observation_to_dict(x) for x in linked],
            })

    for change in snapshot.longitudinal_changes:
        series = (change.competition_id, change.scope_type, change.scope_id,
                  change.dimension, change.phase)
        if series not in affected_series:
            continue
        linked = {}
        for season in (change.from_season, change.to_season):
            key = (change.competition_id, change.scope_type, change.scope_id,
                   change.dimension, season, change.phase)
            item = knowledge_by_key.get(key)
            if item:
                for oid in item.evidence_ids:
                    if oid in accepted_by_id:
                        linked[oid] = accepted_by_id[oid]
        metadata = {
            "competition_id": change.competition_id, "scope_type": change.scope_type,
            "scope_id": change.scope_id, "season_id": change.to_season,
            "from_season": change.from_season, "to_season": change.to_season,
            "phase": change.phase, "dimension": change.dimension,
        }
        write_new("longitudinal", metadata, {
            "knowledge": [], "changes": [_change_to_dict(change)],
            "observations": [_observation_to_dict(x) for x in linked.values()],
        })

    body = {"format": "kte-memory-shard-manifest", "schema_version": SCHEMA_VERSION,
            "snapshot_id": snapshot_id, "entries": entries}
    checksum = hashlib.sha256(_canonical(body)).hexdigest()
    manifest = {**body, "checksum_sha256": checksum}
    self._atomic_write(self.root / "shards" / snapshot_id / "manifest.json",
                       _canonical(manifest) + b"\n")
    pointer = {
        "format": "kte-memory-shard-pointer", "schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "manifest_path": (Path("shards") / snapshot_id / "manifest.json").as_posix(),
        "manifest_checksum_sha256": checksum,
    }
    self._atomic_write(self.root / "sharded-latest.json", _canonical(pointer) + b"\n")
    return artifact


FiveMemoryStore.save_sharded_incremental = _save_sharded_incremental


# Consolidation persistée avec chaque snapshot
def _consolidated_to_dict(item):
    return {
        "competition_id": item.competition_id,
        "scope_type": item.scope_type,
        "scope_id": item.scope_id,
        "dimension": item.dimension,
        "phase": item.phase,
        "classification": item.classification,
        "seasons": list(item.seasons),
        "seasonal_values": [list(x) for x in item.seasonal_values],
        "evidence_ids": list(item.evidence_ids),
        "status": item.status,
    }


def _write_consolidation(self, snapshot_id, observations, decision_time):
    from .knowledge_engine import build_consolidated_knowledge

    items = build_consolidated_knowledge(observations, decision_time)
    body = {
        "format": "kte-consolidated-knowledge",
        "schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "decision_time": _dt(decision_time),
        "items": [_consolidated_to_dict(x) for x in items],
    }
    checksum = hashlib.sha256(_canonical(body)).hexdigest()
    envelope = {**body, "checksum_sha256": checksum}
    path = self.root / "consolidations" / f"{snapshot_id}.json"
    encoded = _canonical(envelope) + b"\\n"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing != envelope:
            raise FileExistsError("immutable_consolidation_conflict")
    else:
        self._atomic_write(path, encoded)
    return tuple(items)


def _load_consolidated(self, snapshot_id=None):
    from .knowledge_engine import ConsolidatedKnowledge, build_consolidated_knowledge

    artifact = self.load(snapshot_id, verify_rebuild=False)
    actual_id = artifact.snapshot.knowledge_snapshot.snapshot_id
    path = self.root / "consolidations" / f"{actual_id}.json"
    if not path.is_file():
        raise FileNotFoundError("consolidation_snapshot_not_found")
    envelope = json.loads(path.read_text(encoding="utf-8"))
    body = {k: v for k, v in envelope.items() if k != "checksum_sha256"}
    checksum = hashlib.sha256(_canonical(body)).hexdigest()
    if (envelope.get("format") != "kte-consolidated-knowledge"
            or envelope.get("schema_version") != SCHEMA_VERSION
            or envelope.get("snapshot_id") != actual_id
            or checksum != envelope.get("checksum_sha256")):
        raise ValueError("consolidation_integrity_failure")
    expected = build_consolidated_knowledge(
        artifact.observations, artifact.snapshot.knowledge_snapshot.decision_time
    )
    expected_items = [_consolidated_to_dict(x) for x in expected]
    if envelope.get("items") != expected_items:
        raise ValueError("consolidation_reconstruction_mismatch")
    return tuple(ConsolidatedKnowledge(
        x["competition_id"], x["scope_type"], x["scope_id"], x["dimension"],
        x["phase"], x["classification"], tuple(x["seasons"]),
        tuple((v[0], v[1], v[2], v[3]) for v in x["seasonal_values"]),
        tuple(x["evidence_ids"]), x["status"],
    ) for x in envelope["items"])


def _select_consolidated(
    self, *, snapshot_id=None, competition_id=None, scope_type=None,
    scope_id=None, dimension=None, phase=None, classification=None,
):
    if phase is not None and phase not in range(1, 7):
        raise ValueError("phase_must_be_between_1_and_6")
    return tuple(x for x in self.load_consolidated(snapshot_id)
                 if (competition_id is None or x.competition_id == competition_id)
                 and (scope_type is None or x.scope_type == scope_type)
                 and (scope_id is None or x.scope_id == scope_id)
                 and (dimension is None or x.dimension == dimension)
                 and (phase is None or x.phase == phase)
                 and (classification is None or x.classification == classification))


_original_save_with_consolidation = FiveMemoryStore.save


def _save_with_consolidation(self, snapshot, observations, *, verify_rebuild=True):
    artifact = _original_save_with_consolidation(
        self, snapshot, observations, verify_rebuild=verify_rebuild
    )
    _write_consolidation(
        self, snapshot.knowledge_snapshot.snapshot_id, observations,
        snapshot.knowledge_snapshot.decision_time,
    )
    return artifact


FiveMemoryStore.save = _save_with_consolidation
FiveMemoryStore.load_consolidated = _load_consolidated
FiveMemoryStore.select_consolidated = _select_consolidated
