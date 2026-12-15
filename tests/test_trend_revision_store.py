from datetime import datetime, timezone

import pytest

from kenny.kte.knowledge_engine import KnowledgeObservation, build_five_memory_snapshot
from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.memory_store import FiveMemoryStore
from kenny.kte.trend_detection import LongitudinalPattern
from kenny.kte.trend_revision_store import TrendRevisionStore

NOW = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)


def parent(tmp_path):
    provenance = Provenance("audited", datetime(2026, 12, 1, tzinfo=timezone.utc),
                            datetime(2026, 12, 2, tzinfo=timezone.utc), True, "v1")
    rows = [
        KnowledgeObservation(f"e{i}", "league-A", "championship", "league-A",
                             "goals_per_match", "2025/26", 2, float(i), provenance, 1)
        for i in (1, 2)
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "memory")
    store.save(snapshot, rows)
    return store, snapshot


def pattern(ids=("e1", "e2")):
    return LongitudinalPattern(
        "league-A", "championship", "league-A", "goals_per_match",
        "gradual_championship_change", ("w1", "w2"),
        (("w1", 1.0, None, 1), ("w2", 2.0, None, 1)),
        ids, (), "descriptive_observation_not_causal",
    )


def test_trend_revision_is_append_only_and_loadable(tmp_path):
    store, snapshot = parent(tmp_path)
    revisions = TrendRevisionStore(store)
    first = revisions.save(snapshot.knowledge_snapshot.snapshot_id, [pattern()], NOW)
    second = revisions.save(snapshot.knowledge_snapshot.snapshot_id, [pattern()], NOW.replace(day=16))
    assert first.revision_id != second.revision_id
    assert len(revisions.load(snapshot.knowledge_snapshot.snapshot_id)) == 2
    assert store.load(snapshot.knowledge_snapshot.snapshot_id).snapshot == snapshot


def test_trend_revision_cannot_promote_unknown_evidence(tmp_path):
    store, snapshot = parent(tmp_path)
    with pytest.raises(ValueError, match="unknown_or_uncertified"):
        TrendRevisionStore(store).save(
            snapshot.knowledge_snapshot.snapshot_id, [pattern(("forged",))], NOW
        )


def test_trend_revision_rejects_causal_label(tmp_path):
    store, snapshot = parent(tmp_path)
    causal = LongitudinalPattern(
        "league-A", "championship", "league-A", "x", "x", ("w",),
        (("w", 1.0, None, 2),), ("e1", "e2"), (), "caused_by_coach",
    )
    with pytest.raises(ValueError, match="causal_trend_interpretation"):
        TrendRevisionStore(store).save(snapshot.knowledge_snapshot.snapshot_id, [causal], NOW)


def test_tampered_trend_revision_is_detected(tmp_path):
    store, snapshot = parent(tmp_path)
    revisions = TrendRevisionStore(store)
    saved = revisions.save(snapshot.knowledge_snapshot.snapshot_id, [pattern()], NOW)
    path = store.root / "trend_revisions" / saved.parent_snapshot_id / f"{saved.revision_id}.json"
    path.write_text(path.read_text().replace("gradual_championship_change", "fake"), encoding="utf-8")
    with pytest.raises(ValueError, match="integrity_failure"):
        revisions.load(saved.parent_snapshot_id)
