"""Chronological KTE timeline and evidence-linked historical narrative."""
from __future__ import annotations
from collections import defaultdict


def _ordered(rows):
    return sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))


def build_timeline(rows):
    ordered = _ordered(rows)
    total = len(ordered)
    bands = [
        ("season_start", 0, 10), ("early_season", 10, 25),
        ("pre_midpoint", 25, 50), ("post_midpoint", 50, 65),
        ("late_season", 65, 90), ("season_end", 90, 100.000001),
    ]
    timeline = []
    for index, row in enumerate(ordered):
        gf, ga = row.get("kte_goals_for"), row.get("kte_goals_against")
        phase = next(name for name, low, high in bands if low <= (index / total) * 100 < high) if total else None
        timeline.append({
            "sequence": index + 1, "event_id": str(row.get("event_id", "")),
            "kickoff_utc": row.get("kickoff_utc"), "phase": phase,
            "venue": row.get("kte_venue"), "opponent_id": row.get("kte_opponent_id"),
            "opponent": row.get("kte_opponent_name"),
            "goals_for": gf, "goals_against": ga,
            "result": row.get("kte_result"), "points": row.get("kte_points"),
            "formation": row.get("formation") or row.get("team_formation"),
            "roles": row.get("team_roles") or row.get("player_roles"),
            "match_state": row.get("match_state") or row.get("score_state"),
        })
    phases = []
    for name, low, high in bands:
        selected = [item for item in timeline if item["phase"] == name]
        known = [item for item in selected if item["points"] is not None]
        phases.append({
            "phase": name, "matches": len(selected),
            "scored_matches": len([m for m in known if m["goals_for"] > 0]),
            "points": sum(m["points"] for m in known),
            "goals_for": sum(m["goals_for"] for m in known),
            "goals_against": sum(m["goals_against"] for m in known),
            "event_ids": [m["event_id"] for m in selected],
        })
    return {
        "status": "DESCRIPTIVE_EXPLORATORY", "matches_observed": total,
        "chronology": timeline, "six_phases": phases,
        "evidence_event_ids": [m["event_id"] for m in timeline],
        "phase_boundary_policy": "match-order percentage bands: 0-<10, 10-<25, 25-<50, 50-<65, 65-<90, 90-100",
    }


def analyze_match_context(rows):
    ordered = _ordered(rows)
    opponents = defaultdict(list)
    situations = defaultdict(list)
    for row in ordered:
        opponents[row.get("kte_opponent_name", "unknown")].append(row)
        # Only explicit source fields are accepted; scorelines are not used to invent game states.
        state = row.get("match_state") or row.get("score_state")
        if state not in (None, ""):
            situations[str(state)].append(row)
    def summarize(items):
        known = [r for r in items if r.get("kte_points") is not None]
        return {
            "matches": len(items), "known_results": len(known),
            "wins": sum(r["kte_result"] == "W" for r in known),
            "draws": sum(r["kte_result"] == "D" for r in known),
            "losses": sum(r["kte_result"] == "L" for r in known),
            "points": sum(r["kte_points"] for r in known),
            "event_ids": [str(r.get("event_id", "")) for r in items],
        }
    return {
        "opponent_records": {name: summarize(items) for name, items in sorted(opponents.items())},
        "explicit_match_situations": {name: summarize(items) for name, items in sorted(situations.items())},
        "situation_evidence_policy": "Only explicit match-state fields; no inferred leading/trailing/halftime states.",
    }


def analyze_tactical_evidence(rows):
    ordered = _ordered(rows)
    formations, roles = defaultdict(list), defaultdict(list)
    for row in ordered:
        formation = row.get("formation") or row.get("team_formation")
        if formation:
            formations[str(formation)].append(str(row.get("event_id", "")))
        raw_roles = row.get("team_roles") or row.get("player_roles")
        if isinstance(raw_roles, dict):
            for role, count in raw_roles.items():
                roles[str(role)].append(str(row.get("event_id", "")))
        elif isinstance(raw_roles, list):
            for role in raw_roles:
                roles[str(role)].append(str(row.get("event_id", "")))
    return {
        "formation_evidence": {name: {"matches": len(ids), "event_ids": ids} for name, ids in sorted(formations.items())},
        "role_evidence": {name: {"observations": len(ids), "event_ids": ids} for name, ids in sorted(roles.items())},
        "lineup_composition_rows": sum(bool(r.get("lineup_players")) for r in ordered),
        "limits": "Roles/compositions are reported only when explicitly supplied; formation alone does not establish player roles.",
    }


def build_historical_narrative(rows, timeline=None):
    ordered = _ordered(rows)
    timeline = timeline or build_timeline(ordered)
    phases = timeline["six_phases"]
    paragraphs = []
    for phase in phases:
        if not phase["matches"]:
            continue
        paragraphs.append({
            "phase": phase["phase"],
            "text": (f"Sur {phase['matches']} matchs observés, l'équipe a pris {phase['points']} points, "
                     f"marqué {phase['goals_for']} buts et encaissé {phase['goals_against']}."),
            "evidence_event_ids": phase["event_ids"],
            "scope": "descriptive; no causal attribution",
        })
    known = [r for r in ordered if r.get("kte_points") is not None]
    best = [r for r in known if r["kte_result"] == "W"]
    worst = [r for r in known if r["kte_result"] == "L"]
    highlights = []
    if best:
        max_margin = max(r["kte_goals_for"] - r["kte_goals_against"] for r in best)
        ids = [str(r["event_id"]) for r in best if r["kte_goals_for"] - r["kte_goals_against"] == max_margin]
        highlights.append({"type": "largest_win_margin", "margin": max_margin, "event_ids": ids})
    if worst:
        max_margin = max(r["kte_goals_against"] - r["kte_goals_for"] for r in worst)
        ids = [str(r["event_id"]) for r in worst if r["kte_goals_against"] - r["kte_goals_for"] == max_margin]
        highlights.append({"type": "largest_loss_margin", "margin": max_margin, "event_ids": ids})
    return {
        "status": "EVIDENCE_LINKED_DESCRIPTIVE_NARRATIVE",
        "phase_narratives": paragraphs, "match_highlights": highlights,
        "all_claims_have_event_ids": all(bool(p["evidence_event_ids"]) for p in paragraphs),
        "causal_claims_made": False,
    }
