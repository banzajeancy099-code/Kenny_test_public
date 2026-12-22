"""Versioned JSON export/restore for exploratory KTE team profiles.

This module serializes data only. It performs no filesystem, database or network
writes, and does not validate/certify datasets or train models.
"""
from __future__ import annotations

import hashlib
import json

from .identity import KTEScope, IdentityError
from .profile_store import KTEInMemoryProfileStore

ARCHIVE_FORMAT = "kte-team-profile"
ARCHIVE_VERSION = 1


class KTEProfileArchiveError(IdentityError):
    """Raised when an archive is malformed, incompatible or has a bad digest."""


def _canonical_json(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def export_profile(store: KTEInMemoryProfileStore, scope: KTEScope) -> str:
    payload = {
        "format": ARCHIVE_FORMAT,
        "format_version": ARCHIVE_VERSION,
        "scope": scope.as_record(),
        "events": store.rows(scope),
    }
    envelope = dict(payload)
    envelope["sha256"] = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()
    return json.dumps(envelope, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def restore_profile(store: KTEInMemoryProfileStore, scope: KTEScope, archive_text: str) -> dict:
    """Restore only into a compatible store; append() enforces chronology and revisions."""
    try:
        envelope = json.loads(archive_text)
    except (TypeError, json.JSONDecodeError) as exc:
        raise KTEProfileArchiveError("archive_is_not_valid_json") from exc
    if not isinstance(envelope, dict):
        raise KTEProfileArchiveError("archive_root_must_be_object")
    if envelope.get("format") != ARCHIVE_FORMAT:
        raise KTEProfileArchiveError("unsupported_archive_format")
    if envelope.get("format_version") != ARCHIVE_VERSION:
        raise KTEProfileArchiveError("unsupported_archive_version")
    if envelope.get("scope") != scope.as_record():
        raise KTEProfileArchiveError("archive_scope_mismatch")
    events = envelope.get("events")
    if not isinstance(events, list):
        raise KTEProfileArchiveError("archive_events_must_be_list")
    digest = envelope.get("sha256")
    payload = {key: envelope[key] for key in ("format", "format_version", "scope", "events")}
    expected = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()
    if not isinstance(digest, str) or digest != expected:
        raise KTEProfileArchiveError("archive_digest_mismatch")
    if not events:
        return {"status": "EMPTY_ARCHIVE", "events_restored": 0,
                "training_started": False, "persistent_storage": False}
    update = store.append(scope, events)
    return {"status": "RESTORED_IN_MEMORY", "events_restored": update["events_added"],
            "identical_duplicates_ignored": update["identical_duplicates_ignored"],
            "profile_event_count": update["profile_event_count"],
            "training_started": False, "validation_or_certification_performed": False,
            "persistent_storage": False}
