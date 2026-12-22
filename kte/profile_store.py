"""In-memory append-only event ledger for exploratory KTE team profiles.

No database writes, model fitting, validation or certification are performed.
Corrections are surfaced for explicit revision; they are never overwritten.
"""
from __future__ import annotations

import hashlib
import json
from typing import Iterable

from .identity import KTEScope, IdentityError


class KTEProfileRevisionRequired(IdentityError):
    """An existing event differs from the submitted version."""


class KTEChronologyRebuildRequired(IdentityError):
    """A newly submitted event predates the latest stored event."""


class KTEInMemoryProfileStore:
    """Append-only event ledger, isolated by the full team profile key."""

    def __init__(self) -> None:
        self._events: dict[str, dict[str, dict]] = {}

    @staticmethod
    def _fingerprint(row: dict) -> str:
        payload = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def append(self, scope: KTEScope, rows: Iterable[dict]) -> dict:
        key = scope.team_profile_key
        submitted = list(rows)
        if not submitted:
            raise IdentityError("empty_profile_batch")

        # Validate the whole batch before mutating the ledger.
        incoming: dict[str, dict] = {}
        for row in submitted:
            event_id = str(row.get("event_id", "")).strip()
            kickoff = str(row.get("kickoff_utc", "")).strip()
            if not event_id or not kickoff:
                raise IdentityError("profile_event_requires_id_and_kickoff")
            if row.get("kte_team_profile_key") != key:
                raise IdentityError("profile_row_scope_mismatch")
            if event_id in incoming and self._fingerprint(incoming[event_id]) != self._fingerprint(row):
                raise KTEProfileRevisionRequired(f"conflicting_event_inside_batch:{event_id}")
            incoming[event_id] = dict(row)

        current = self._events.setdefault(key, {})
        new_rows = []
        duplicates = 0
        for event_id, row in incoming.items():
            existing = current.get(event_id)
            if existing is not None:
                if self._fingerprint(existing) != self._fingerprint(row):
                    raise KTEProfileRevisionRequired(f"event_revision_required:{event_id}")
                duplicates += 1
            else:
                new_rows.append(row)

        latest_kickoff = max((str(row["kickoff_utc"]) for row in current.values()), default=None)
        if latest_kickoff is not None:
            late = [str(row["event_id"]) for row in new_rows
                    if str(row["kickoff_utc"]) < latest_kickoff]
            if late:
                raise KTEChronologyRebuildRequired(
                    f"late_events_require_rebuild:{','.join(sorted(late))}"
                )

        for row in new_rows:
            current[str(row["event_id"])] = row

        ordered = sorted(current.values(), key=lambda item: (str(item["kickoff_utc"]), str(item["event_id"])))
        return {
            "status": "APPENDED" if new_rows else "UNCHANGED_DUPLICATE_BATCH",
            "events_added": len(new_rows),
            "identical_duplicates_ignored": duplicates,
            "profile_event_count": len(ordered),
            "latest_kickoff_utc": ordered[-1]["kickoff_utc"] if ordered else None,
            "chronology_rebuild_required": False,
            "revision_required": False,
        }

    def summary(self, scope: KTEScope) -> dict:
        rows = sorted(self._events.get(scope.team_profile_key, {}).values(),
                      key=lambda item: (str(item["kickoff_utc"]), str(item["event_id"])))
        known = [row for row in rows if row.get("kte_points") is not None]
        return {
            "team_profile_key": scope.team_profile_key,
            "matches_recorded": len(rows),
            "matches_with_known_scores": len(known),
            "matches_with_unknown_scores": len(rows) - len(known),
            "wins": sum(row["kte_result"] == "W" for row in known),
            "draws": sum(row["kte_result"] == "D" for row in known),
            "losses": sum(row["kte_result"] == "L" for row in known),
            "points": sum(row["kte_points"] for row in known),
            "goals_for": sum(row["kte_goals_for"] for row in known),
            "goals_against": sum(row["kte_goals_against"] for row in known),
            "first_kickoff_utc": rows[0]["kickoff_utc"] if rows else None,
            "last_kickoff_utc": rows[-1]["kickoff_utc"] if rows else None,
            "training_started": False,
            "validation_or_certification_performed": False,
            "persistent_storage": False,
        }
