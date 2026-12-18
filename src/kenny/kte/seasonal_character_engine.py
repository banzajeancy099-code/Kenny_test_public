"""KTE descriptive season-character engine.

Learns championship and club behaviour from completed league matches.
This is a descriptive memory builder, not an Over/Under classifier and not
a certified pre-match predictor. It never consumes odds, H2H or target labels.
"""
from __future__ import annotations

from collections import defaultdict
from math import sqrt
from statistics import median
from typing import Iterable, Mapping

PHASE_NAMES = {
    1: "start_lt_10pct",
    2: "first_rounds_10_25pct",
    3: "before_midpoint_25_50pct",
    4: "after_midpoint_50_65pct",
    5: "before_end_65_90pct",
    6: "end_90_100pct",
}
HISTORICAL_SEASONS = ("2023/24", "2024/25", "2025/26")


def _number(row: Mapping[str, object], key: str) -> float:
    value = row.get(key)
    if value in (None, ""):
        raise ValueError(f"missing_required_value:{key}")
    result = float(value)
    if not result == result or result in (float("inf"), float("-inf")):
        raise ValueError(f"invalid_numeric_value:{key}")
    return result


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def _summary(matches: list[dict]) -> dict:
    n = len(matches)
    goals = [m["goals_for"] + m["goals_against"] for m in matches]
    gf = [m["goals_for"] for m in matches]
    ga = [m["goals_against"] for m in matches]
    wins = sum(m["points"] == 3 for m in matches)
    draws = sum(m["points"] == 1 for m in matches)
    losses = sum(m["points"] == 0 for m in matches)
    return {
        "matches": n,
        "points": sum(m["points"] for m in matches),
        "points_per_match": _rate(sum(m["points"] for m in matches), n),
        "goals_for": sum(gf),
        "goals_against": sum(ga),
        "goals_for_per_match": _rate(sum(gf), n),
        "goals_against_per_match": _rate(sum(ga), n),
        "goal_difference": sum(gf) - sum(ga),
        "goal_difference_per_match": _rate(sum(gf) - sum(ga), n),
        "win_rate": _rate(wins, n),
        "draw_rate": _rate(draws, n),
        "loss_rate": _rate(losses, n),
        "clean_sheet_rate": _rate(sum(x == 0 for x in ga), n),
        "failed_to_score_rate": _rate(sum(x == 0 for x in gf), n),
        "total_goals_per_match": _rate(sum(goals), n),
        "total_goals_median": median(goals) if goals else None,
        "total_goals_stddev": round(sqrt(sum((x - sum(goals)/n) ** 2 for x in goals) / n), 6) if n else None,
    }


def _phase_summaries(matches: list[dict]) -> dict:
    result = {}
    for phase in range(1, 7):
        selected = [m for m in matches if m["phase"] == phase]
        result[str(phase)] = {"name": PHASE_NAMES[phase], **_summary(selected)}
    return result


