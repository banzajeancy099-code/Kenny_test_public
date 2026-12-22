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
        "last_form": {"window_matches": len(form), **_record(form),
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




def analyze_tactical_evolution(rows: Iterable[dict]) -> dict:
    """Summarize explicitly recorded formations/styles; never infer tactics from scores."""
    ordered = sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))
    formation_rows = [(r, str(r.get("formation") or r.get("team_formation") or "").strip())
                      for r in ordered]
    formation_rows = [(r, f) for r, f in formation_rows if f]
    style_rows = [(r, str(r.get("tactical_style") or r.get("style_tag") or "").strip())
                  for r in ordered]
    style_rows = [(r, s) for r, s in style_rows if s]
    changes = []
    previous = None
    for row, formation in formation_rows:
        if previous is not None and formation != previous[1]:
            changes.append({"event_id": str(row["event_id"]), "from": previous[1], "to": formation})
        previous = (row, formation)
    return {
        "status": "DESCRIPTIVE_EXPLORATORY" if formation_rows or style_rows else "INSUFFICIENT_TACTICAL_EVIDENCE",
        "matches_observed": len(ordered),
        "matches_with_formation": len(formation_rows),
        "formation_counts": dict(sorted(Counter(f for _, f in formation_rows).items())),
        "observed_formation_changes": changes,
        "matches_with_explicit_style_tag": len(style_rows),
        "style_tag_counts": dict(sorted(Counter(s for _, s in style_rows).items())),
        "evidence_event_ids": sorted({str(r["event_id"]) for r, _ in formation_rows + style_rows}),
        "interpretation_limits": [
            "Formation is not a complete tactical description.",
            "No pressing, block height, transitions or tactical cause is inferred from scorelines.",
            "Missing formation/style fields remain unknown.",
        ],
    }


def analyze_kpe_contribution(rows: Iterable[dict]) -> dict:
    """Summarize attached KPE metrics only when their values and provenance are present."""
    ordered = list(rows)
    metrics: dict[str, list[float]] = {}
    evidence: dict[str, list[str]] = {}
    excluded_temporal = 0
    player_rows = 0
    for row in ordered:
        attached = row.get("kpe_metrics")
        if not isinstance(attached, dict) or not attached:
            continue
        player_rows += 1
        if row.get("kpe_publication_verified_before_cutoff") is not True:
            excluded_temporal += 1
            continue
        for name, value in attached.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                metrics.setdefault(str(name), []).append(float(value))
                evidence.setdefault(str(name), []).append(str(row.get("event_id", "")))
    summaries = {
        name: {
            "observations": len(values),
            "mean": round(sum(values) / len(values), 4),
            "event_ids": evidence[name],
        }
        for name, values in sorted(metrics.items())
    }
    return {
        "status": "DESCRIPTIVE_KPE_EVIDENCE_ONLY" if summaries else "NO_ELIGIBLE_KPE_METRICS",
        "player_match_rows_with_kpe_payload": player_rows,
        "rows_excluded_without_t_minus_3h_publication_proof": excluded_temporal,
        "eligible_metric_count": len(summaries),
        "metrics": summaries,
        "training_features_enabled": False,
        "interpretation_limits": [
            "KPE values are not converted into team impact or causal attribution.",
            "Rows without explicit pre-cutoff publication proof are excluded.",
            "No missing KPE metric is imputed.",
        ],
    }


def analyze_club_trajectory(rows: Iterable[dict]) -> dict:
    """Describe a team's season path in six chronological percentage bands."""
    ordered = sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))
    total = len(ordered)
    if not total:
        return {"status": "NO_DATA", "matches_observed": 0, "phases": []}
    bands = [
        ("season_start", 0, 10), ("early_season", 10, 25),
        ("pre_midpoint", 25, 50), ("post_midpoint", 50, 65),
        ("late_season", 65, 90), ("season_end", 90, 100.000001),
    ]
    phases = []
    for name, lower, upper in bands:
        selected = [r for i, r in enumerate(ordered)
                    if lower <= (i / total) * 100 < upper]
        known = [r for r in selected if r.get("kte_points") is not None]
        phases.append({
            "phase": name, "matches_observed": len(selected),
            "matches_with_known_scores": len(known),
            "points": sum(r["kte_points"] for r in known),
            "points_per_match": _mean([r["kte_points"] for r in known]),
            "goals_for": sum(r["kte_goals_for"] for r in known),
            "goals_against": sum(r["kte_goals_against"] for r in known),
            "event_ids": [str(r["event_id"]) for r in selected],
        })
    known = [r for r in ordered if r.get("kte_points") is not None]
    return {
        "status": "DESCRIPTIVE_EXPLORATORY",
        "matches_observed": total,
        "matches_with_known_scores": len(known),
        "season_points": sum(r["kte_points"] for r in known),
        "season_goals_for": sum(r["kte_goals_for"] for r in known),
        "season_goals_against": sum(r["kte_goals_against"] for r in known),
        "phases": phases,
        "interpretation_limits": [
            "Phase boundaries use match order as a percentage of the observed season sample.",
            "A single season does not establish a multi-season club trajectory.",
            "No mercato, coach, injury or financial cause is inferred.",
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
        "tactical_evolution": analyze_tactical_evolution(ordered),
        "kpe_contribution": analyze_kpe_contribution(ordered),
        "club_trajectory": analyze_club_trajectory(ordered),
        "training_started": False,
        "validation_or_certification_performed": False,
        "neon_written": False,
        "deployment": False,
    }
