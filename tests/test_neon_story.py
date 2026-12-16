from datetime import datetime, timedelta, timezone

import pytest

from kenny.kte.knowledge_engine import build_five_memory_snapshot, KnowledgeObservation
from kenny.kte.longitudinal_engines import Provenance

from kenny.kte.neon_story import (
    ENGINE_DOMAINS,
    EngineWrite,
    StoryStep,
    build_five_engine_writes,
    build_season_stage_plan,
    validate_stage_transition,
    validate_step_payload,
)


UTC = timezone.utc


def make_step(stage_key="preseason_mercato", step_order=0):
    event_time = datetime(2023, 7, 1, tzinfo=UTC)
    return StoryStep(
        step_order=step_order,
        stage_key=stage_key,
        event_time=event_time,
        decision_time=event_time,
        input_fingerprint="input-fingerprint",
        title="Checkpoint",
        narrative="État chronologique",
        metadata={},
    )


def make_writes():
    return [
        EngineWrite(
            engine_domain=domain,
            scope_type="competition" if domain == "championship" else "club",
            scope_id="serie-a" if domain == "championship" else "club-1",
            dimension=f"{domain}.status",
            payload={"status": "not_yet_observable"},
            source_fingerprint=f"source-{domain}",
            source_name="audited-test-fixture",
            evidence_refs=(f"evidence-{domain}",),
            temporal_classification="retrospective_only",
            title=f"{domain} checkpoint",
            narrative=f"{domain} history recorded",
        )
        for domain in sorted(ENGINE_DOMAINS)
    ]


def test_each_checkpoint_requires_all_five_engines():
    validate_step_payload(make_step(), make_writes())


def test_each_engine_can_write_multiple_scoped_facts_in_one_checkpoint():
    writes = make_writes()
    writes.append(
        EngineWrite(
            engine_domain="clubs",
            scope_type="club",
            scope_id="club-2",
            dimension="clubs.post_mercato_baseline",
            payload={"status": "observed"},
            source_fingerprint="source-club-2",
            source_name="audited-test-fixture",
            evidence_refs=("club-2-evidence",),
            temporal_classification="retrospective_only",
            title="Club baseline",
            narrative="Second club baseline",
        )
    )
    validate_step_payload(make_step(), writes)


def test_odds_or_h2h_nested_in_payload_are_rejected():
    writes = make_writes()
    original = writes[0]
    writes[0] = EngineWrite(
        engine_domain=original.engine_domain,
        scope_type=original.scope_type,
        scope_id=original.scope_id,
        dimension=original.dimension,
        payload={"nested": {"cotes": 1.5}},
        source_fingerprint=original.source_fingerprint,
        source_name=original.source_name,
        evidence_refs=original.evidence_refs,
        temporal_classification=original.temporal_classification,
        title=original.title,
        narrative=original.narrative,
    )
    with pytest.raises(ValueError, match="forbidden_market_or_h2h_field"):
        validate_step_payload(make_step(), writes)


def test_pre_match_evidence_must_be_available_three_hours_before_decision():
    writes = make_writes()
    decision = datetime(2023, 7, 1, 18, tzinfo=UTC)
    writes[0] = EngineWrite(
        engine_domain=writes[0].engine_domain,
        scope_type=writes[0].scope_type,
        scope_id=writes[0].scope_id,
        dimension=writes[0].dimension,
        payload=writes[0].payload,
        source_fingerprint=writes[0].source_fingerprint,
        source_name=writes[0].source_name,
        evidence_refs=writes[0].evidence_refs,
        temporal_classification="pre_match_certified",
        title=writes[0].title,
        narrative=writes[0].narrative,
        observed_at=decision - timedelta(hours=2),
        available_at=decision - timedelta(hours=1),
    )
    step = StoryStep(
        0, "preseason_mercato", decision, decision, "fp", "title", "story", {}
    )
    with pytest.raises(ValueError, match="pre_match_evidence_must_be_available_3h_before_decision"):
        validate_step_payload(step, writes)


def test_opening_sequence_is_locked():
    validate_stage_transition(0, "preseason_mercato", None)
    validate_stage_transition(1, "post_mercato_club_baseline", "preseason_mercato")
    validate_stage_transition(2, "season_day_001", "post_mercato_club_baseline")
    validate_stage_transition(3, "matchday_001", "season_day_001")
    with pytest.raises(ValueError, match="story_stage_out_of_order_expected"):
        validate_stage_transition(1, "season_day_001", "preseason_mercato")


