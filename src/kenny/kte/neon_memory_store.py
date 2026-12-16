"""Persistence adapter from KTE's immutable five-memory snapshots to Neon/Postgres.

The caller supplies an already-authenticated DB-API connection. This module does
not read environment variables, create connections, train models, or certify
evidence. It writes only explicit snapshots and story events.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime
from typing import Any

from .knowledge_engine import FiveMemorySnapshot
from .memory_store import (
    _observation_to_dict, _snapshot_to_dict,
    _snapshot_identity_and_fingerprints,
)
from .knowledge_engine import KnowledgeObservation
from .longitudinal_engines import admissible_before


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class NeonMemoryStore:
    """Explicit writer for one engine/competition using a caller-owned connection."""

    def __init__(self, connection: Any):
        self.connection = connection

    def register_engine(
        self, *, engine_id: str, display_name: str, competition_id: str,
        competition_name: str, status: str = "building",
    ) -> None:
        if not all(x and x.strip() for x in (engine_id, display_name, competition_id, competition_name)):
            raise ValueError("engine_identity_fields_required")
        if status not in {"building", "awaiting_certification", "certified", "retired"}:
            raise ValueError("invalid_engine_status")
        with self.connection.cursor() as cur:
            cur.execute(
                """INSERT INTO public.kte_engine_registry
                   (engine_id, display_name, competition_id, competition_name, status)
                   VALUES (%s,%s,%s,%s,%s)
                   ON CONFLICT (engine_id) DO UPDATE SET
                     display_name=EXCLUDED.display_name,
                     competition_name=EXCLUDED.competition_name,
                     status=EXCLUDED.status, updated_at=now()
                   WHERE public.kte_engine_registry.competition_id=EXCLUDED.competition_id""",
                (engine_id, display_name, competition_id, competition_name, status),
            )
            if cur.rowcount != 1:
                raise ValueError("engine_id_competition_scope_conflict")
        self.connection.commit()

    def save_snapshot(
        self, *, engine_id: str, version_label: str, snapshot: FiveMemorySnapshot,
        observations: tuple[KnowledgeObservation, ...] | list[KnowledgeObservation],
        snapshot_kind: str = "knowledge", season_id: str | None = None,
        status: str = "awaiting_evidence",
    ) -> str:
        if snapshot_kind not in {"knowledge", "longitudinal", "training_evaluation", "release"}:
            raise ValueError("invalid_snapshot_kind")
        # La persistance de mémoire ne certifie jamais un snapshot. La validation
        # doit venir d’un processus d’audit distinct, après preuves indépendantes.
        if status not in {"draft", "awaiting_evidence"}:
            raise ValueError("neon_adapter_cannot_certify_snapshot")
        decision_time = snapshot.knowledge_snapshot.decision_time
        seen: set[str] = set()
        for row in observations:
            if row.observation_id in seen:
                raise ValueError("duplicate_observation_id")
            seen.add(row.observation_id)
            if row.competition_id != self._engine_competition(engine_id):
                raise ValueError("cross_competition_snapshot_rejected")
        accepted = [row for row in observations if admissible_before(row.provenance, decision_time)]
        expected = dict(snapshot.evidence_fingerprints)
        rebuilt_id, rebuilt_fingerprints = _snapshot_identity_and_fingerprints(
            observations, decision_time
        )
        if rebuilt_id != snapshot.knowledge_snapshot.snapshot_id:
            raise ValueError("snapshot_does_not_match_evidence")
        if rebuilt_fingerprints != expected:
            raise ValueError("snapshot_evidence_manifest_mismatch")
        actual = {row.observation_id for row in accepted}
        payload = {
            "snapshot": _snapshot_to_dict(snapshot),
            "observations": [_observation_to_dict(row) for row in observations],
        }
        fingerprint = hashlib.sha256(_json(payload).encode("utf-8")).hexdigest()
        snapshot_id = snapshot.knowledge_snapshot.snapshot_id
        try:
            with self.connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO public.kte_engine_snapshots
                       (snapshot_id,engine_id,season_id,snapshot_kind,version_label,
                        decision_time,status,accepted_observations,rejected_observations,
                        evidence_fingerprint,payload)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)""",
                    (snapshot_id, engine_id, season_id, snapshot_kind, version_label,
                     decision_time, status, snapshot.knowledge_snapshot.accepted_observations,
                     snapshot.knowledge_snapshot.rejected_observations, fingerprint, _json(payload)),
                )
                revision = snapshot.revision
                event_type = "memory_created" if not revision.previous_snapshot_id else "evidence_added"
                narrative = (
                    f"Snapshot {version_label}: {len(accepted)} observations admissibles; "
                    f"{snapshot.knowledge_snapshot.rejected_observations} observations rejetées. "
                    f"Révision: {revision.status}."
                )
                cur.execute(
                    """INSERT INTO public.kte_engine_story_events
                       (story_event_id,engine_id,snapshot_id,event_type,occurred_at,title,narrative,evidence_refs,metadata)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb)""",
                    (f"{snapshot_id}:story", engine_id, snapshot_id, event_type,
                     decision_time, f"Mémoire {version_label}", narrative,
                     _json(sorted(actual)), _json({"revision_status": revision.status})),
                )

                # Persist normalized rows for each of the five independently
                # queryable memory layers. Snapshot JSON remains the immutable
                # source of truth; these rows are indexed projections.
                layer_items = (
                    ("championship", snapshot.championship),
                    ("clubs", snapshot.clubs),
                    ("mercato", snapshot.mercato),
                    ("players", snapshot.players),
                )
                normalized = []
                for layer, items in layer_items:
                    for item in items:
                        body = asdict(item)
                        refs = list(item.evidence_ids)
                        normalized.append((layer, body, refs))
                for change in snapshot.longitudinal_changes:
                    body = asdict(change)
                    refs = sorted(
                        row.observation_id for row in observations
                        if row.competition_id == change.competition_id
                        and row.scope_type == change.scope_type
                        and row.scope_id == change.scope_id
                        and row.dimension == change.dimension
                        and row.phase == change.phase
                        and row.season_id in {change.from_season, change.to_season}
                        and admissible_before(row.provenance, decision_time)
                    )
                    normalized.append(("longitudinal", body, refs))

                for layer, body, refs in normalized:
                    item_id = hashlib.sha256(
                        _json({"snapshot_id": snapshot_id, "layer": layer, "payload": body}).encode("utf-8")
                    ).hexdigest()
                    cur.execute(
                        """INSERT INTO public.kte_engine_memory_items
                           (memory_item_id,engine_id,snapshot_id,competition_id,memory_layer,
                            scope_type,scope_id,season_id,phase,dimension,payload,evidence_refs)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb)
                           ON CONFLICT (memory_item_id) DO NOTHING""",
                        (item_id, engine_id, snapshot_id, self._engine_competition(engine_id),
                         layer, body.get("scope_type"), body.get("scope_id"),
                         body.get("season_id") or body.get("to_season"), body.get("phase"),
                         body.get("dimension"), _json(body), _json(refs)),
                    )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return snapshot_id

    def _engine_competition(self, engine_id: str) -> str:
        with self.connection.cursor() as cur:
            cur.execute("SELECT competition_id FROM public.kte_engine_registry WHERE engine_id=%s", (engine_id,))
            row = cur.fetchone()
        if not row:
            raise ValueError("engine_not_registered")
        return row[0]

    def ranking_board(self, competition_id: str, ranking_period: str) -> list[dict[str, Any]]:
        with self.connection.cursor() as cur:
            cur.execute(
                """SELECT position,engine_id,display_name,composite_score,
                          ranking_status,score_breakdown,generated_at
                   FROM public.kte_engine_ranking_board
                   WHERE competition_id=%s AND ranking_period=%s
                   ORDER BY position ASC, engine_id ASC""",
                (competition_id, ranking_period),
            )
            names = [column[0] for column in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]

    def story_for_principal(
        self, principal_id: str, engine_id: str, *, limit: int = 100
    ) -> list[dict[str, Any]]:
        """Read history only after matching a verified session subject to an engine grant.

        The caller MUST derive principal_id from a server-verified Better Auth
        session/JWT. Never accept it from request JSON, query params or headers
        without verifying the signature and issuer first.
        """
        if not principal_id or not principal_id.strip() or not engine_id or not engine_id.strip():
            raise ValueError("verified_principal_and_engine_required")
        if limit < 1 or limit > 1000:
            raise ValueError("story_limit_out_of_range")
        with self.connection.cursor() as cur:
            cur.execute(
                """SELECT s.occurred_at,s.event_type,s.title,s.narrative,s.evidence_refs,s.metadata
                   FROM public.kte_engine_story_events AS s
                   JOIN public.kte_engine_viewer_access AS a
                     ON a.engine_id=s.engine_id
                   WHERE a.principal_id=%s AND a.engine_id=%s
                     AND s.engine_id=%s AND s.visibility='engine_viewers'
                   ORDER BY s.occurred_at ASC LIMIT %s""",
                (principal_id, engine_id, engine_id, limit),
            )
            names = [column[0] for column in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]

    def snapshots_for_principal(
        self, principal_id: str, engine_id: str, *, limit: int = 100
    ) -> list[dict[str, Any]]:
        """List immutable memory snapshots for the engine granted to this principal."""
        if not principal_id or not principal_id.strip() or not engine_id or not engine_id.strip():
            raise ValueError("verified_principal_and_engine_required")
        if limit < 1 or limit > 1000:
            raise ValueError("snapshot_limit_out_of_range")
        with self.connection.cursor() as cur:
            cur.execute(
                """SELECT s.snapshot_id,s.season_id,s.snapshot_kind,s.version_label,
                          s.decision_time,s.status,s.accepted_observations,
                          s.rejected_observations,s.evidence_fingerprint
                   FROM public.kte_engine_snapshots AS s
                   JOIN public.kte_engine_viewer_access AS a
                     ON a.engine_id=s.engine_id
                   WHERE a.principal_id=%s AND a.engine_id=%s
                     AND s.engine_id=%s
                   ORDER BY s.decision_time ASC LIMIT %s""",
                (principal_id, engine_id, engine_id, limit),
            )
            names = [column[0] for column in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]
