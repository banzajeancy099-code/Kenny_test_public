"""Evidence-based match-state, player-role and club-event analysis for KTE.

Only explicit event timelines, role labels and dated club events are consumed.
The module never infers causality from temporal coincidence.
"""
from __future__ import annotations

from collections import Counter, defaultdict


def _ordered(rows):
    return sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))


def _minute(event):
    value = event.get("minute", event.get("elapsed_minute"))
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result >= 0 else None


def analyze_match_states(rows):
    """Reconstruct lead/draw/trail states from explicit chronological goal events."""
    match_reports = []
    aggregate = Counter()
    transitions = Counter()
    evidence = []
    for row in _ordered(rows):
        events = row.get("match_events") or row.get("events") or []
        goals = []
        for event in events:
            kind = str(event.get("type") or event.get("event_type") or "").casefold()
            if kind not in {"goal", "own_goal", "penalty_goal"}:
                continue
            minute = _minute(event)
            side = str(event.get("team_side") or "").casefold()
            if minute is None or side not in {"team", "opponent"}:
                continue
            goals.append((minute, side, str(event.get("event_id") or row.get("event_id", ""))))
        goals.sort(key=lambda item: item[0])
        if not goals:
            continue
        team_score = opponent_score = 0
        states = []
        for minute, side, source_event_id in goals:
            before = "leading" if team_score > opponent_score else "trailing" if team_score < opponent_score else "drawing"
            if side == "team":
                team_score += 1
            else:
                opponent_score += 1
            after = "leading" if team_score > opponent_score else "trailing" if team_score < opponent_score else "drawing"
            aggregate[before] += 1
            transitions[f"{before}_to_{after}"] += 1
            states.append({"minute": minute, "scoring_side": side, "state_before": before,
                           "state_after": after, "score_after": [team_score, opponent_score],
                           "source_event_id": source_event_id})
        final_state = "leading" if team_score > opponent_score else "trailing" if team_score < opponent_score else "drawing"
        match_reports.append({"match_event_id": str(row.get("event_id", "")),
                              "goal_events_reconstructed": len(states), "states": states,
                              "final_state_from_events": final_state})
        evidence.append(str(row.get("event_id", "")))
    return {
        "status": "DESCRIPTIVE_EXPLORATORY" if match_reports else "INSUFFICIENT_MATCH_EVENT_EVIDENCE",
        "matches_with_reconstructable_goal_timeline": len(match_reports),
        "state_exposures_before_goal_events": dict(sorted(aggregate.items())),
        "state_transitions": dict(sorted(transitions.items())),
        "matches": match_reports,
        "evidence_match_event_ids": evidence,
        "limitations": ["Requires complete, ordered goal events with team_side=team/opponent.",
                        "Does not infer half-time state, red-card impact or causal reaction.",
                        "A goal-event sequence does not measure all minutes spent in each score state."],
    }


