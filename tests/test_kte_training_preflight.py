from __future__ import annotations

import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from scripts.kte_training_preflight import build_report, chronological_partitions, validate_target


def sample_rows():
    rows = []
    for i in range(10):
        day = datetime(2023, 8, 1, tzinfo=UTC) + timedelta(days=i)
        hg, ag = (2, 1) if i % 2 else (1, 0)
        rows.append({
            "event_id": f"m{i}", "season_id": "362",
            "kickoff_utc": day.isoformat(), "target_over_2_5": str(int(hg + ag > 2)),
            "target_home_goals": str(hg), "target_away_goals": str(ag),
            "home_team_id": "A", "away_team_id": "B", "phase_6": str(1 + i % 6),
            "home_form": str(i), "away_form": str(i + 1),
        })
    return rows


def write_inputs(tmp_path: Path, rows):
    dataset = tmp_path / "matches.csv"
    with dataset.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    records = []
    for row in rows:
        kickoff = datetime.fromisoformat(row["kickoff_utc"])
        for feature in ("home_form", "away_form"):
            records.append({
                "evidence_id": f"{feature}-{row['event_id']}",
                "event_id": row["event_id"],
                "feature_name": feature,
                "role": "pre_match_feature",
                "source": "audited-source",
                "evidence_ref": f"archive:{feature}:{row['event_id']}",
                "available_at": (kickoff - timedelta(hours=4)).isoformat(),
                "observed_at": (kickoff - timedelta(hours=5)).isoformat(),
                "certified": True,
            })
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps({
        "schema_version": 1,
        "expected_features": ["home_form", "away_form"],
        "evidence": records,
    }), encoding="utf-8")
    return dataset, evidence


def test_split_is_chronological_and_has_disjoint_match_ids():
    rows = sample_rows()
    parts = chronological_partitions(rows)
    dates = {r["event_id"]: r["kickoff_utc"] for r in rows}
    latest_train = max(dates[x] for x in parts["train"])
    earliest_validation = min(dates[x] for x in parts["validation"])
    latest_validation = max(dates[x] for x in parts["validation"])
    earliest_test = min(dates[x] for x in parts["test"])
    assert latest_train < earliest_validation
    assert latest_validation < earliest_test
    assert not (set(parts["train"]) & set(parts["validation"]) & set(parts["test"]))


def test_over25_target_is_recomputed_from_full_time_goals():
    rows = sample_rows()
    assert validate_target(rows) == {"0": 5, "1": 5}
    rows[0]["target_over_2_5"] = "1"
    with pytest.raises(ValueError, match="target_over_2_5_score_mismatch"):
        validate_target(rows)


def test_preflight_never_fits_and_builds_descriptive_knowledge(tmp_path):
    rows = sample_rows()
    dataset, evidence = write_inputs(tmp_path, rows)
    report = build_report(dataset, evidence, "362")
    assert report["model_fit_performed"] is False
    assert report["evaluation_performed"] is False
    assert report["target"] == "target_over_2_5"
    assert report["candidate_features_reviewable"] == ["home_form", "away_form"]
    assert report["descriptive_knowledge"]["status"] == "RETROSPECTIVE_DESCRIPTIVE_ONLY_NOT_CAUSAL"
    assert "A" in report["descriptive_knowledge"]["club_evolution_by_season_phase"]["competition_unspecified"]


def test_evidence_later_than_three_hour_margin_is_not_reviewable(tmp_path):
    rows = sample_rows()
    dataset, evidence = write_inputs(tmp_path, rows)
    data = json.loads(evidence.read_text())
    record = next(x for x in data["evidence"] if x["feature_name"] == "home_form" and x["event_id"] == "m0")
    record["available_at"] = rows[0]["kickoff_utc"]
    evidence.write_text(json.dumps(data))
    report = build_report(dataset, evidence, "362")
    assert report["candidate_features_reviewable"] == ["away_form"]
    assert report["feature_evidence"]["home_form"]["missing_or_invalid_available_at"] == 1


def test_observed_after_available_is_not_reviewable(tmp_path):
    rows = sample_rows()
    dataset, evidence = write_inputs(tmp_path, rows)
    data = json.loads(evidence.read_text())
    record = next(x for x in data["evidence"] if x["feature_name"] == "home_form" and x["event_id"] == "m0")
    record["observed_at"] = (
        datetime.fromisoformat(record["available_at"]) + timedelta(minutes=1)
    ).isoformat()
    evidence.write_text(json.dumps(data))
    report = build_report(dataset, evidence, "362")
    assert "home_form" not in report["candidate_features_reviewable"]
    assert report["feature_evidence"]["home_form"]["observed_after_available"] == 1


def test_unverified_evidence_references_never_auto_certify(tmp_path):
    rows = sample_rows()
    dataset, evidence = write_inputs(tmp_path, rows)
    report = build_report(dataset, evidence, "362")
    assert report["feature_certification"] == "NOT_CERTIFIED_UNTIL_INDEPENDENT_REVIEW"
    assert all(not x["evidence_refs_independently_verified"] for x in report["feature_evidence"].values())


def test_evidence_cannot_promote_target_or_odds_columns(tmp_path):
    rows = sample_rows()
    dataset, evidence = write_inputs(tmp_path, rows)
    data = json.loads(evidence.read_text())
    data["expected_features"].append("target_over_2_5")
    evidence.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="forbidden_or_label_feature"):
        build_report(dataset, evidence, "362")
