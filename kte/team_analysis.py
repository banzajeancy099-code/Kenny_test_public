"""Descriptive KTE team identity analysis (exploratory, evidence-preserving).

This module summarizes observed match outcomes only. It does not infer tactics,
causality, opponent strength, or player impact from fields that are not present.
Missing scores stay unknown and are excluded from metric denominators.
"""
from __future__ import annotations

from collections import Counter
from typing import Iterable


def _mean(values: list[int | float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def _record(rows: list[dict]) -> dict:
    known = [r for r in rows if r.get("kte_points") is not None]
    return {
        "matches": len(rows),
        "matches_with_known_scores": len(known),
        "wins": sum(r["kte_result"] == "W" for r in known),
        "draws": sum(r["kte_result"] == "D" for r in known),
        "losses": sum(r["kte_result"] == "L" for r in known),
        "points": sum(r["kte_points"] for r in known),
        "points_per_match": _mean([r["kte_points"] for r in known]),
        "goals_for": sum(r["kte_goals_for"] for r in known),
        "goals_against": sum(r["kte_goals_against"] for r in known),
    }


def analyze_offensive_identity(rows: Iterable[dict]) -> dict:
    ordered = list(rows)
    known = [r for r in ordered if r.get("kte_goals_for") is not None]
    scored = [r for r in known if r["kte_goals_for"] > 0]
    return {
        "status": "DESCRIPTIVE_EXPLORATORY",
        "matches_observed": len(ordered),
        "matches_with_known_scores": len(known),
        "goals_for": sum(r["kte_goals_for"] for r in known),
        "goals_per_match": _mean([r["kte_goals_for"] for r in known]),
        "matches_scored": len(scored),
        "scoring_rate": round(len(scored) / len(known), 3) if known else None,
        "matches_without_scoring": len(known) - len(scored),
        "highest_goals_in_match": max((r["kte_goals_for"] for r in known), default=None),
        "evidence_event_ids": [str(r["event_id"]) for r in known],
        "interpretation_limits": ["No xG, shot quality, chance creation or causal explanation is inferred."],
    }


def analyze_defensive_identity(rows: Iterable[dict]) -> dict:
    ordered = list(rows)
    known = [r for r in ordered if r.get("kte_goals_against") is not None]
    clean = [r for r in known if r["kte_goals_against"] == 0]
    conceded_two_plus = [r for r in known if r["kte_goals_against"] >= 2]
    return {
        "status": "DESCRIPTIVE_EXPLORATORY",
        "matches_observed": len(ordered),
        "matches_with_known_scores": len(known),
        "goals_against": sum(r["kte_goals_against"] for r in known),
        "goals_conceded_per_match": _mean([r["kte_goals_against"] for r in known]),
        "clean_sheets": len(clean),
        "clean_sheet_rate": round(len(clean) / len(known), 3) if known else None,
        "matches_conceding_two_or_more": len(conceded_two_plus),
        "highest_goals_conceded": max((r["kte_goals_against"] for r in known), default=None),
        "evidence_event_ids": [str(r["event_id"]) for r in known],
        "interpretation_limits": ["No defensive actions, xGA, goalkeeper attribution or causal explanation is inferred."],
    }


def analyze_collective_behavior(rows: Iterable[dict], form_window: int = 5) -> dict:
    ordered = sorted(rows, key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))
    home = [r for r in ordered if r.get("kte_venue") == "home"]
    away = [r for r in ordered if r.get("kte_venue") == "away"]
    known = [r for r in ordered if r.get("kte_points") is not None]
    form = known[-form_window:] if form_window > 0 else []
    longest = {"type": None, "length": 0}
    current_type, current_len = None, 0
    for row in ordered:
        result = row.get("kte_result")
        if result not in {"W", "D", "L"}:
            current_type, current_len = None, 0
            continue
        if result == current_type:
            current_len += 1
        else:
            current_type, current_len = result, 1
        if current_len > longest["length"]:
            longest = {"type": current_type, "length": current_len}
    opponents = Counter(r.get("kte_opponent_name", "unknown") for r in ordered)
    return {
        "status": "DESCRIPTIVE_EXPLORATORY",
        "matches_observed": len(ordered),
        "home": _record(home),
        "away": _record(away),
        "last_form": {"window_matches": form_window, **_record(form),
                      "event_ids": [str(r["event_id"]) for r in form]},
        "longest_result_streak": longest,
        "opponents_observed": len(opponents),
        "opponent_match_counts": dict(sorted(opponents.items())),
        "chronological_event_ids": [str(r["event_id"]) for r in ordered],
        "interpretation_limits": [
            "Home/away and result patterns are descriptive, not explanations.",
            "Opponent strength, match state, style and tactical causes require additional evidence.",
        ],
    }


def analyze_team_identity(rows: Iterable[dict]) -> dict:
    ordered = sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))
    if not ordered:
        return {"status": "NO_DATA", "matches_observed": 0}
    return {
        "status": "DESCRIPTIVE_EXPLORATORY",
        "matches_observed": len(ordered),
        "offensive_identity": analyze_offensive_identity(ordered),
        "defensive_identity": analyze_defensive_identity(ordered),
        "collective_behavior": analyze_collective_behavior(ordered),
        "training_started": False,
        "validation_or_certification_performed": False,
        "neon_written": False,
        "deployment": False,
    }
