#!/usr/bin/env python3
"""Fail-closed KTE preflight: target, chronology, evidence and descriptive knowledge.

This script NEVER fits a predictive model. It prepares independent chronological
partitions and retrospective championship/club summaries, then leaves training
blocked until evidence has been independently reviewed and explicitly approved.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

FORBIDDEN = ("h2h", "odds", "cote", "bookmaker", "market")
NON_FEATURE = {
    "target_over_2_5", "target_result", "target_home_goals", "target_away_goals",
    "target_home_win", "event_id", "season_id", "kickoff_utc", "split",
    "home_team_id", "away_team_id", "home_team_name", "away_team_name",
    "phase_6", "phase_6_name", "stage", "stage_name", "round_number",
    "temporal_cutoff", "phase_fraction",
}
REQUIRED_MATCH_FIELDS = {
    "event_id", "season_id", "kickoff_utc", "target_over_2_5",
    "target_home_goals", "target_away_goals",
    "home_team_id", "away_team_id", "phase_6",
}


def parse_time(value: str, label: str) -> datetime:
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"{label}_invalid_iso_datetime:{value}") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label}_must_be_timezone_aware")
    return result


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("dataset_empty")
    missing = REQUIRED_MATCH_FIELDS - set(rows[0])
    if missing:
        raise ValueError(f"missing_required_columns:{sorted(missing)}")
    return rows


def chronological_partitions(rows: list[dict[str, str]]) -> dict[str, list[str]]:
    """Split whole kickoff dates: earliest 60% train, next 20% validation, latest test."""
    dates = sorted({parse_time(row["kickoff_utc"], "kickoff_utc").date().isoformat()
                    for row in rows})
    if len(dates) < 3:
        raise ValueError("at_least_three_distinct_kickoff_dates_required")
    n = len(dates)
    train_end = max(1, int(n * 0.60))
    validation_end = max(train_end + 1, int(n * 0.80))
    validation_end = min(validation_end, n - 1)
    date_split = {}
    for day in dates[:train_end]:
        date_split[day] = "train"
    for day in dates[train_end:validation_end]:
        date_split[day] = "validation"
    for day in dates[validation_end:]:
        date_split[day] = "test"
    result = {"train": [], "validation": [], "test": []}
    for row in sorted(rows, key=lambda r: (r["kickoff_utc"], r["event_id"])):
        day = parse_time(row["kickoff_utc"], "kickoff_utc").date().isoformat()
        result[date_split[day]].append(row["event_id"])
    if not all(result.values()):
        raise ValueError("chronological_split_empty_partition")
    return result


def validate_target(rows: list[dict[str, str]]) -> dict[str, int]:
    counts = {"0": 0, "1": 0}
    for row in rows:
        label = row["target_over_2_5"]
        if label not in counts:
            raise ValueError("target_over_2_5_must_be_binary_0_or_1")
        home, away = int(row["target_home_goals"]), int(row["target_away_goals"])
        if home < 0 or away < 0:
            raise ValueError("negative_post_match_score")
        expected = "1" if home + away > 2 else "0"
        if label != expected:
            raise ValueError(f"target_over_2_5_score_mismatch:{row['event_id']}")
        counts[label] += 1
    if not all(counts.values()):
        raise ValueError("target_over_2_5_requires_both_classes")
    return counts


def validate_feature_evidence(
    rows: list[dict[str, str]], evidence_path: Path
) -> tuple[list[str], dict[str, Any]]:
    """Validate the canonical flat evidence registry; never infer timestamps."""
    payload = json.loads(evidence_path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise ValueError("unsupported_evidence_registry_schema_version")
    expected = payload.get("expected_features")
    records = payload.get("evidence")
    if not isinstance(expected, list) or not expected:
        raise ValueError("evidence_expected_features_list_required")
    if len(expected) != len(set(expected)) or not all(isinstance(x, str) and x.strip() for x in expected):
        raise ValueError("evidence_expected_features_must_be_unique_nonempty_names")
    if not isinstance(records, list):
        raise ValueError("evidence_records_list_required")

    event_rows = {row["event_id"]: row for row in rows}
    expected_set = set(expected)
    for name in expected:
        lowered = name.lower()
        if name in NON_FEATURE or lowered.startswith("target_") or any(x in lowered for x in FORBIDDEN):
            raise ValueError(f"forbidden_or_label_feature:{name}")
        if name not in rows[0]:
            raise ValueError(f"evidence_feature_not_in_dataset:{name}")
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    seen_keys: set[tuple[str, str, str, str]] = set()
    seen_ids: set[str] = set()
    audit: dict[str, Any] = {}

    for proof in records:
        if not isinstance(proof, dict):
            raise ValueError("evidence_record_must_be_object")
        event_id = proof.get("event_id")
        name = proof.get("feature_name")
        role = proof.get("role")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("evidence_feature_name_required")
        source = proof.get("source")
        evidence_ref = proof.get("evidence_ref")
        evidence_id = proof.get("evidence_id")
        if event_id not in event_rows:
            raise ValueError(f"evidence_references_unknown_event:{event_id}")
        if role not in {"pre_match_feature", "retrospective_fact", "target_label"}:
            raise ValueError(f"invalid_evidence_role:{role}")
        lowered = name.lower()
        if role == "target_label":
            if not lowered.startswith("target_") or name not in rows[0]:
                raise ValueError(f"invalid_target_label_evidence:{name}")
        else:
            if name not in expected_set:
                raise ValueError(f"evidence_feature_not_declared:{name}")
            if name in NON_FEATURE or lowered.startswith("target_") or any(x in lowered for x in FORBIDDEN):
                raise ValueError(f"forbidden_or_label_feature:{name}")
            if name not in rows[0]:
                raise ValueError(f"evidence_feature_not_in_dataset:{name}")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("evidence_source_required")
        if not isinstance(evidence_ref, str) or not evidence_ref.strip():
            raise ValueError("evidence_reference_required")
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise ValueError("evidence_id_required")
        if evidence_id in seen_ids:
            raise ValueError(f"duplicate_evidence_id:{evidence_id}")
        seen_ids.add(evidence_id)
        key = (event_id, name, role, source)
        if key in seen_keys:
            raise ValueError("duplicate_match_feature_role_source_evidence")
        seen_keys.add(key)
        if role == "target_label":
            # Labels are retained in the shared registry for the temporal audit,
            # but are never counted as candidate predictors by this preflight.
            continue
        grouped[(event_id, name)].append(proof)

    accepted_features: list[str] = []
    for name in expected:
        missing, uncertified, late, weak_refs = [], [], [], []
        missing_observed, inconsistent_clock, invalid_history = [], [], []
        for event_id, row in event_rows.items():
            proofs = grouped.get((event_id, name), [])
            if not proofs:
                missing.append(event_id)
                continue
            kickoff = parse_time(row["kickoff_utc"], "kickoff_utc")
            cutoff = kickoff - timedelta(hours=3)
            for proof in proofs:
                if proof.get("certified") is not True:
                    uncertified.append(event_id)
                available_raw = proof.get("available_at")
                observed_raw = proof.get("observed_at")
                if not available_raw:
                    late.append(event_id)
                    continue
                if not observed_raw:
                    missing_observed.append(event_id)
                    continue
                # Non-empty malformed timestamps fail identically to the historical
                # audit loader; only genuinely absent timestamps become quarantine counts.
                available = parse_time(available_raw, "available_at")
                observed = parse_time(observed_raw, "observed_at")
                if observed > available:
                    inconsistent_clock.append(event_id)
                if available > cutoff:
                    late.append(event_id)
                if proof["role"] == "retrospective_fact":
                    try:
                        source_kickoff = parse_time(
                            proof.get("source_match_kickoff_utc", ""), "source_match_kickoff_utc"
                        )
                    except ValueError:
                        invalid_history.append(event_id)
                    else:
                        if (not proof.get("source_match_id")
                                or proof.get("source_match_id") == event_id
                                or source_kickoff >= kickoff):
                            invalid_history.append(event_id)
        audit[name] = {
            "matches_total": len(rows),
            "missing_evidence": len(missing),
            "uncertified": len(uncertified),
            "missing_or_invalid_available_at": len(late),
            "missing_or_invalid_observed_at": len(missing_observed),
            "observed_after_available": len(inconsistent_clock),
            "invalid_retrospective_source": len(invalid_history),
            "admissible_for_review": not (
                missing or uncertified or late or missing_observed
                or inconsistent_clock or invalid_history
            ),
            "evidence_refs_independently_verified": False,
        }
        if audit[name]["admissible_for_review"]:
            accepted_features.append(name)
    return accepted_features, audit

def descriptive_knowledge(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Retrospective results-only knowledge; never a predictor or causal explanation."""
    league = defaultdict(lambda: {"matches": 0, "goals": 0, "over25": 0, "btts": 0})
    clubs = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {
        "matches": 0, "points": 0, "goals_for": 0, "goals_against": 0
    })))
    for row in rows:
        hg, ag = int(row["target_home_goals"]), int(row["target_away_goals"])
        phase = str(row["phase_6"])
        comp = str(row.get("competition_id") or row.get("league") or row.get("competition") or "competition_unspecified")
        stats = league[comp]
        stats["matches"] += 1
        stats["goals"] += hg + ag
        stats["over25"] += int(hg + ag > 2)
        stats["btts"] += int(hg > 0 and ag > 0)
        for side, gf, ga in (("home", hg, ag), ("away", ag, hg)):
            club = row.get(f"{side}_team_id") or row.get(f"{side}_team_name")
            if not club:
                continue
            item = clubs[comp][club][phase]
            item["matches"] += 1
            item["goals_for"] += gf
            item["goals_against"] += ga
            item["points"] += 3 if gf > ga else (1 if gf == ga else 0)
    league_out = {}
    for comp, s in sorted(league.items()):
        n = s["matches"]
        league_out[comp] = {
            **s, "goals_per_match": round(s["goals"] / n, 4),
            "over25_frequency": round(s["over25"] / n, 4),
            "btts_frequency": round(s["btts"] / n, 4),
        }
    club_out = {}
    for comp, teams in sorted(clubs.items()):
        club_out[comp] = {}
        for club, phases in sorted(teams.items()):
            club_out[comp][club] = {
                phase: {
                    **values,
                    "points_per_match": round(values["points"] / values["matches"], 4),
                    "goals_for_per_match": round(values["goals_for"] / values["matches"], 4),
                    "goals_against_per_match": round(values["goals_against"] / values["matches"], 4),
                } for phase, values in sorted(phases.items())
            }
    return {
        "status": "RETROSPECTIVE_DESCRIPTIVE_ONLY_NOT_CAUSAL",
        "championship_behavior": league_out,
        "club_evolution_by_season_phase": club_out,
        "warning": "Post-match outcomes are used only for retrospective knowledge, never as pre-match predictors.",
    }


