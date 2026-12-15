import csv
import json
from datetime import UTC, datetime, timedelta

import pytest

from scripts.kte_training_preflight import validate_feature_evidence
from kenny.kte.historical_data_audit import audit_historical_data, load_audit_inputs


KICKOFF = datetime(2024, 1, 10, 18, tzinfo=UTC)


def make_contract(tmp_path, proof):
    matches = tmp_path / "matches.csv"
    fields = [
        "event_id", "season_id", "kickoff_utc", "target_over_2_5",
        "target_home_goals", "target_away_goals", "home_team_id",
        "away_team_id", "phase_6", "home_form", "competition_id",
    ]
    with matches.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow({
            "event_id": "match-1", "season_id": "2023/24",
            "kickoff_utc": KICKOFF.isoformat(), "target_over_2_5": "1",
            "target_home_goals": "2", "target_away_goals": "1",
            "home_team_id": "H", "away_team_id": "A", "phase_6": "1",
            "home_form": "0.5", "competition_id": "league-1",
        })
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1, "expected_features": ["home_form"],
        "evidence": [proof],
    }), encoding="utf-8")
    return matches, registry


def complete_proof(**changes):
    value = {
        "evidence_id": "evidence-1", "event_id": "match-1",
        "feature_name": "home_form", "role": "pre_match_feature",
        "source": "provider", "evidence_ref": "archive://proof/1",
        "available_at": (KICKOFF - timedelta(hours=4)).isoformat(),
        "observed_at": (KICKOFF - timedelta(hours=5)).isoformat(),
        "certified": True,
    }
    value.update(changes)
    return value


def test_both_engines_read_same_canonical_registry_and_agree(tmp_path):
    matches_path, registry_path = make_contract(tmp_path, complete_proof())
    with matches_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    preflight_features, preflight = validate_feature_evidence(rows, registry_path)
    matches, evidence = load_audit_inputs(matches_path, registry_path)
    audit = audit_historical_data(matches, evidence, expected_features=["home_form"])
    assert preflight_features == ["home_form"]
    assert preflight["home_form"]["admissible_for_review"] is True
    assert audit["findings_detail"][0]["status"] == "ACCEPTED_FOR_REVIEW"


def test_both_engines_quarantine_missing_timestamp(tmp_path):
    matches_path, registry_path = make_contract(tmp_path, complete_proof(available_at=None))
    with matches_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    preflight_features, preflight = validate_feature_evidence(rows, registry_path)
    matches, evidence = load_audit_inputs(matches_path, registry_path)
    audit = audit_historical_data(matches, evidence, expected_features=["home_form"])
    assert preflight_features == []
    assert preflight["home_form"]["missing_or_invalid_available_at"] == 1
    assert audit["findings_detail"][0]["reason"] == "availability_timestamp_missing"


def test_duplicate_evidence_id_rejected_by_historical_audit(tmp_path):
    one = complete_proof()
    two = complete_proof(source="other-source")
    matches_path, registry_path = make_contract(tmp_path, one)
    payload = json.loads(registry_path.read_text())
    payload["evidence"].append(two)
    registry_path.write_text(json.dumps(payload))
    matches, evidence = load_audit_inputs(matches_path, registry_path)
    with pytest.raises(ValueError, match="duplicate_evidence_id"):
        audit_historical_data(matches, evidence)


def test_incomplete_retrospective_source_is_quarantined_not_crashing(tmp_path):
    record = complete_proof(role="retrospective_fact")
    matches_path, registry_path = make_contract(tmp_path, record)
    matches, evidence = load_audit_inputs(matches_path, registry_path)
    report = audit_historical_data(matches, evidence, expected_features=["home_form"])
    assert report["findings_detail"][0]["status"] == "QUARANTINED"
    assert report["findings_detail"][0]["reason"] == "retrospective_source_metadata_missing"
