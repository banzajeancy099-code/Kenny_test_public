from datetime import datetime, timedelta, timezone

import pytest

from kenny.kte.longitudinal_engines import Provenance
from kenny.kte.memory_layers import MemoryFact
from kenny.kte.trend_detection import (
    StructuralChangeMarker, TrendObservation, build_memory_trend_patterns,
    detect_longitudinal_patterns,
)

NOW = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)


def prov():
    return Provenance("audited-source", NOW - timedelta(days=3),
                      NOW - timedelta(days=2), True, "v1")


def window(order, value, *, scope="league-A", scope_type="championship",
           scope_id="league-A", dimension="goals_per_match", prefix="w"):
    start = NOW - timedelta(days=(10 - order) * 10)
    end = start + timedelta(days=5)
    return [
        TrendObservation(f"{prefix}-{order}-{i}", scope, scope_type, scope_id,
                         dimension, f"{prefix}-{order}", order, start, end, value, prov())
        for i in range(2)
    ]


def test_detects_gradual_championship_behavior_change():
    rows = sum((window(i, value) for i, value in enumerate((1.0, 1.2, 1.5))), [])
    result, = detect_longitudinal_patterns(rows, NOW)
    assert result.classification == "gradual_championship_change"
    assert len(result.evidence_ids) == 6


def test_detects_sustained_club_decline_not_one_bad_window():
    rows = sum((window(i, value, scope_type="club", scope_id="club-A",
                       dimension="club.points_per_match")
                for i, value in enumerate((2.1, 1.8, 1.4))), [])
    result, = detect_longitudinal_patterns(rows, NOW, club_metric_directions={"club.points_per_match": "higher_is_better"})
    assert result.classification == "sustained_club_decline"


def test_detects_durable_tactical_style_change():
    rows = []
    for i, style in enumerate(("low_block", "open_game", "open_game", "open_game")):
        rows.extend(window(i, style, scope_type="club", scope_id="club-A",
                           dimension="tactical.style"))
    result, = detect_longitudinal_patterns(rows, NOW)
    assert result.classification == "durable_style_change"


def test_marks_short_lived_improvement_that_reverts():
    rows = sum((window(i, value, scope_type="club", scope_id="club-A",
                       dimension="club.points_per_match")
                for i, value in enumerate((1.0, 1.4, 1.02))), [])
    result, = detect_longitudinal_patterns(rows, NOW, club_metric_directions={"club.points_per_match": "higher_is_better"})
    assert result.classification == "short_lived_improvement"


def test_structural_event_is_temporal_marker_not_cause():
    rows = sum((window(i, value, scope_type="club", scope_id="club-A",
                       dimension="club.points_per_match")
                for i, value in enumerate((1.0, 1.5, 1.8))), [])
    event = StructuralChangeMarker(
        "league-A", "club-A", "coach_change",
        NOW - timedelta(days=55), "coach-tenure-2", prov(),
    )
    result, = detect_longitudinal_patterns(rows, NOW, structural_events=[event],
                                          club_metric_directions={"club.points_per_match": "higher_is_better"})
    assert result.classification == "observed_break_near_structural_change"
    assert result.related_events == (("coach_change", "coach-tenure-2"),)
    assert "causal" in result.interpretation


def test_rejects_uncertified_and_late_observations():
    rows = window(0, 1.0) + window(1, 1.2) + window(2, 1.4)
    bad = Provenance("source", NOW - timedelta(days=1), NOW, True, "v1")
    rows[-1] = TrendObservation("late", "league-A", "championship", "league-A",
                                "goals_per_match", "w-2", 2,
                                rows[-1].window_start, rows[-1].window_end, 1.4, bad)
    result, = detect_longitudinal_patterns(rows, NOW)
    assert result.classification == "insufficient_evidence"


def test_rejects_mixed_scope_and_invalid_window_metadata():
    with pytest.raises(ValueError, match="championship_scope_must_match_competition"):
        TrendObservation("x", "league-A", "championship", "club-A", "x", "w", 0,
                         NOW - timedelta(days=2), NOW - timedelta(days=1), 1.0, prov())


def test_does_not_call_a_metric_improvement_without_its_semantics():
    rows = sum((window(i, value, scope_type="club", scope_id="club-A",
                       dimension="club.goals_conceded")
                for i, value in enumerate((1.0, 1.4, 1.8))), [])
    result, = detect_longitudinal_patterns(rows, NOW)
    assert result.classification == "progressive_club_metric_change"


def test_detects_squad_change_as_temporal_marker_without_causality():
    rows = sum((window(i, value, scope_type="club", scope_id="club-A",
                       dimension="club.points_per_match")
                for i, value in enumerate((1.0, 1.5, 1.8))), [])
    event = StructuralChangeMarker(
        "league-A", "club-A", "squad_change",
        NOW - timedelta(days=55), "squad-registration-window", prov(),
    )
    result, = detect_longitudinal_patterns(
        rows, NOW, structural_events=[event],
        club_metric_directions={"club.points_per_match": "higher_is_better"},
    )
    assert result.classification == "observed_break_near_structural_change"
    assert result.related_events == (("squad_change", "squad-registration-window"),)



def memory_fact(oid, season, order, value, *, layer="championship",
                entity="league-A", phase=1, dimension="goals_per_match"):
    return MemoryFact(oid, "league-A", layer, entity, dimension, season, order,
                      value, prov(), phase)


def test_memory_adapter_builds_championship_trend_from_certified_facts():
    facts = []
    bounds = {}
    for order, (season, value) in enumerate((
        ("2023/24", 1.0), ("2024/25", 1.2), ("2025/26", 1.5)
    )):
        start = NOW - timedelta(days=(10 - order) * 30)
        end = start + timedelta(days=20)
        bounds[(season, 1)] = (start, end)
        facts.extend([
            memory_fact(f"{season}-a", season, order, value),
            memory_fact(f"{season}-b", season, order, value),
        ])
    result, = build_memory_trend_patterns(facts, NOW, window_bounds=bounds)
    assert result.classification == "gradual_championship_change"
    assert len(result.evidence_ids) == 6


def test_memory_adapter_keeps_current_season_out_of_historical_series():
    facts = []
    bounds = {}
    for order, (season, value) in enumerate((
        ("2023/24", 1.0), ("2024/25", 1.2), ("2025/26", 1.5),
        ("2026/27", 2.0),
    )):
        start = NOW - timedelta(days=(10 - order) * 20)
        end = start + timedelta(days=10)
        bounds[(season, 1)] = (start, end)
        facts.extend([
            memory_fact(f"{season}-a", season, order, value),
            memory_fact(f"{season}-b", season, order, value),
        ])
    patterns = build_memory_trend_patterns(facts, NOW, window_bounds=bounds)
    assert len(patterns) == 2
    historical = next(p for p in patterns if not p.dimension.startswith("current_tracking."))
    current = next(p for p in patterns if p.dimension.startswith("current_tracking."))
    assert historical.classification == "gradual_championship_change"
    assert current.classification == "insufficient_evidence"


def test_memory_adapter_requires_explicit_season_phase_bounds():
    facts = [memory_fact("missing-bounds", "2024/25", 1, 1.2)]
    with pytest.raises(ValueError, match="missing_explicit_trend_window_bounds"):
        build_memory_trend_patterns(facts, NOW, window_bounds={})
