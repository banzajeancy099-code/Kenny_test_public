"""Generic KTE player-cohort calibration adapted from KPE's Genoa pilot."""
from __future__ import annotations
import statistics
from typing import Any

GROUP_BY_FAMILY = {"goalkeeper":"G", "defender":"D", "midfielder":"M", "forward":"F"}
GROUP_LABELS = {"G":"goalkeeper", "D":"defender", "M":"midfielder", "F":"forward"}
LOWER_IS_BETTER = {"dispossessed", "possession_lost", "errors_lead_to_goal", "errors_lead_to_shot"}
DIMENSIONS = {
 "G":{"distribution":["passes_completed","passes_completed_pct"],"shot_stopping":["saves","save_pct","goals_conceded","shots_on_target_faced"]},
 "D":{
  "defense":["tackles","tackles_won","interceptions","clearances","blocked_scoring_attempt","outfielder_blocks","errors_lead_to_goal"],
  "duels":["duels_won","ground_duels_won_pct","aerial_duels_won","aerial_duels_won_pct"],
  "passes":["passes_completed","passes_completed_pct"],"recoveries":["ball_recoveries"],
  "creation":["key_passes","assists","xa","big_chances_created","crosses","shot_assists"]},
 "M":{
  "defense":["tackles","tackles_won","interceptions","errors_lead_to_goal"],
  "duels":["duels_won","ground_duels_won_pct","aerial_duels_won","aerial_duels_won_pct"],
  "passes":["passes_completed","passes_completed_pct"],"recoveries":["ball_recoveries"],
  "creation":["key_passes","assists","xa","big_chances_created","crosses","shot_assists"]},
 "F":{
  "duels":["duels_won","ground_duels_won_pct","aerial_duels_won","aerial_duels_won_pct"],
  "recoveries":["ball_recoveries"],"creation":["assists","key_passes","xa","big_chances_created","shot_assists"],
  "finishing":["goals","shots","shots_on_target","xg"]},
}

def _percentile(value: float, peers: list[float], lower: bool) -> float:
    better = sum(v > value for v in peers) if lower else sum(v < value for v in peers)
    equal = sum(v == value for v in peers)
    return 100.0 * (better + 0.5 * equal) / len(peers)

def _feature(player: dict[str, Any], metric: str) -> float | None:
    quality = player.get("metric_quality") or {}
    status = quality.get(metric)
    if isinstance(status, dict):
        if status.get("status") != "USABLE":
            return None
    else:
        # Legacy reports must independently prove adequate coverage before
        # any precomputed per90/rate value can enter a cohort percentile.
        coverage = player.get("data_coverage") or {}
        item = coverage.get(metric)
        if not isinstance(item, dict):
            return None
        if float(item.get("coverage_pct") or 0) < 80.0 or int(item.get("observed_matches") or 0) < 3:
            return None
    per90 = player.get("per90") or {}
    if isinstance(per90.get(metric), (int, float)):
        return float(per90[metric])
    rates = player.get("efficiency_rates") or {}
    if metric in rates and isinstance(rates[metric], (int, float)):
        return float(rates[metric])
    if metric in {"xg","xa","xg_assisted"}:
        totals = player.get("season_observed_totals") or {}
        minutes, value = player.get("total_minutes_observed"), totals.get(metric)
        if isinstance(value,(int,float)) and isinstance(minutes,(int,float)) and minutes > 0:
            return float(value) * 90.0 / float(minutes)
    return None

def _peer_candidates(player: dict[str, Any], records: list[dict[str, Any]], metric: str) -> tuple[list[float], str]:
    """Select the narrowest evidenced cohort meeting the per-metric peer floor."""
    tiers = (
        ("TACTICAL_ROLE", "dominant_tactical_role"),
        ("SPECIALISED_POSITION", "dominant_specialised_position"),
        ("POSITION_FAMILY", "position_group"),
    )
    for tier, field in tiers:
        key = player.get(field)
        if not key or key in {"unclassified", "UNKNOWN"}:
            continue
        peers = [
            other["features"].get(metric) for other in records
            if other["player_id"] != player["player_id"]
            and other.get("eligible_for_cohort")
            and other.get(field) == key
            and other["features"].get(metric) is not None
        ]
        if len(peers) >= player["minimum_peer_count"]:
            return peers, tier
    return [], "INSUFFICIENT_COMPARABLE_PEERS"


