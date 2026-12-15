from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.knowledge_engine import (
    KnowledgeObservation, build_five_memory_snapshot, build_knowledge_snapshot,
)
from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.memory_store import FiveMemoryStore


NOW = datetime(2026, 12, 14, tzinfo=UTC)


def provenance(*, certified=True, available_at=None):
    available = available_at or NOW - timedelta(days=1)
    return Provenance("audited-source", available, available, certified, "v1")


def observation(oid, value, *, season="2023/24", order=0, scope="league-A",
                scope_type="championship", scope_id=None, dimension="goals_per_match",
                phase=None, p=None):
    return KnowledgeObservation(
        oid, scope, scope_type, scope_id or (scope if scope_type == "championship" else "club-1"),
        dimension, season, order, value, p or provenance(), phase,
    )


def test_learns_numeric_knowledge_and_compares_seasons():
    rows = [
        observation("a", 2.0, season="2023/24", order=0),
        observation("b", 4.0, season="2023/24", order=0),
        observation("c", 3.0, season="2024/25", order=1),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert result.accepted_observations == 3
    assert result.rejected_observations == 0
    first, second = result.knowledge
    assert first.numeric_mean == 3.0
    assert first.numeric_min == 2.0 and first.numeric_max == 4.0
    assert second.numeric_mean == 3.0
    assert result.changes[0].numeric_mean_delta == 0.0
    assert result.changes[0].status == "observed_change_not_causal"


def test_learns_categorical_counts_without_fabricating_numeric_mean():
    rows = [
        observation("a", "low_block"),
        observation("b", "low_block"),
        observation("c", "high_press"),
    ]
    item, = build_knowledge_snapshot(rows, NOW).knowledge
    assert item.category_counts == {"high_press": 1, "low_block": 2}
    assert item.numeric_mean is None


def test_competitions_and_scope_types_never_mix():
    rows = [
        observation("a", 1.0, scope="league-A"),
        observation("b", 9.0, scope="league-B"),
        observation("c", 5.0, scope="league-A", scope_type="club", scope_id="club-1"),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert len(result.knowledge) == 3
    assert {x.competition_id for x in result.knowledge} == {"league-A", "league-B"}


def test_uncertified_and_late_observations_are_rejected():
    rows = [
        observation("good", 1.0),
        observation("uncertified", 2.0, p=provenance(certified=False)),
        observation("late", 3.0, p=provenance(available_at=NOW)),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert result.accepted_observations == 1
    assert result.rejected_observations == 2
    assert result.knowledge[0].numeric_mean == 1.0


def test_duplicate_observation_ids_are_rejected_even_if_one_is_untrusted():
    rows = [
        observation("same", 1.0),
        observation("same", 2.0, p=provenance(certified=False)),
    ]
    with pytest.raises(ValueError, match="duplicate_observation_id"):
        build_knowledge_snapshot(rows, NOW)


def test_phase_is_part_of_knowledge_identity():
    rows = [
        observation("p1", 1.0, phase=1),
        observation("p2", 3.0, phase=2),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert len(result.knowledge) == 2
    assert {x.phase for x in result.knowledge} == {1, 2}


def test_invalid_phase_and_scope_are_rejected():
    with pytest.raises(ValueError, match="phase_must_be_between_1_and_6"):
        observation("bad-phase", 1.0, phase=7)
    with pytest.raises(ValueError, match="invalid_scope_type"):
        observation("bad-scope", 1.0, scope_type="team")


def test_championship_scope_must_match_competition():
    with pytest.raises(ValueError, match="championship_scope_must_match_competition"):
        KnowledgeObservation(
            "x", "league-A", "championship", "league-B", "goals",
            "2023/24", 0, 1.0, provenance(),
        )


def test_same_dimension_phase_comparison_does_not_cross_other_phases():
    rows = [
        observation("a1", 1.0, season="2023/24", order=0, phase=1),
        observation("a2", 2.0, season="2024/25", order=1, phase=1),
        observation("b1", 8.0, season="2023/24", order=0, phase=2),
        observation("b2", 9.0, season="2024/25", order=1, phase=2),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert len(result.changes) == 2
    assert {x.phase for x in result.changes} == {1, 2}
    assert {x.numeric_mean_delta for x in result.changes} == {1.0}


def test_naive_decision_time_is_rejected():
    with pytest.raises(ValueError, match="decision_time_must_be_timezone_aware"):
        build_knowledge_snapshot([], datetime(2026, 12, 14))


def test_snapshot_id_is_deterministic_and_changes_with_evidence():
    one = observation("a", 1.0)
    first = build_knowledge_snapshot([one], NOW)
    repeated = build_knowledge_snapshot([one], NOW)
    changed = build_knowledge_snapshot([observation("a", 2.0)], NOW)
    assert first.snapshot_id == repeated.snapshot_id
    assert first.snapshot_id != changed.snapshot_id
    assert len(first.snapshot_id) == 64


def test_snapshot_fingerprint_includes_decision_time():
    row = observation("same-evidence", 2.0)
    later = NOW + timedelta(hours=1)
    assert build_knowledge_snapshot([row], NOW).snapshot_id != build_knowledge_snapshot([row], later).snapshot_id


from kenny.kte.knowledge_engine import build_five_memory_snapshot


def test_five_memory_snapshot_separates_all_four_domains_and_longitudinal_view():
    rows = [
        observation("champ", 2.4, scope_type="championship", scope_id="league-A",
                    scope="league-A", dimension="championship.goals_per_match"),
        observation("club", 1.8, scope_type="club", scope_id="club-1",
                    dimension="club.points_per_match"),
        observation("transfer", 0.5, scope_type="club", scope_id="club-1",
                    dimension="mercato.transfer_impact.club.points_per_match.delta"),
        observation("player", 900, scope_type="player", scope_id="player-1",
                    dimension="player.contribution.minutes"),
    ]
    result = build_five_memory_snapshot(rows, NOW)
    assert len(result.championship) == 1
    assert len(result.clubs) == 1
    assert len(result.mercato) == 1
    assert len(result.players) == 1
    assert result.longitudinal_changes == result.knowledge_snapshot.changes
    assert result.revision.status == "initial_snapshot"
    assert set(dict(result.evidence_fingerprints)) == {"champ", "club", "transfer", "player"}


def test_five_memory_snapshot_marks_added_and_corrected_evidence():
    first = build_five_memory_snapshot([observation("stable", 1.0)], NOW)
    revised = build_five_memory_snapshot(
        [observation("stable", 2.0), observation("new-proof", 3.0)],
        NOW, previous_snapshot=first,
    )
    assert revised.revision.added_evidence_ids == ("new-proof",)
    assert revised.revision.changed_evidence_ids == ("stable",)
    assert revised.revision.removed_evidence_ids == ()
    assert revised.revision.status == "revised_with_new_or_corrected_evidence"


def test_five_memory_snapshot_marks_removed_evidence_without_mutating_previous():
    first = build_five_memory_snapshot(
        [observation("keep", 1.0), observation("remove", 2.0)], NOW
    )
    revised = build_five_memory_snapshot(
        [observation("keep", 1.0)], NOW, previous_snapshot=first
    )
    assert revised.revision.removed_evidence_ids == ("remove",)
    assert first.revision.status == "initial_snapshot"
    assert len(first.knowledge_snapshot.knowledge[0].evidence_ids) == 2


def test_longitudinal_engine_does_not_compare_across_missing_season():
    rows = [
        observation("s1", 1.0, season="2023/24", order=0),
        observation("s3", 4.0, season="2025/26", order=2),
    ]
    result = build_knowledge_snapshot(rows, NOW)
    assert result.knowledge
    assert result.changes == ()


from pathlib import Path
import json

from kenny.kte.memory_store import FiveMemoryStore


def test_five_memory_store_round_trips_snapshot_and_all_evidence(tmp_path):
    rows = [
        observation("accepted", 2.5),
        observation("rejected-late", 9.0, p=provenance(available_at=NOW)),
        observation("rejected-uncertified", 8.0, p=provenance(certified=False)),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "kte-memory")
    saved = store.save(snapshot, rows)
    loaded = store.load()
    assert loaded.snapshot.knowledge_snapshot.snapshot_id == snapshot.knowledge_snapshot.snapshot_id
    assert loaded.snapshot.revision == snapshot.revision
    assert loaded.snapshot.championship == snapshot.championship
    assert loaded.observations == tuple(rows)
    assert loaded.snapshot.knowledge_snapshot.accepted_observations == 1
    assert loaded.snapshot.knowledge_snapshot.rejected_observations == 2
    assert saved.checksum == loaded.checksum
    assert store.load(snapshot.knowledge_snapshot.snapshot_id).checksum == saved.checksum


def test_five_memory_store_rejects_snapshot_paired_with_wrong_evidence(tmp_path):
    snapshot = build_five_memory_snapshot([observation("one", 1.0)], NOW)
    store = FiveMemoryStore(tmp_path / "kte-memory")
    with pytest.raises(ValueError, match="evidence_manifest_does_not_match_snapshot"):
        store.save(snapshot, [observation("other", 1.0)])


def test_five_memory_store_detects_payload_tampering(tmp_path):
    rows = [observation("safe", 1.0)]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "kte-memory")
    store.save(snapshot, rows)
    path = tmp_path / "kte-memory" / "snapshots" / f"{snapshot.knowledge_snapshot.snapshot_id}.json"
    envelope = json.loads(path.read_text())
    envelope["payload"]["observations"][0]["value"] = 777
    path.write_text(json.dumps(envelope))
    with pytest.raises(ValueError, match="snapshot_checksum_mismatch"):
        store.load()


def test_five_memory_store_keeps_previous_versions_immutable(tmp_path):
    store = FiveMemoryStore(tmp_path / "kte-memory")
    first_rows = [observation("v1", 1.0)]
    first = build_five_memory_snapshot(first_rows, NOW)
    store.save(first, first_rows)
    second_rows = [observation("v1", 1.0), observation("v2", 2.0)]
    second = build_five_memory_snapshot(second_rows, NOW, previous_snapshot=first)
    store.save(second, second_rows)
    assert store.load(first.knowledge_snapshot.snapshot_id if hasattr(first, "knowledge_snapshot") else first.knowledge_snapshot.snapshot_id)
    assert store.load().snapshot.knowledge_snapshot.snapshot_id == second.knowledge_snapshot.snapshot_id
    assert len(list((tmp_path / "kte-memory" / "snapshots").glob("*.json"))) == 2


def test_five_memory_store_requires_explicit_snapshot_directory(tmp_path):
    store = FiveMemoryStore(tmp_path / "missing")
    with pytest.raises(FileNotFoundError, match="latest_snapshot_not_found"):
        store.load()


def test_select_retrieves_only_requested_domain_and_its_evidence(tmp_path):
    rows = [
        observation("champ-A", 2.4, scope_type="championship", scope_id="league-A",
                    scope="league-A", dimension="championship.goals", phase=1),
        observation("club-A", 1.8, scope_type="club", scope_id="club-A",
                    dimension="club.points", phase=1),
        observation("mercato-A", 0.5, scope_type="club", scope_id="club-A",
                    dimension="mercato.transfer_impact.delta", phase=1),
        observation("player-A", 900, scope_type="player", scope_id="player-A",
                    dimension="player.minutes", phase=1),
        observation("club-B", 2.2, scope_type="club", scope_id="club-B",
                    dimension="club.points", phase=2),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "kte-memory")
    store.save(snapshot, rows)

    club = store.select("clubs", competition_id="league-A", scope_id="club-A",
                        season_id="2023/24", phase=1)
    assert {x.dimension for x in club.knowledge} == {"club.points"}
    assert {x.observation_id for x in club.observations} == {"club-A"}

    mercato = store.select("mercato", scope_id="club-A")
    assert {x.dimension for x in mercato.knowledge} == {"mercato.transfer_impact.delta"}
    assert {x.observation_id for x in mercato.observations} == {"mercato-A"}

    players = store.select("players", scope_id="player-A")
    assert {x.observation_id for x in players.observations} == {"player-A"}
    championship = store.select("championship", competition_id="league-A", phase=1)
    assert {x.observation_id for x in championship.observations} == {"champ-A"}


def test_select_longitudinal_view_does_not_cross_clubs_or_seasons(tmp_path):
    rows = [
        observation("club-a-s1", 1.0, scope_type="club", scope_id="club-A",
                    season="2023/24", order=0, dimension="club.points"),
        observation("club-a-s2", 2.0, scope_type="club", scope_id="club-A",
                    season="2024/25", order=1, dimension="club.points"),
        observation("club-b-s1", 8.0, scope_type="club", scope_id="club-B",
                    season="2023/24", order=0, dimension="club.points"),
        observation("club-b-s2", 9.0, scope_type="club", scope_id="club-B",
                    season="2024/25", order=1, dimension="club.points"),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "kte-memory")
    store.save(snapshot, rows)
    selected = store.select("longitudinal", scope_id="club-A", season_id="2024/25")
    assert len(selected.changes) == 1
    assert selected.changes[0].scope_id == "club-A"
    assert selected.changes[0].to_season == "2024/25"
    assert {x.observation_id for x in selected.observations} == {"club-a-s2"}


def test_select_rejects_invalid_domain_and_cross_namespace_mercato_prefix(tmp_path):
    store = FiveMemoryStore(tmp_path / "kte-memory")
    with pytest.raises(ValueError, match="invalid_memory_domain"):
        store.select("everything")
    with pytest.raises(ValueError, match="mercato_dimension_must_use_mercato_prefix"):
        store.select("mercato", dimension_prefix="club.")


def test_sharded_store_reads_only_requested_scope_and_domain(tmp_path):
    rows = [
        observation("champ-proof", 2.1, scope_type="championship", scope="league-A",
                    scope_id="league-A", dimension="championship.goals", phase=1),
        observation("club-proof", 1.4, scope_type="club", scope="league-A",
                    scope_id="club-A", dimension="club.points", phase=1),
        observation("mercato-proof", 0.8, scope_type="club", scope="league-A",
                    scope_id="club-A", dimension="mercato.transfer_delta", phase=1),
        observation("player-proof", 700, scope_type="player", scope="league-A",
                    scope_id="player-A", dimension="player.minutes", phase=1),
        observation("other-club-proof", 9.0, scope_type="club", scope="league-A",
                    scope_id="club-B", dimension="club.points", phase=2),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "sharded")
    store.save_sharded(snapshot, rows)

    club = store.select_sharded("clubs", competition_id="league-A", scope_id="club-A")
    assert {x.dimension for x in club.knowledge} == {"club.points"}
    assert {x.observation_id for x in club.observations} == {"club-proof"}

    mercato = store.select_sharded("mercato", scope_id="club-A")
    assert {x.dimension for x in mercato.knowledge} == {"mercato.transfer_delta"}
    assert {x.observation_id for x in mercato.observations} == {"mercato-proof"}

    player = store.select_sharded("players", scope_id="player-A")
    assert {x.observation_id for x in player.observations} == {"player-proof"}
    championship = store.select_sharded("championship", competition_id="league-A")
    assert {x.observation_id for x in championship.observations} == {"champ-proof"}


def test_sharded_longitudinal_retrieval_keeps_club_and_season_scope(tmp_path):
    rows = [
        observation("a-1", 1.0, season="2023/24", order=0, scope_type="club",
                    scope="league-A", scope_id="club-A", dimension="club.points"),
        observation("a-2", 2.0, season="2024/25", order=1, scope_type="club",
                    scope="league-A", scope_id="club-A", dimension="club.points"),
        observation("b-1", 8.0, season="2023/24", order=0, scope_type="club",
                    scope="league-A", scope_id="club-B", dimension="club.points"),
        observation("b-2", 9.0, season="2024/25", order=1, scope_type="club",
                    scope="league-A", scope_id="club-B", dimension="club.points"),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "sharded")
    store.save_sharded(snapshot, rows)
    result = store.select_sharded("longitudinal", scope_id="club-A", season_id="2024/25")
    assert len(result.changes) == 1
    assert result.changes[0].scope_id == "club-A"
    assert {x.observation_id for x in result.observations} == {"a-1", "a-2"}


def test_sharded_retrieval_detects_tampered_selected_fragment(tmp_path):
    rows = [observation("proof", 1.0)]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "sharded")
    store.save_sharded(snapshot, rows)
    result = store.select_sharded("championship")
    assert len(result.knowledge) == 1
    manifest = __import__("json").loads(
        (tmp_path / "sharded" / "shards" / snapshot.knowledge_snapshot.snapshot_id
         / "manifest.json").read_text()
    )
    shard = tmp_path / "sharded" / manifest["entries"][0]["path"]
    shard.write_text(shard.read_text().replace('"value":1.0', '"value":99.0'))
    with pytest.raises(ValueError, match="memory_shard_integrity_failure"):
        store.select_sharded("championship")


def test_revision_adds_new_evidence_and_keeps_old_snapshot_readable(tmp_path):
    store = FiveMemoryStore(tmp_path / "revision-store")
    first_rows = [observation("club-a", 1.0, scope_type="club", scope_id="club-A",
                              scope="league-A", dimension="club.points")]
    first = build_five_memory_snapshot(first_rows, NOW)
    store.save_sharded(first, first_rows)

    result = store.revise([
        observation("club-a-new", 2.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points")
    ], NOW)
    assert result.changed is True
    assert result.added_evidence_ids == ("club-a-new",)
    assert result.corrected_evidence_ids == ()
    assert store.load(first.knowledge_snapshot.snapshot_id).snapshot == first
    assert store.load().snapshot.knowledge_snapshot.snapshot_id == result.artifact.snapshot.knowledge_snapshot.snapshot_id
    assert result.revision_path is not None
    assert (tmp_path / "revision-store" / result.revision_path).is_file()


def test_revision_correction_preserves_previous_evidence_version_and_audit(tmp_path):
    store = FiveMemoryStore(tmp_path / "revision-store")
    original = observation("correct-me", 1.0, scope_type="club", scope_id="club-A",
                           scope="league-A", dimension="club.points")
    first = build_five_memory_snapshot([original], NOW)
    store.save_sharded(first, [original])

    corrected = observation("correct-me", 3.0, scope_type="club", scope_id="club-A",
                             scope="league-A", dimension="club.points")
    result = store.revise([corrected], NOW)
    assert result.corrected_evidence_ids == ("correct-me",)
    assert result.artifact.observations == (corrected,)
    assert store.load(first.knowledge_snapshot.snapshot_id).observations == (original,)
    audit = json.loads((tmp_path / "revision-store" / result.revision_path).read_text())
    assert audit["corrected_evidence"][0]["observation_id"] == "correct-me"
    assert audit["corrected_evidence"][0]["previous_fingerprint"] != audit["corrected_evidence"][0]["current_fingerprint"]


def test_revision_requires_explicit_retraction_and_records_it(tmp_path):
    store = FiveMemoryStore(tmp_path / "revision-store")
    rows = [
        observation("keep", 1.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points"),
        observation("retract", 2.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points"),
    ]
    first = build_five_memory_snapshot(rows, NOW)
    store.save_sharded(first, rows)
    result = store.revise([], NOW, retracted_observation_ids=["retract"])
    assert result.retracted_evidence_ids == ("retract",)
    assert {x.observation_id for x in result.artifact.observations} == {"keep"}
    audit = json.loads((tmp_path / "revision-store" / result.revision_path).read_text())
    assert audit["retracted_evidence"][0]["observation_id"] == "retract"
    assert store.load(first.knowledge_snapshot.snapshot_id).observations == tuple(rows)


def test_revision_noop_does_not_create_new_snapshot(tmp_path):
    store = FiveMemoryStore(tmp_path / "revision-store")
    row = observation("stable", 1.0)
    first = build_five_memory_snapshot([row], NOW)
    store.save_sharded(first, [row])
    result = store.revise([row], NOW)
    assert result.changed is False
    assert result.revision_path is None
    assert store.load().snapshot.knowledge_snapshot.snapshot_id == first.knowledge_snapshot.snapshot_id
    assert len(list((tmp_path / "revision-store" / "snapshots").glob("*.json"))) == 1


def test_revision_rejects_unknown_retraction_and_stale_base(tmp_path):
    store = FiveMemoryStore(tmp_path / "revision-store")
    row = observation("stable", 1.0)
    first = build_five_memory_snapshot([row], NOW)
    store.save_sharded(first, [row])
    with pytest.raises(ValueError, match="retraction_target_not_found"):
        store.revise([], NOW, retracted_observation_ids=["missing"])
    later = observation("next", 2.0)
    store.revise([later], NOW)
    with pytest.raises(ValueError, match="revision_base_is_not_latest"):
        store.revise([], NOW, previous_snapshot_id=first.knowledge_snapshot.snapshot_id)


def test_incremental_revision_reuses_unaffected_shard_and_only_rebuilds_touched_series(tmp_path, monkeypatch):
    store = FiveMemoryStore(tmp_path / "incremental")
    rows = [
        observation("a1", 1.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points"),
        observation("b1", 8.0, scope_type="club", scope_id="club-B",
                    scope="league-A", dimension="club.points"),
        observation("p1", 90, scope_type="player", scope_id="player-A",
                    scope="league-A", dimension="player.minutes"),
    ]
    first = build_five_memory_snapshot(rows, NOW)
    store.save_sharded(first, rows)
    old_manifest = json.loads((tmp_path / "incremental" / "shards" /
                               first.knowledge_snapshot.snapshot_id / "manifest.json").read_text())
    old_b = next(x for x in old_manifest["entries"] if x["scope_id"] == "club-B")
    old_b_path = tmp_path / "incremental" / old_b["path"]
    old_bytes = old_b_path.read_bytes()

    import kenny.kte.memory_store as module
    original = module.revise_five_memory_snapshot_incremental
    seen = []
    def spy(previous, all_rows, decision_time, affected_series):
        seen.extend(sorted(affected_series))
        return original(previous, all_rows, decision_time, affected_series)
    monkeypatch.setattr(module, "revise_five_memory_snapshot_incremental", spy)
    def forbid_full_rebuild(*args, **kwargs):
        raise AssertionError("incremental_revision_must_not_run_full_snapshot_builder")
    monkeypatch.setattr(module, "build_five_memory_snapshot", forbid_full_rebuild)
    result = store.revise([
        observation("a2", 2.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points")
    ], NOW)
    assert result.changed
    assert seen == [("league-A", "club", "club-A", "club.points", None)]
    new_manifest = json.loads((tmp_path / "incremental" / "shards" /
                               result.artifact.snapshot.knowledge_snapshot.snapshot_id / "manifest.json").read_text())
    reused = next(x for x in new_manifest["entries"] if x["scope_id"] == "club-B")
    assert reused["origin_snapshot_id"] == first.knowledge_snapshot.snapshot_id
    assert reused["path"] == old_b["path"]
    assert old_b_path.read_bytes() == old_bytes
    assert {x.observation_id for x in store.select_sharded("clubs", scope_id="club-B").observations} == {"b1"}
    assert store.select_sharded("clubs", scope_id="club-A").knowledge[0].observations == 2


def test_incremental_result_equals_full_rebuild_for_affected_longitudinal_series(tmp_path):
    store = FiveMemoryStore(tmp_path / "incremental-equality")
    rows = [
        observation("a1", 1.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points"),
        observation("a2", 2.0, scope_type="club", scope_id="club-A",
                    scope="league-A", season="2024/25", order=1, dimension="club.points"),
        observation("b1", 8.0, scope_type="club", scope_id="club-B",
                    scope="league-A", dimension="club.points"),
    ]
    first = build_five_memory_snapshot(rows, NOW)
    store.save_sharded(first, rows)
    result = store.revise([
        observation("a3", 4.0, scope_type="club", scope_id="club-A",
                    scope="league-A", season="2024/25", order=1, dimension="club.points")
    ], NOW)
    full = build_five_memory_snapshot(result.artifact.observations, NOW,
                                      previous_snapshot=first)
    assert result.artifact.snapshot == full


def test_reused_shard_keeps_original_origin_after_multiple_revisions(tmp_path):
    store = FiveMemoryStore(tmp_path / "multi-revision")
    rows = [
        observation("club-a-1", 1.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points"),
        observation("club-b-1", 8.0, scope_type="club", scope_id="club-B",
                    scope="league-A", dimension="club.points"),
    ]
    first = build_five_memory_snapshot(rows, NOW)
    store.save_sharded(first, rows)
    second = store.revise([
        observation("club-a-2", 2.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points")
    ], NOW)
    third = store.revise([
        observation("club-a-3", 3.0, scope_type="club", scope_id="club-A",
                    scope="league-A", dimension="club.points")
    ], NOW)
    manifest = json.loads((tmp_path / "multi-revision" / "shards" /
                           third.artifact.snapshot.knowledge_snapshot.snapshot_id / "manifest.json").read_text())
    reused = next(x for x in manifest["entries"] if x["scope_id"] == "club-B")
    assert reused["origin_snapshot_id"] == first.knowledge_snapshot.snapshot_id
    assert store.select_sharded("clubs", scope_id="club-B").observations[0].observation_id == "club-b-1"
    assert store.load(first.knowledge_snapshot.snapshot_id).snapshot == first
    assert second.changed and third.changed


from kenny.kte.knowledge_engine import build_consolidated_knowledge


def test_consolidation_recognizes_recurring_category_only_across_consecutive_seasons():
    rows = [
        observation("s1-a", "low_block", season="2023/24", order=0),
        observation("s1-b", "low_block", season="2023/24", order=0),
        observation("s2-a", "low_block", season="2024/25", order=1),
        observation("s2-b", "low_block", season="2024/25", order=1),
        observation("s3-a", "open_game", season="2025/26", order=2),
        observation("s3-b", "open_game", season="2025/26", order=2),
    ]
    result, = build_consolidated_knowledge(rows, NOW)
    assert result.classification == "recurring_category"
    assert set(result.evidence_ids) == {x.observation_id for x in rows}


def test_consolidation_marks_single_season_category_as_temporary():
    rows = [
        observation("a1", "low_block", season="2023/24", order=0),
        observation("a2", "low_block", season="2023/24", order=0),
        observation("b1", "open_game", season="2024/25", order=1),
        observation("b2", "open_game", season="2024/25", order=1),
    ]
    result, = build_consolidated_knowledge(rows, NOW)
    assert result.classification == "temporary_or_changing_category"


def test_consolidation_does_not_bridge_missing_seasons_or_mix_phases_and_clubs():
    rows = [
        observation("a1", "low_block", season="2023/24", order=0, phase=1),
        observation("a2", "low_block", season="2023/24", order=0, phase=1),
        observation("b1", "low_block", season="2025/26", order=2, phase=1),
        observation("b2", "low_block", season="2025/26", order=2, phase=1),
        observation("c1", "low_block", season="2024/25", order=1, phase=2),
        observation("c2", "low_block", season="2024/25", order=1, phase=2),
        observation("d1", "low_block", season="2024/25", order=1, phase=1,
                    scope_type="club", scope_id="club-2"),
        observation("d2", "low_block", season="2024/25", order=1, phase=1,
                    scope_type="club", scope_id="club-2"),
    ]
    results = build_consolidated_knowledge(rows, NOW)
    assert all(x.classification == "insufficient_evidence" for x in results)


def test_consolidation_detects_numeric_stability_and_directional_change():
    stable = [
        observation("st1", 2.0, season="2023/24", order=0),
        observation("st2", 2.1, season="2023/24", order=0),
        observation("st3", 2.05, season="2024/25", order=1),
        observation("st4", 2.0, season="2024/25", order=1),
    ]
    rising = [
        observation("r1", 1.0, season="2023/24", order=0, dimension="club.points"),
        observation("r2", 1.1, season="2023/24", order=0, dimension="club.points"),
        observation("r3", 2.0, season="2024/25", order=1, dimension="club.points"),
        observation("r4", 2.1, season="2024/25", order=1, dimension="club.points"),
        observation("r5", 3.0, season="2025/26", order=2, dimension="club.points"),
        observation("r6", 3.1, season="2025/26", order=2, dimension="club.points"),
    ]
    results = {x.dimension: x.classification for x in build_consolidated_knowledge(stable + rising, NOW)}
    assert results["goals_per_match"] == "stable_numeric_level"
    assert results["club.points"] == "increasing_numeric_trend"


def test_consolidation_ignores_uncertified_and_late_evidence():
    rows = [
        observation("good1", "low_block", season="2023/24", order=0),
        observation("good2", "low_block", season="2023/24", order=0),
        observation("late1", "low_block", season="2024/25", order=1,
                    p=provenance(available_at=NOW)),
        observation("late2", "low_block", season="2024/25", order=1,
                    p=provenance(certified=False)),
    ]
    result, = build_consolidated_knowledge(rows, NOW)
    assert result.classification == "insufficient_evidence"
    assert set(result.evidence_ids) == {"good1", "good2"}


def test_numeric_consolidation_does_not_bridge_a_missing_season():
    rows = [
        observation("gap-1", 1.0, season="2023/24", order=0),
        observation("gap-2", 1.1, season="2023/24", order=0),
        observation("gap-3", 3.0, season="2025/26", order=2),
        observation("gap-4", 3.1, season="2025/26", order=2),
    ]
    result, = build_consolidated_knowledge(rows, NOW)
    assert result.classification == "insufficient_evidence"


def test_numeric_directional_trend_requires_three_consecutive_seasons():
    rows = [
        observation("trend-1", 1.0, season="2023/24", order=0),
        observation("trend-2", 1.1, season="2023/24", order=0),
        observation("trend-3", 2.0, season="2024/25", order=1),
        observation("trend-4", 2.1, season="2024/25", order=1),
        observation("trend-5", 4.0, season="2026/27", order=3),
        observation("trend-6", 4.1, season="2026/27", order=3),
    ]
    result, = build_consolidated_knowledge(rows, NOW)
    assert result.classification == "changing_numeric_pattern"


def test_consolidation_is_persisted_and_retrievable_by_scope(tmp_path):
    rows = [
        observation("persist-a", "low_block", season="2023/24", order=0),
        observation("persist-b", "low_block", season="2023/24", order=0),
        observation("persist-c", "low_block", season="2024/25", order=1),
        observation("persist-d", "low_block", season="2024/25", order=1),
        observation("other-club-a", "open_game", season="2023/24", order=0,
                    scope_type="club", scope_id="club-B"),
        observation("other-club-b", "open_game", season="2023/24", order=0,
                    scope_type="club", scope_id="club-B"),
    ]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "consolidated")
    store.save(snapshot, rows)

    loaded = store.load_consolidated()
    assert len(loaded) == 2
    championship = store.select_consolidated(
        competition_id="league-A", scope_type="championship"
    )
    assert len(championship) == 1
    assert championship[0].classification == "recurring_category"
    club = store.select_consolidated(scope_type="club", scope_id="club-B")
    assert len(club) == 1
    assert club[0].classification == "insufficient_evidence"


def test_consolidation_store_detects_tampering(tmp_path):
    import json

    rowset = [
        observation("tamper-a", 1.0),
        observation("tamper-b", 1.1),
    ]
    snapshot = build_five_memory_snapshot(rowset, NOW)
    store = FiveMemoryStore(tmp_path / "tamper-consolidation")
    store.save(snapshot, rowset)
    path = (tmp_path / "tamper-consolidation" / "consolidations" /
            f"{snapshot.knowledge_snapshot.snapshot_id}.json")
    data = json.loads(path.read_text())
    data["items"][0]["classification"] = "recurring_category"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="consolidation_integrity_failure"):
        store.load_consolidated()

# Consolidation persistence and contiguous-season regression coverage.


def test_latest_pointer_is_not_advanced_when_consolidation_write_fails(tmp_path, monkeypatch):
    import kenny.kte.memory_store as module

    store = FiveMemoryStore(tmp_path / "atomic-publish")
    first_rows = [observation("atomic-first", 1.0)]
    first = build_five_memory_snapshot(first_rows, NOW)
    store.save(first, first_rows)
    latest_before = (tmp_path / "atomic-publish" / "latest.json").read_bytes()

    second_rows = first_rows + [observation("atomic-second", 2.0)]
    second = build_five_memory_snapshot(second_rows, NOW, previous_snapshot=first)

    def fail_consolidation(*args, **kwargs):
        raise OSError("simulated_consolidation_disk_failure")

    monkeypatch.setattr(module, "_write_consolidation", fail_consolidation)
    with pytest.raises(OSError, match="simulated_consolidation_disk_failure"):
        store.save(second, second_rows)

    assert (tmp_path / "atomic-publish" / "latest.json").read_bytes() == latest_before
    assert store.load().snapshot.knowledge_snapshot.snapshot_id == first.knowledge_snapshot.snapshot_id
    assert not (tmp_path / "atomic-publish" / "consolidations" /
                f"{second.knowledge_snapshot.snapshot_id}.json").exists()


def test_successful_save_publishes_snapshot_and_consolidation_together(tmp_path):
    rows = [observation("atomic-ok-a", 1.0), observation("atomic-ok-b", 2.0)]
    snapshot = build_five_memory_snapshot(rows, NOW)
    store = FiveMemoryStore(tmp_path / "atomic-success")

    store.save(snapshot, rows)

    latest = json.loads((tmp_path / "atomic-success" / "latest.json").read_text())
    consolidation_path = (tmp_path / "atomic-success" / "consolidations" /
                          f"{snapshot.knowledge_snapshot.snapshot_id}.json")
    assert latest["snapshot_id"] == snapshot.knowledge_snapshot.snapshot_id
    assert consolidation_path.is_file()
    assert store.load_consolidated() == store.load_consolidated(snapshot.knowledge_snapshot.snapshot_id)