def build_season_character_memory(rows: Iterable[Mapping[str, object]]) -> dict:
    """Build one independent league/season memory from completed match rows."""
    source = list(rows)
    if not source:
        raise ValueError("no_match_rows")
    matches = []
    ids = set()
    competitions = set()
    seasons = set()
    for row in source:
        match_id = str(row.get("event_id", "")).strip()
        if not match_id:
            raise ValueError("event_id_required")
        if match_id in ids:
            raise ValueError("duplicate_event_id")
        ids.add(match_id)
        competition = str(row.get("competition_id", "")).strip()
        season = str(row.get("season", "")).strip().replace("_", "/")
        # Dataset stores 2023_24; normalize to 2023/24.
        if not competition or not season:
            raise ValueError("competition_and_season_required")
        competitions.add(competition)
        seasons.add(season)
        if str(row.get("competition_kind", "")).lower() != "league":
            raise ValueError("non_league_fixture_rejected")
        phase = int(_number(row, "phase_6"))
        if phase not in PHASE_NAMES:
            raise ValueError("invalid_season_phase")
        home_id = str(row.get("home_team_id", "")).strip()
        away_id = str(row.get("away_team_id", "")).strip()
        if not home_id or not away_id or home_id == away_id:
            raise ValueError("invalid_club_identity")
        hg = int(_number(row, "target_home_goals"))
        ag = int(_number(row, "target_away_goals"))
        if hg < 0 or ag < 0:
            raise ValueError("negative_score")
        kickoff = str(row.get("kickoff_utc", "")).strip()
        if not kickoff:
            raise ValueError("kickoff_utc_required")
        matches.append({
            "match_id": match_id, "competition_id": competition,
            "season": season, "kickoff_utc": kickoff, "phase": phase,
            "home_id": home_id, "home_name": str(row.get("home_team_name", home_id)),
            "away_id": away_id, "away_name": str(row.get("away_team_name", away_id)),
            "home_goals": hg, "away_goals": ag,
        })
    if len(competitions) != 1 or len(seasons) != 1:
        raise ValueError("one_competition_and_one_season_per_memory")
    matches.sort(key=lambda m: (m["kickoff_utc"], m["match_id"]))

    competition_id = next(iter(competitions))
    season = next(iter(seasons))
    league_phase = {}
    for phase in range(1, 7):
        selected = [m for m in matches if m["phase"] == phase]
        n = len(selected)
        home_wins = sum(m["home_goals"] > m["away_goals"] for m in selected)
        draws = sum(m["home_goals"] == m["away_goals"] for m in selected)
        away_wins = sum(m["home_goals"] < m["away_goals"] for m in selected)
        total = sum(m["home_goals"] + m["away_goals"] for m in selected)
        home_goals = sum(m["home_goals"] for m in selected)
        away_goals = sum(m["away_goals"] for m in selected)
        btts = sum(m["home_goals"] > 0 and m["away_goals"] > 0 for m in selected)
        league_phase[str(phase)] = {
            "name": PHASE_NAMES[phase], "matches": n,
            "goals": total, "goals_per_match": _rate(total, n),
            "home_goals_per_match": _rate(home_goals, n),
            "away_goals_per_match": _rate(away_goals, n),
            "home_win_rate": _rate(home_wins, n),
            "draw_rate": _rate(draws, n), "away_win_rate": _rate(away_wins, n),
            "both_teams_scored_rate": _rate(btts, n),
            "sample_status": "observed" if n else "no_observations",
        }
    all_league = {
        "matches": len(matches),
        "goals": sum(m["home_goals"] + m["away_goals"] for m in matches),
        "goals_per_match": _rate(sum(m["home_goals"] + m["away_goals"] for m in matches), len(matches)),
        "home_goals_per_match": _rate(sum(m["home_goals"] for m in matches), len(matches)),
        "away_goals_per_match": _rate(sum(m["away_goals"] for m in matches), len(matches)),
        "home_win_rate": _rate(sum(m["home_goals"] > m["away_goals"] for m in matches), len(matches)),
        "draw_rate": _rate(sum(m["home_goals"] == m["away_goals"] for m in matches), len(matches)),
        "away_win_rate": _rate(sum(m["home_goals"] < m["away_goals"] for m in matches), len(matches)),
        "both_teams_scored_rate": _rate(sum(m["home_goals"] > 0 and m["away_goals"] > 0 for m in matches), len(matches)),
    }

    clubs = defaultdict(list)
    for m in matches:
        hg, ag = m["home_goals"], m["away_goals"]
        hp = 3 if hg > ag else 1 if hg == ag else 0
        ap = 3 if ag > hg else 1 if hg == ag else 0
        clubs[m["home_id"]].append({
            "match_id": m["match_id"], "kickoff_utc": m["kickoff_utc"],
            "phase": m["phase"], "venue": "home", "goals_for": hg,
            "goals_against": ag, "points": hp, "opponent_id": m["away_id"],
        })
        clubs[m["away_id"]].append({
            "match_id": m["match_id"], "kickoff_utc": m["kickoff_utc"],
            "phase": m["phase"], "venue": "away", "goals_for": ag,
            "goals_against": hg, "points": ap, "opponent_id": m["home_id"],
        })

    club_memory = []
    for club_id, played in sorted(clubs.items()):
        played.sort(key=lambda x: (x["kickoff_utc"], x["match_id"]))
        names = {m["home_name"] for m in matches if m["home_id"] == club_id}
        names.update(m["away_name"] for m in matches if m["away_id"] == club_id)
        home = [x for x in played if x["venue"] == "home"]
        away = [x for x in played if x["venue"] == "away"]
        phases = {}
        for phase in range(1, 7):
            phase_rows = [x for x in played if x["phase"] == phase]
            phases[str(phase)] = {"name": PHASE_NAMES[phase], **_summary(phase_rows),
                                  "home": _summary([x for x in phase_rows if x["venue"] == "home"]),
                                  "away": _summary([x for x in phase_rows if x["venue"] == "away"])}
        # Sequential snapshots are retrospective observations, not pre-match features.
        cumulative = []
        points = goals_for = goals_against = 0
        for index, item in enumerate(played, 1):
            points += item["points"]
            goals_for += item["goals_for"]
            goals_against += item["goals_against"]
            cumulative.append({
                "match_id": item["match_id"], "kickoff_utc": item["kickoff_utc"],
                "phase": item["phase"], "matches_played": index,
                "points_per_match": round(points / index, 6),
                "goals_for_per_match": round(goals_for / index, 6),
                "goals_against_per_match": round(goals_against / index, 6),
            })
        club_memory.append({
            "club_id": club_id, "club_name": sorted(names)[0] if names else club_id,
            "season": season, "competition_id": competition_id,
            "season_profile": _summary(played),
            "home_profile": _summary(home), "away_profile": _summary(away),
            "home_away_points_per_match_delta": (
                round(_summary(home)["points_per_match"] - _summary(away)["points_per_match"], 6)
                if home and away else None
            ),
            "phase_profiles": phases,
            "chronological_trajectory": cumulative,
            "interpretation": "descriptive_season_observation_not_causal_or_predictive",
        })

    return {
        "engine": "KTE_SEASON_CHARACTER_ENGINE",
        "engine_version": "1.0.0",
        "status": "EXPERIMENTAL_DESCRIPTIVE_MEMORY_NOT_CERTIFIED",
        "competition_id": competition_id, "competition_kind": "league",
        "season": season, "matches_processed": len(matches),
        "clubs_processed": len(club_memory),
        "championship_memory": {
            "competition_id": competition_id, "season": season,
            "season_profile": all_league, "phase_profiles": league_phase,
        },
        "club_memories": club_memory,
        "coverage": {
            "match_results": "present_in_source_dataset",
            "championship_phases": "derived_from_existing_phase_6_field",
            "club_season_and_phase_trajectories": "built_from_completed_match_scores",
            "mercato": "not_available_in_this_input_not_invented",
            "player_identity_and_individual_contribution": "not_available_as_match_level_identity_not_invented",
            "coach_and_tactical_events": "not_available_in_this_input_not_invented",
            "cross_season_comparison": "pending_structured_2024_25_and_2025_26_club_match_inputs",
        },
        "safety": {
            "over_under_target_used": False, "odds_used": False, "h2h_used": False,
            "friendlies_used": False, "cups_mixed": False, "imputation": False,
            "neon_written": False, "deployment": False,
            "temporal_h3_certification": False,
            "data_interpretation": "User-authorized experimental descriptive use of the existing first-season dataset; this does not independently certify source publication timestamps.",
            "trajectories_are_retrospective": True,
        },
    }
