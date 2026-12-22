"""In-memory append-only event ledger for exploratory KTE team profiles.

No database writes, model fitting, validation or certification are performed.
Corrections are surfaced for explicit revision; they are never overwritten.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Iterable

from .identity import KTEScope, IdentityError


class KTEProfileRevisionRequired(IdentityError):
    """An existing event differs from the submitted version."""


class KTEChronologyRebuildRequired(IdentityError):
    """A newly submitted event predates the latest stored event."""


def _parse_kickoff(value: object) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise IdentityError("profile_event_requires_id_and_kickoff")
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise IdentityError(f"invalid_kickoff_utc:{value}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise IdentityError("kickoff_must_include_timezone")
    return parsed.astimezone(timezone.utc)


def _canonical_kickoff(value: object) -> str:
    return _parse_kickoff(value).isoformat(timespec="seconds").replace("+00:00", "Z")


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

        incoming: dict[str, dict] = {}
        for source_row in submitted:
            if not isinstance(source_row, dict):
                raise IdentityError("profile_event_must_be_object")
            row = dict(source_row)
            event_id = str(row.get("event_id", "")).strip()
            if not event_id:
                raise IdentityError("profile_event_requires_id_and_kickoff")
            row["kickoff_utc"] = _canonical_kickoff(row.get("kickoff_utc"))
            if row.get("kte_team_profile_key") != key:
                raise IdentityError("profile_row_scope_mismatch")
            if event_id in incoming and self._fingerprint(incoming[event_id]) != self._fingerprint(row):
                raise KTEProfileRevisionRequired(f"conflicting_event_inside_batch:{event_id}")
            incoming[event_id] = row

        current = self._events.get(key, {})
        new_rows: list[dict] = []
        duplicates = 0
        for event_id, row in incoming.items():
            existing = current.get(event_id)
            if existing is not None:
                if self._fingerprint(existing) != self._fingerprint(row):
                    raise KTEProfileRevisionRequired(f"event_revision_required:{event_id}")
                duplicates += 1
            else:
                new_rows.append(row)

        latest = max((_parse_kickoff(row["kickoff_utc"]) for row in current.values()), default=None)
        if latest is not None:
            late = [str(row["event_id"]) for row in new_rows
                    if _parse_kickoff(row["kickoff_utc"]) < latest]
            if late:
                raise KTEChronologyRebuildRequired(
                    f"late_events_require_rebuild:{','.join(sorted(late))}"
                )

        # Mutate only after every row, revision and chronology check has passed.
        if new_rows:
            ledger = self._events.setdefault(key, {})
            for row in new_rows:
                ledger[str(row["event_id"])] = row

        ordered = self.rows(scope)
        return {
            "status": "APPENDED" if new_rows else "UNCHANGED_DUPLICATE_BATCH",
            "events_added": len(new_rows),
            "identical_duplicates_ignored": duplicates,
            "profile_event_count": len(ordered),
            "latest_kickoff_utc": ordered[-1]["kickoff_utc"] if ordered else None,
            "chronology_rebuild_required": False,
            "revision_required": False,
        }

    def rows(self, scope: KTEScope) -> list[dict]:
        values = self._events.get(scope.team_profile_key, {}).values()
        return sorted((dict(row) for row in values),
                      key=lambda row: (_parse_kickoff(row["kickoff_utc"]), str(row["event_id"])))

    def summary(self, scope: KTEScope) -> dict:
        rows = self.rows(scope)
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