def build_report(dataset: Path, evidence_path: Path, expected_season: str | None = None) -> dict[str, Any]:
    rows = load_rows(dataset)
    if expected_season and {r["season_id"] for r in rows} != {expected_season}:
        raise ValueError("unexpected_season_id")
    ids = [r["event_id"] for r in rows]
    if not all(ids) or len(ids) != len(set(ids)):
        raise ValueError("missing_or_duplicate_event_ids")
    if any(any(token in col.lower() for token in FORBIDDEN) for col in rows[0]):
        raise ValueError("forbidden_h2h_odds_or_market_columns_present")
    # The preflight is run once per championship. Never silently combine leagues,
    # cups, friendlies, or differently typed competitions in one model lot.
    for kind_field in ("competition_kind", "match_type"):
        if kind_field in rows[0]:
            kinds = {r[kind_field].strip().lower() for r in rows if r.get(kind_field)}
            if kinds and kinds != {"league"}:
                raise ValueError(f"non_league_or_mixed_competition_kind:{sorted(kinds)}")
    for competition_field in ("competition_id", "league"):
        if competition_field in rows[0]:
            competitions = {r[competition_field].strip() for r in rows if r.get(competition_field)}
            if len(competitions) > 1:
                raise ValueError(f"multiple_competitions_in_one_lot:{sorted(competitions)}")
    target_counts = validate_target(rows)
    partitions = chronological_partitions(rows)
    features, evidence_audit = validate_feature_evidence(rows, evidence_path)
    return {
        "status": "BLOCKED_PENDING_INDEPENDENT_EVIDENCE_REVIEW",
        "training_started": False, "model_fit_performed": False,
        "evaluation_performed": False, "neon_written": False,
        "target": "target_over_2_5", "target_counts": target_counts,
        "rows": len(rows),
        "chronological_partitions": {k: {"rows": len(v), "event_ids": v} for k, v in partitions.items()},
        "partition_rule": "whole kickoff dates; earliest 60% train, next 20% validation, latest 20% test",
        "candidate_features_reviewable": features,
        "feature_evidence": evidence_audit,
        "feature_certification": "NOT_CERTIFIED_UNTIL_INDEPENDENT_REVIEW",
        "descriptive_knowledge": descriptive_knowledge(rows),
        "blocking_reason": "No model fitting is allowed by this preflight. Evidence references require independent verification and explicit training approval.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--season", default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.input, args.evidence, args.season)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "descriptive_knowledge"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
