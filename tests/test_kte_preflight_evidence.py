import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from scripts.kte_training_preflight import validate_feature_evidence


KICKOFF = datetime(2024, 1, 10, 18, 0, tzinfo=UTC)


def write_inputs(tmp_path: Path, records, expected_features=None):
    dataset = tmp_path / "matches.csv"
    with dataset.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "event_id", "season_id", "kickoff_utc", "home_form", "target_over_2_5",
        ])
        writer.writeheader()
        writer.writerow({
            "event_id": "target", "season_id": "2023/24",
            "kickoff_utc": KICKOFF.isoformat(), "home_form": "0.5", "target_over_2_5": "1",
        })
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps({
        "schema_version": 1,
        "expected_features": expected_features or ["home_form"],
        "evidence": records,
    }), encoding="utf-8")
    with dataset.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return rows, evidence


def proof(**overrides):
    record = {
        "evidence_id": "proof-1",
        "event_id": "target",
        "feature_name": "home_form",
        "role": "pre_match_feature",
        "source": "audited-provider",
        "evidence_ref": "archive://source/proof-1",
        "available_at": (KICKOFF - timedelta(hours=4)).isoformat(),
        "observed_at": (KICKOFF - timedelta(hours=5)).isoformat(),
        "certified": True,
    }
    record.update(overrides)
    return record


def run_validation(tmp_path, records, expected_features=None):
    rows, path = write_inputs(tmp_path, records, expected_features)
    return validate_feature_evidence(rows, path)


def test_canonical_registry_accepts_complete_proof_for_review(tmp_path):
    accepted, audit = run_validation(tmp_path, [proof()])
    assert accepted == ["home_form"]
    assert audit["home_form"]["admissible_for_review"] is True
    assert audit["home_form"]["evidence_refs_independently_verified"] is False


def test_observed_at_is_required(tmp_path):
    accepted, audit = run_validation(tmp_path, [proof(observed_at=None)])
    assert accepted == []
    assert audit["home_form"]["missing_or_invalid_observed_at"] == 1


def test_observation_after_availability_is_rejected(tmp_path):
    accepted, audit = run_validation(
        tmp_path,
        [proof(
            available_at=(KICKOFF - timedelta(hours=4)).isoformat(),
            observed_at=(KICKOFF - timedelta(hours=3)).isoformat(),
        )],
    )
    assert accepted == []
    assert audit["home_form"]["observed_after_available"] == 1


def test_availability_after_three_hour_cutoff_is_rejected(tmp_path):
    accepted, audit = run_validation(
        tmp_path,
        [proof(available_at=(KICKOFF - timedelta(hours=2, minutes=59)).isoformat())],
    )
    assert accepted == []
    assert audit["home_form"]["missing_or_invalid_available_at"] == 1


def test_retrospective_fact_requires_prior_source_match(tmp_path):
    accepted, audit = run_validation(tmp_path, [proof(
        role="retrospective_fact",
        source_match_id="previous",
        source_match_kickoff_utc=(KICKOFF - timedelta(days=1)).isoformat(),
    )])
    assert accepted == ["home_form"]
    assert audit["home_form"]["invalid_retrospective_source"] == 0


def test_future_retrospective_source_is_rejected(tmp_path):
    accepted, audit = run_validation(tmp_path, [proof(
        role="retrospective_fact",
        source_match_id="future",
        source_match_kickoff_utc=(KICKOFF + timedelta(days=1)).isoformat(),
    )])
    assert accepted == []
    assert audit["home_form"]["invalid_retrospective_source"] == 1


def test_missing_match_proof_is_detected(tmp_path):
    accepted, audit = run_validation(tmp_path, [], ["home_form"])
    assert accepted == []
    assert audit["home_form"]["missing_evidence"] == 1


def test_duplicate_evidence_id_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="duplicate_evidence_id"):
        run_validation(tmp_path, [proof(), proof(
            evidence_id="proof-1", source="another-provider"
        )])


def test_target_label_cannot_be_declared_as_predictor(tmp_path):
    with pytest.raises(ValueError, match="invalid_target_label_evidence"):
        run_validation(tmp_path, [proof(role="target_label")])



def test_target_label_can_share_registry_but_is_never_a_predictor(tmp_path):
    label = {
        "evidence_id": "label-target",
        "event_id": "target",
        "feature_name": "target_over_2_5",
        "role": "target_label",
        "source": "official-result",
        "evidence_ref": "archive://result/target",
        "available_at": (KICKOFF + timedelta(hours=2)).isoformat(),
        "observed_at": (KICKOFF + timedelta(hours=2, minutes=1)).isoformat(),
        "certified": True,
    }
    accepted, audit = run_validation(tmp_path, [proof(), label])
    assert accepted == ["home_form"]
    assert "target_over_2_5" not in audit