def build_cohort_calibration(player_report: dict[str, Any], minimum_peer_count: int = 4) -> dict[str, Any]:
    """Build a training-report payload accepted by attach_training_scores()."""
    if minimum_peer_count < 1:
        raise ValueError("minimum_peer_count_must_be_positive")
    grouped = {code: [] for code in GROUP_LABELS}
    records = []
    for player in player_report.get("players", []):
        family = player.get("position_family")
        group = GROUP_BY_FAMILY.get(family)
        pid = str(player.get("player_id") or "")
        if not pid:
            continue
        record = {
            "player_id":pid, "name":player.get("name",""), "position_group":group or "UNKNOWN",
            "matches":player.get("matches_played_in_input",0), "minutes":player.get("total_minutes_observed",0),
            "dominant_specialised_position":player.get("dominant_specialised_position") or "unclassified",
            "dominant_tactical_role":player.get("dominant_tactical_role") or "unclassified",
            "eligible_for_cohort":bool(group and player.get("total_minutes_observed",0) and player.get("total_minutes_observed",0)>0),
            "minimum_peer_count":minimum_peer_count,
            "features":{m:_feature(player,m) for ds in DIMENSIONS.get(group,{}).values() for m in ds},
        }
        records.append(record)
        if group and record["minutes"] and record["minutes"] > 0:
            grouped[group].append(record)
    results = []
    for player in records:
        group = player["position_group"]
        dimensions = {}
        for dim, metrics in DIMENSIONS.get(group,{}).items():
            details, scores = {}, []
            for metric in metrics:
                value = player["features"].get(metric)
                peers, comparison_level = _peer_candidates(player, records, metric)
                if value is None or len(peers) < minimum_peer_count:
                    continue
                score = _percentile(value, peers, metric in LOWER_IS_BETTER)
                scores.append(score)
                details[metric] = {
                    "per90":round(value,4), "peer_count":len(peers),
                    "percentile":round(score,2), "comparison_level":comparison_level,
                }
            required = 1 if dim == "recoveries" else 2
            score = statistics.mean(scores) if len(scores) >= required else None
            dimensions[dim] = {
                "score":round(score,2) if score is not None else None,
                "metrics_scored":len(scores),"minimum_metrics_required":required,"metrics":details,
                "status":"EXPERIMENTAL_COHORT_REFERENCE_SINGLE_INDICATOR" if dim=="recoveries" and score is not None
                         else "EXPERIMENTAL_COHORT_REFERENCE" if score is not None
                         else "INSUFFICIENT_COMPARABLE_METRICS",
            }
        valid = [d["score"] for d in dimensions.values() if d["score"] is not None]
        results.append({
            "player_id":player["player_id"],"name":player["name"],"position_group":group,
            "matches":player["matches"],"minutes":player["minutes"],"dimension_scores":dimensions,
            "experimental_index":round(statistics.mean(valid),2) if len(valid)>=2 else None,
            "scored_dimensions":len(valid),
            "status":"EXPERIMENTAL_NOT_CERTIFIED" if len(valid)>=2 else "INSUFFICIENT_DATA_OR_COHORT",
        })
    cohorts = {code:{"label":GROUP_LABELS[code],"players":len(members),
                     "minimum_peer_rule":str(minimum_peer_count)+" other players per metric",
                     "dimensions":list(DIMENSIONS[code])} for code,members in grouped.items()}
    cohorts["hierarchy"] = {
        "levels":["TACTICAL_ROLE","SPECIALISED_POSITION","POSITION_FAMILY"],
        "resolved_tactical_roles":len({p["dominant_tactical_role"] for p in records if p["dominant_tactical_role"] != "unclassified"}),
        "resolved_specialised_positions":len({p["dominant_specialised_position"] for p in records if p["dominant_specialised_position"] != "unclassified"}),
        "minimum_other_players_per_metric":minimum_peer_count,
    }
    return {
        "engine":"KTE player cohort calibration","version":"0.3.0",
        "status":"EXPERIMENTAL_QUARANTINED_NOT_CERTIFIED",
        "dataset":{"team":player_report.get("team"),"season":player_report.get("season"),"players":len(records)},
        "method":{
            "type":"hierarchical_leave_one_player_out_empirical_percentile",
            "comparison_hierarchy":["TACTICAL_ROLE","SPECIALISED_POSITION","POSITION_FAMILY"],
            "fallback_rule":"Use the narrowest evidenced cohort with at least minimum_peer_count other players for that metric; otherwise leave the metric unscored.",
            "minimum_peer_count":minimum_peer_count,"minimum_metrics_per_dimension":2,
            "minimum_metric_coverage_pct":80.0,"minimum_metric_observations":3,
            "single_indicator_dimension":"recoveries",
            "unit":"per 90 minutes for counts and rate values for percentages",
            "lower_is_better":sorted(LOWER_IS_BETTER),"null_policy":"null values are omitted; no imputation; features below 80% coverage or 3 observations are excluded",
            "ratings_excluded":["rating","bsd_rating","bsd_rating_breakdown"],
            "limitations":["Descriptive cohort comparison only; no independent supervised target.",
             "Percentiles are relative to the selected comparison cohort, not absolute grades.",
             "Small cohorts and incomplete coverage can make scores unavailable or unstable.",
             "Tactical and specialised cohorts require explicit resolved role evidence; no role is inferred from a broad family code.",
             "Each metric may fall back independently to a broader cohort when its narrow cohort lacks enough valid peers."],
            "odds_used":False,"h2h_used":False,"friendlies_included":False,
            "imputation":False,"neon_writes":False,"production_model":False,
        },
        "cohorts":cohorts,"players":results,
    }
