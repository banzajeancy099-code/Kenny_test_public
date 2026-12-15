from datetime import UTC, datetime, timedelta

import pytest

from kenny.kte.historical_data_audit import (
    HistoricalFeatureEvidence, HistoricalMatch, audit_historical_data,
)


KICKOFF = datetime(2024, 1, 10, 18, 0, tzinfo=UTC)
MATCH = HistoricalMatch("target", "league-1", "2023/24", KICKOFF)


def proof(**overrides):
    values = dict(
        event_id="target", feature_name="team_form", role="pre_match_feature",
        source="provider", evidence_ref="archive://proof/1",
        available_at=KICKOFF - timedelta(hours=4),
        observed_at=KICKOFF - timedelta(hours=5), certified=True,
        evidence_id="proof-1",
    )
    values.update(overrides)
    return HistoricalFeatureEvidence(**values)


def test_three_hour_cutoff_accepts_data_available_before_limit():
    report = audit_historical_data([MATCH], [proof()])
    assert report["status"] == "AUDIT_PASS_PENDING_SOURCE_REFERENCE_REVIEW"
    assert report["findings_detail"][0]["status"] == "ACCEPTED_FOR_REVIEW"


def test_exact_three_hour_boundary_is_accepted():
    report = audit_historical_data(
        [MATCH], [proof(available_at=KICKOFF - timedelta(hours=3))]
    )
    assert report["status_counts"]["ACCEPTED_FOR_REVIEW"] == 1


def test_data_after_three_hour_boundary_is_quarantined():
    report = audit_historical_data(
        [MATCH], [proof(available_at=KICKOFF - timedelta(hours=2, minutes=59))]
    )
    assert report["findings_detail"][0]["reason"] == "published_after_three_hour_cutoff"


def test_missing_availability_timestamp_is_quarantined():
    report = audit_historical_data([MATCH], [proof(available_at=None)])
    assert report["findings_detail"][0]["reason"] == "availability_timestamp_missing"


def test_uncertified_evidence_is_quarantined():
    report = audit_historical_data([MATCH], [proof(certified=False)])
    assert report["findings_detail"][0]["reason"] == "evidence_not_certified"


def test_retrospective_fact_requires_prior_source_match():
    earlier = proof(
        role="retrospective_fact", source_match_id="previous",
        source_match_kickoff_utc=KICKOFF - timedelta(days=7),
    )
    report = audit_historical_data([MATCH], [earlier])
    assert report["findings_detail"][0]["status"] == "ACCEPTED_FOR_REVIEW"


def test_future_source_match_is_quarantined_even_if_timestamp_claims_early():
    future = proof(
        role="retrospective_fact", source_match_id="future",
        source_match_kickoff_utc=KICKOFF + timedelta(days=1),
    )
    report = audit_historical_data([MATCH], [future])
    assert report["findings_detail"][0]["reason"] == "source_match_not_prior_to_target_match"


def test_target_label_is_never_a_feature():
    label = proof(
        role="target_label", available_at=KICKOFF + timedelta(hours=2),
        observed_at=KICKOFF + timedelta(hours=2),
    )
    report = audit_historical_data([MATCH], [label])
    assert report["findings_detail"][0]["status"] == "LABEL_ONLY"


def test_uncertified_target_label_is_quarantined():
    label = proof(role="target_label", certified=False)
    report = audit_historical_data([MATCH], [label])
    assert report["findings_detail"][0]["reason"] == "evidence_not_certified"


def test_missing_feature_evidence_is_explicitly_quarantined():
    report = audit_historical_data(
        [MATCH], [proof(feature_name="different_feature")],
        expected_features=["team_form"],
    )
    assert any(x["reason"] == "missing_evidence" for x in report["findings_detail"])


def test_timezone_naive_match_is_rejected():
    with pytest.raises(ValueError, match="timezone_aware"):
        HistoricalMatch("x", "l", "s", datetime(2024, 1, 1))


def test_duplicate_evidence_tuple_is_rejected():
    with pytest.raises(ValueError, match="duplicate_match_feature"):
        audit_historical_data([MATCH], [proof(), proof(evidence_id="proof-2")])


def test_report_is_stable_and_never_starts_training():
    one = audit_historical_data([MATCH], [proof()])
    two = audit_historical_data([MATCH], [proof()])
    assert one["report_sha256"] == two["report_sha256"]
    assert one["training_started"] is False
    assert one["model_fit_performed"] is False
    assert one["neon_written"] is False
