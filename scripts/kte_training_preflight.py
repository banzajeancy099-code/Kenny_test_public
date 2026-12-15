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
    except (TypeError, ValueError) as exc:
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
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    features = evidence.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("evidence_features_list_required")
    event_rows = {row["event_id"]: row for row in rows}
    accepted_features: list[str] = []
    audit: dict[str, Any] = {}
    for item in features:
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("evidence_feature_name_required")
        lowered = name.lower()
        if name in NON_FEATURE or lowered.startswith("target_") or any(x in lowered for x in FORBIDDEN):
            raise ValueError(f"forbidden_or_label_feature:{name}")
        if name not in rows[0]:
            raise ValueError(f"evidence_feature_not_in_dataset:{name}")
        match_evidence = item.get("matches", {})
        missing, uncertified, late, weak_refs = [], [], [], []
        for event_id, row in event_rows.items():
            proof = match_evidence.get(event_id)
            if not isinstance(proof, dict):
                missing.append(event_id)
                continue
            if proof.get("certified") is not True:
                uncertified.append(event_id)
            try:
                available = parse_time(proof.get("available_at", ""), "available_at")
                kickoff = parse_time(row["kickoff_utc"], "kickoff_utc")
                if available > kickoff - timedelta(hours=3):
                    late.append(event_id)
            except ValueError:
                late.append(event_id)
            if not proof.get("source") or not proof.get("evidence_ref"):
                weak_refs.append(event_id)
        audit[name] = {
            "matches_total": len(rows), "missing_evidence": len(missing),
            "uncertified": len(uncertified), "outside_three_hour_margin": len(late),
            "missing_source_or_evidence_reference": len(weak_refs),
            "admissible_for_review": not (missing or uncertified or late or weak_refs),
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