def test_first_ten_matchdays_checkpoint_is_mandatory():
    validate_stage_transition(13, "checkpoint_first_10_matchdays", "matchday_010")
    validate_stage_transition(14, "matchday_011", "checkpoint_first_10_matchdays")
    with pytest.raises(ValueError, match="first_10_matchdays_checkpoint_required"):
        validate_stage_transition(13, "matchday_011", "matchday_010")


def test_matchdays_cannot_be_skipped():
    with pytest.raises(ValueError, match="matchdays_must_be_written_in_order"):
        validate_stage_transition(5, "matchday_004", "matchday_002")


def test_step_timestamps_must_be_timezone_aware_and_ordered():
    step = make_step()
    validate_step_payload(step, make_writes())
    bad = StoryStep(
        0, "preseason_mercato", datetime(2023, 7, 1), datetime(2023, 7, 1),
        "fp", "title", "story", {}
    )
    with pytest.raises(ValueError, match="event_time_must_be_timezone_aware"):
        validate_step_payload(bad, make_writes())



def test_five_memory_snapshot_becomes_five_separate_neon_engine_writes():
    decision = datetime(2023, 8, 30, tzinfo=UTC)
    observation = KnowledgeObservation(
        observation_id="serie-a-2023-24-phase-1-goals",
        competition_id="serie-a",
        scope_type="championship",
        scope_id="serie-a",
        dimension="championship.goals_per_match",
        season_id="2023/24",
        season_order=0,
        value=2.4,
        provenance=Provenance(
            source="audited-match-results",
            observed_at=datetime(2023, 8, 20, tzinfo=UTC),
            available_at=datetime(2023, 8, 21, tzinfo=UTC),
            certified=True,
            definition_version="test-v1",
        ),
        phase=1,
    )
    snapshot = build_five_memory_snapshot([observation], decision)
    writes = build_five_engine_writes(
        snapshot, [observation],
        competition_id="serie-a", season_id="2023/24", season_order=0,
    )
    assert {write.engine_domain for write in writes} == ENGINE_DOMAINS
    championship = [write for write in writes if write.engine_domain == "championship"]
    assert len(championship) == 1
    assert championship[0].payload["numeric_mean"] == 2.4
    assert championship[0].evidence_refs == (observation.observation_id,)
    assert all(write.temporal_classification == "retrospective_only" for write in writes)


def test_empty_five_memory_checkpoint_still_records_each_engine_state():
    decision = datetime(2023, 8, 30, tzinfo=UTC)
    snapshot = build_five_memory_snapshot([], decision)
    writes = build_five_engine_writes(
        snapshot, [], competition_id="serie-a",
        season_id="2023/24", season_order=0,
    )
    assert {write.engine_domain for write in writes} == ENGINE_DOMAINS
    assert len(writes) == 5
    assert all(write.evidence_refs == () for write in writes)



def test_season_stage_plan_uses_certified_competition_matchday_count():
    plan_38 = build_season_stage_plan(38)
    plan_34 = build_season_stage_plan(34)
    assert plan_38[0:4] == (
        "preseason_mercato", "post_mercato_club_baseline",
        "season_day_001", "matchday_001",
    )
    assert plan_38[13] == "checkpoint_first_10_matchdays"
    assert plan_38[-2:] == ("matchday_038", "season_final")
    assert plan_34[-2:] == ("matchday_034", "season_final")
    assert "matchday_038" not in plan_34


def test_short_league_calendar_does_not_invent_first_ten_checkpoint():
    plan = build_season_stage_plan(8)
    assert "checkpoint_first_10_matchdays" not in plan
    assert plan[-2:] == ("matchday_008", "season_final")


def test_stage_validator_rejects_calendar_mismatch_and_wrong_step_index():
    from kenny.kte.neon_story import validate_stage_transition

    plan = build_season_stage_plan(34)
    validate_stage_transition(37, "matchday_034", "matchday_033", matchday_count=34)
    with pytest.raises(ValueError, match="matchdays_must_be_written_in_order"):
        validate_stage_transition(37, "matchday_038", "matchday_033", matchday_count=34)
    with pytest.raises(ValueError, match="matchdays_must_be_written_in_order"):
        validate_stage_transition(4, "matchday_003", "matchday_002", matchday_count=38)



def test_calendar_length_must_be_positive():
    with pytest.raises(ValueError, match="matchday_count_must_be_positive"):
        build_season_stage_plan(0)
