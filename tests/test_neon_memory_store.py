from __future__ import annotations

import pytest

from kenny.kte.neon_memory_store import NeonMemoryStore


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.rowcount = 1
        self.description = None
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        self.connection.calls.append((sql, params))
        if "SELECT competition_id" in sql:
            self.rows = [(self.connection.competition_id,)]
        elif "FROM public.kte_engine_ranking_board" in sql:
            self.description = [(name,) for name in (
                "position", "engine_id", "display_name", "composite_score",
                "ranking_status", "score_breakdown", "generated_at",
            )]
        elif "FROM public.kte_engine_story_events" in sql:
            self.description = [(name,) for name in (
                "occurred_at", "event_type", "title", "narrative",
                "evidence_refs", "metadata",
            )]
        elif "FROM public.kte_engine_snapshots AS s" in sql:
            self.description = [(name,) for name in (
                "snapshot_id", "season_id", "snapshot_kind", "version_label",
                "decision_time", "status", "accepted_observations",
                "rejected_observations", "evidence_fingerprint",
            )]

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self):
        self.calls = []
        self.commits = 0
        self.rollbacks = 0
        self.competition_id = "league-a"

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def test_register_engine_is_competition_scoped_and_commits():
    connection = FakeConnection()
    store = NeonMemoryStore(connection)

    store.register_engine(
        engine_id="kte-league-a",
        display_name="Kenny League A",
        competition_id="league-a",
        competition_name="League A",
    )

    sql, params = connection.calls[0]
    assert "UNIQUE" not in sql  # uniqueness is enforced by the database constraint
    assert "competition_id=EXCLUDED.competition_id" in sql
    assert params == (
        "kte-league-a", "Kenny League A", "league-a", "League A", "building"
    )
    assert connection.commits == 1


def test_adapter_cannot_mark_snapshot_as_validated_or_rejected():
    store = NeonMemoryStore(FakeConnection())

    with pytest.raises(ValueError, match="cannot_certify_snapshot"):
        store.save_snapshot(
            engine_id="kte-league-a",
            version_label="v1",
            snapshot=None,
            observations=(),
            status="validated",
        )


def test_ranking_and_story_readers_are_scoped_and_read_only():
    connection = FakeConnection()
    store = NeonMemoryStore(connection)

    assert store.ranking_board("league-a", "2026-27") == []
    assert store.story_for_principal("auth-subject-123", "kte-league-a") == []
    assert store.snapshots_for_principal("auth-subject-123", "kte-league-a") == []

    assert len(connection.calls) == 3
    assert "WHERE competition_id=%s AND ranking_period=%s" in connection.calls[0][0]
    assert "a.principal_id=%s AND a.engine_id=%s" in connection.calls[1][0]
    assert "s.engine_id=%s" in connection.calls[1][0]
    assert "a.principal_id=%s AND a.engine_id=%s" in connection.calls[2][0]
    assert connection.commits == 0


def test_history_reader_requires_principal_and_engine():
    store = NeonMemoryStore(FakeConnection())
    with pytest.raises(ValueError, match="verified_principal_and_engine_required"):
        store.story_for_principal("", "kte-league-a")
    with pytest.raises(ValueError, match="verified_principal_and_engine_required"):
        store.snapshots_for_principal("subject-1", "")
