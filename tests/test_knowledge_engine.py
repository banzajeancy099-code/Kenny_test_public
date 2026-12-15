from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.knowledge_engine import (
    KnowledgeObservation, build_knowledge_snapshot,
)
from kenny.kte.longitudinal_engines import Provenance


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