def analyze_player_tactical_roles(rows):
    """Aggregate explicit player role labels and source-position evidence."""
    players = {}
    role_counts = Counter()
    role_events = defaultdict(list)
    for row in _ordered(rows):
        match_id = str(row.get("event_id", ""))
        stats = {str(p.get("player_id")): p for p in (row.get("kpe_player_match_rows") or [])
                 if p.get("player_id") not in (None, "")}
        for item in (row.get("lineup_players") or []):
            pid = str(item.get("player_id") or "")
            if not pid:
                continue
            stat = stats.get(pid, {})
            raw = stat.get("raw_player_row") if isinstance(stat.get("raw_player_row"), dict) else stat
            role = item.get("tactical_role") or item.get("player_role") or raw.get("tactical_role") or raw.get("player_role")
            position = item.get("source_position_code")
            rec = players.setdefault(pid, {"player_id": pid, "name": item.get("name"),
                "role_observations": Counter(), "position_codes": Counter(),
                "starter_selections": 0, "substitute_selections": 0,
                "minutes_observed": 0.0, "minutes_observations": 0,
                "metric_totals": Counter(), "metric_observations": Counter(), "event_ids": []})
            if role:
                role = str(role).strip()
                rec["role_observations"][role] += 1
                role_counts[role] += 1
                role_events[role].append(match_id)
            if position:
                rec["position_codes"][str(position)] += 1
            status = item.get("lineup_status")
            rec["starter_selections"] += status == "starter"
            rec["substitute_selections"] += status == "substitute"
            minutes = raw.get("minutes_played", raw.get("minutes"))
            try:
                if minutes not in (None, ""):
                    rec["minutes_observed"] += float(minutes)
                    rec["minutes_observations"] += 1
            except (TypeError, ValueError):
                pass
            metrics = raw.get("role_metrics") or {}
            if isinstance(metrics, dict):
                for key, value in metrics.items():
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        rec["metric_totals"][str(key)] += float(value)
                        rec["metric_observations"][str(key)] += 1
            rec["event_ids"].append(match_id)
    output = []
    for pid, rec in sorted(players.items(), key=lambda pair: (pair[1]["name"] or "", pair[0])):
        output.append({"player_id": pid, "name": rec["name"],
            "explicit_role_observations": dict(rec["role_observations"]),
            "source_position_codes": dict(rec["position_codes"]),
            "starter_selections": rec["starter_selections"],
            "substitute_selections": rec["substitute_selections"],
            "minutes_observed": round(rec["minutes_observed"], 2),
            "minutes_observations": rec["minutes_observations"],
            "explicit_metric_totals": dict(rec["metric_totals"]),
            "explicit_metric_observations": dict(rec["metric_observations"]),
            "event_ids": rec["event_ids"]})
    return {
        "status": "DESCRIPTIVE_EXPLORATORY" if players else "INSUFFICIENT_LINEUP_EVIDENCE",
        "players_observed": len(output), "explicit_role_counts": dict(sorted(role_counts.items())),
        "role_evidence_event_ids": {k: sorted(set(v)) for k, v in sorted(role_events.items())},
        "players": output,
        "role_policy": "Only explicit tactical_role/player_role labels are treated as tactical roles; source position codes remain separate.",
        "limitations": ["No role is inferred from formation or broad position category.",
                        "Player metrics are reported only when present in role_metrics; no missing metric is imputed.",
                        "Minutes are usage evidence, not proof of tactical effectiveness."],
    }


def analyze_club_events(rows):
    """Build a dated club-event ledger and link each event to nearby observed matches."""
    ledger = []
    seen = set()
    for row in _ordered(rows):
        for event in (row.get("club_events") or []):
            if not isinstance(event, dict):
                continue
            kind = str(event.get("type") or event.get("event_type") or "").strip()
            date = str(event.get("date") or row.get("kickoff_utc", "")).strip()
            label = str(event.get("label") or event.get("name") or "").strip()
            event_id = str(event.get("id") or f"{kind}|{date}|{label}")
            if not kind or not date or event_id in seen:
                continue
            seen.add(event_id)
            ledger.append({"club_event_id": event_id, "date": date, "type": kind,
                           "label": label or None, "person_or_player_id": event.get("person_or_player_id"),
                           "source": event.get("source"), "linked_match_event_id": str(row.get("event_id", ""))})
    ledger.sort(key=lambda item: (item["date"], item["club_event_id"]))
    by_type = Counter(item["type"] for item in ledger)
    return {
        "status": "DESCRIPTIVE_EXPLORATORY" if ledger else "NO_CLUB_EVENT_EVIDENCE",
        "club_event_count": len(ledger), "event_type_counts": dict(sorted(by_type.items())),
        "chronological_events": ledger,
        "evidence_match_event_ids": sorted({item["linked_match_event_id"] for item in ledger if item["linked_match_event_id"]}),
        "limitations": ["Only explicitly supplied dated events are included.",
                        "Temporal proximity does not establish that an event caused a performance change.",
                        "Absence and injury durations require explicit start/end dates; transfers require registration/arrival dates."],
    }


def analyze_deep_context(rows):
    ordered = _ordered(rows)
    return {
        "match_state_analysis": analyze_match_states(ordered),
        "player_tactical_role_analysis": analyze_player_tactical_roles(ordered),
        "club_evolution_events": analyze_club_events(ordered),
        "training_started": False,
        "validation_or_certification_performed": False,
        "neon_written": False,
        "deployment": False,
    }
