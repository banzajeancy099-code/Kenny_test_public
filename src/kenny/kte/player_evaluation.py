from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from .player_role_taxonomy import ROLE_METRICS, classify_position, normalize_role, normalize_tactical_role, resolve_dominant_role

VERSION = "0.4.0"
MIN_METRIC_COVERAGE_PCT = 80.0
MIN_METRIC_OBSERVATIONS = 3

# A role is an on-pitch function, not merely the provider's broad position code.
COUNT_METRICS = {
    "goals", "assists", "shots", "shots_on_target", "interceptions", "clearances",
    "successful_dribbles", "progressive_carries", "progressive_passes",
    "line_breaking_passes", "shot_assists", "key_passes", "crosses",
    "aerial_duels_won", "aerial_duels_total", "ground_duels_won",
    "ground_duels_total", "duels_won", "duels_total", "tackles", "tackles_won",
    "blocked_scoring_attempt", "outfielder_blocks", "fouls_committed", "fouls_drawn",
    "yellow_cards", "red_cards", "big_chances_created", "total_contests", "contests_won",
    "ball_recoveries", "dispossessed", "possession_lost", "offsides", "errors_lead_to_goal",
    "passes_completed", "passes_attempted",
    "saves", "goals_conceded", "claims", "sweeper_actions", "shots_on_target_faced",
}
RATE_METRICS = {"xg", "xa", "xg_assisted"}
ALL_METRICS = COUNT_METRICS | RATE_METRICS
PAIR_RATES = {
    "aerial_duels_won_pct": ("aerial_duels_won", "aerial_duels_total"),
    "ground_duels_won_pct": ("ground_duels_won", "ground_duels_total"),
    "passes_completed_pct": ("passes_completed", "passes_attempted"),
    "save_pct": ("saves", "shots_on_target_faced"),
}
BOOLEAN_TRUE = {"1", "true", "yes", "y", "oui"}
BOOLEAN_FALSE = {"0", "false", "no", "n", "non"}


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def number(value: Any) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def parse_bool(value: Any) -> bool | None:
    raw = str(value or "").strip().lower()
    if raw in BOOLEAN_TRUE:
        return True
    if raw in BOOLEAN_FALSE:
        return False
    return None


def ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return round(100.0 * numerator / denominator, 2)


def metric_values(row: dict[str, str]) -> dict[str, float | None]:
    return {key: number(row.get(key)) for key in ALL_METRICS}


def _metric_rates(totals: dict[str, float]) -> dict[str, float | None]:
    return {name: ratio(totals.get(pair[0]), totals.get(pair[1])) for name, pair in PAIR_RATES.items()}


def _stability(values: list[float]) -> dict[str, float | int | None]:
    # Descriptive match-to-match consistency only; this is not test-retest reliability.
    clean = [v for v in values if math.isfinite(v)]
    if len(clean) < 5:
        return {"observations": len(clean), "mean": None, "median": None, "coefficient_of_variation_pct": None,
                "status": "INSUFFICIENT_MATCHES"}
    mean = statistics.mean(clean)
    sd = statistics.pstdev(clean)
    cv = (100.0 * sd / abs(mean)) if mean else None
    return {"observations": len(clean), "mean": round(mean, 3), "median": round(statistics.median(clean), 3),
            "coefficient_of_variation_pct": round(cv, 2) if cv is not None else None,
            "status": "DESCRIPTIVE_CONSISTENCY_ONLY"}


def build_report(team: str, season: str, input_dir: str | Path) -> dict[str, Any]:
    root = Path(input_dir)
    players = read_csv(root / "players.csv")
    appearances = read_csv(root / "appearances.csv")
    stats_rows = read_csv(root / "player_match_stats.csv")
    if not players:
        raise ValueError("players.csv absent/vide : identité joueur non vérifiable.")
    if not appearances:
        raise ValueError("appearances.csv absent/vide : aucune apparition ne peut être évaluée.")

    player_map: dict[str, dict[str, str]] = {}
    duplicate_player_ids: list[str] = []
    for player in players:
        pid = (player.get("player_id") or "").strip()
        if not pid:
            continue
        if pid in player_map:
            duplicate_player_ids.append(pid)
            continue
        player_map[pid] = player

    appearance_map: dict[tuple[str, str], dict[str, str]] = {}
    duplicate_appearances: list[dict[str, str]] = []
    invalid_minutes: list[dict[str, str]] = []
    excluded_non_playing_rows: list[dict[str, str]] = []
    for app in appearances:
        key = ((app.get("player_id") or "").strip(), (app.get("match_id") or "").strip())
        if not all(key):
            invalid_minutes.append({"player_id": key[0], "match_id": key[1], "reason": "MISSING_ID"})
            continue
        if key in appearance_map:
            duplicate_appearances.append({"player_id": key[0], "match_id": key[1]})
            continue
        mins = number(app.get("minutes"))
        if mins is None or mins < 0 or mins > 130:
            invalid_minutes.append({"player_id": key[0], "match_id": key[1], "reason": "INVALID_OR_MISSING_MINUTES"})
        if mins is None or mins <= 0 or mins > 130:
            excluded_non_playing_rows.append({"player_id": key[0], "match_id": key[1], "minutes": str(app.get("minutes") or "")})
            continue
        appearance_map[key] = app

    stats_map: dict[tuple[str, str], dict[str, str]] = {}
    duplicate_stats: list[dict[str, str]] = []
    for stat in stats_rows:
        key = ((stat.get("player_id") or "").strip(), (stat.get("match_id") or "").strip())
        if not all(key):
            continue
        if key in stats_map:
            duplicate_stats.append({"player_id": key[0], "match_id": key[1]})
            continue
        stats_map[key] = stat

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    unknown_players: list[dict[str, str]] = []
    for (pid, mid), app in appearance_map.items():
        if pid not in player_map:
            unknown_players.append({"player_id": pid, "match_id": mid})
            continue
        stat = stats_map.get((pid, mid), {})
        mins = number(app.get("minutes"))
        match_role = normalize_role(app.get("role_override") or app.get("role"))
        match_tactical_role = normalize_tactical_role(app.get("tactical_role"))
        listed_raw = player_map[pid].get("position")
        listed_role = normalize_role(listed_raw)
        listed_classification = classify_position(listed_raw)
        # A player-card position may identify the specialised position, but it
        # must never be promoted to a match-level tactical role.
        role = match_role if match_role != "unclassified" else listed_role
        role_source = (
            "MATCH_LEVEL_SPECIALISED_POSITION_EVIDENCE" if match_role != "unclassified"
            else ("PROVIDER_LISTED_SPECIALISED_POSITION_ONLY" if listed_role != "unclassified" else "NO_SPECIALISED_POSITION_EVIDENCE")
        )
        grouped[pid].append({
            "match_id": mid,
            "date": app.get("date", ""),
            "competition": app.get("competition", ""),
            "opponent": app.get("opponent", ""),
            "minutes": mins,
            "started": parse_bool(app.get("started")),
            "role": role,
            "tactical_role": match_tactical_role,
            "role_source": role_source,
            "position_family": listed_classification["position_family"],
            "specialised_position": listed_role if listed_role != "unclassified" else (role if role != "unclassified" else listed_classification["specialised_position"]),
            "source_url": app.get("source_url", ""),
            "observed_at": app.get("observed_at", ""),
            "context": {
                "team_possession_pct": number(app.get("team_possession_pct")),
                "score_state": app.get("score_state") or None,
                "formation": app.get("formation") or None,
                "home_away": app.get("home_away") or None,
                "opponent_strength_band": app.get("opponent_strength_band") or None,
            },
            "metrics": metric_values(stat),
        })

    output: list[dict[str, Any]] = []
    for pid, player in player_map.items():
        matches = sorted(grouped.get(pid, []), key=lambda row: (row["date"], row["match_id"]))
        valid_minutes = [m["minutes"] for m in matches if m["minutes"] is not None and m["minutes"] > 0]
        total_minutes = round(sum(valid_minutes), 1) if valid_minutes else 0.0
        totals: dict[str, float] = {}
        coverage: dict[str, dict[str, int | float]] = {}
        for metric in sorted(ALL_METRICS):
            observed = [m["metrics"][metric] for m in matches if m["metrics"][metric] is not None]
            if observed:
                totals[metric] = round(sum(observed), 3)
            coverage[metric] = {
                "observed_matches": len(observed),
                "eligible_matches": len(matches),
                "coverage_pct": round(100 * len(observed) / len(matches), 2) if matches else 0.0,
            }

        # Sparse source observations must not masquerade as complete-season rates.
        per90: dict[str, float] = {}
        metric_quality: dict[str, dict[str, Any]] = {}
        for metric in sorted(ALL_METRICS):
            observed_count = int(coverage[metric]["observed_matches"])
            eligible_count = int(coverage[metric]["eligible_matches"])
            coverage_pct = float(coverage[metric]["coverage_pct"])
            enough = observed_count >= MIN_METRIC_OBSERVATIONS and coverage_pct >= MIN_METRIC_COVERAGE_PCT and total_minutes > 0
            metric_quality[metric] = {
                "coverage_pct": coverage_pct, "observed_matches": observed_count,
                "eligible_matches": eligible_count, "minimum_coverage_pct": MIN_METRIC_COVERAGE_PCT,
                "minimum_observations": MIN_METRIC_OBSERVATIONS,
                "status": "USABLE" if enough else "INSUFFICIENT_COVERAGE",
            }
            value = totals.get(metric)
            if enough and value is not None:
                # xG/xA are accumulated match-level values and can be expressed per 90 too.
                per90[metric] = round(value * 90 / total_minutes, 3)

        rates: dict[str, float | None] = {}
        for name, (numerator, denominator) in PAIR_RATES.items():
            pair_matches = [m for m in matches if m["metrics"].get(numerator) is not None
                            and m["metrics"].get(denominator) is not None and m["metrics"][denominator] > 0]
            pair_coverage = 100.0 * len(pair_matches) / len(matches) if matches else 0.0
            if len(pair_matches) >= MIN_METRIC_OBSERVATIONS and pair_coverage >= MIN_METRIC_COVERAGE_PCT:
                n_total = sum(m["metrics"][numerator] for m in pair_matches)
                d_total = sum(m["metrics"][denominator] for m in pair_matches)
                rates[name] = ratio(n_total, d_total)
            else:
                rates[name] = None
            metric_quality[name] = {
                "coverage_pct": round(pair_coverage, 2), "observed_matches": len(pair_matches),
                "eligible_matches": len(matches), "minimum_coverage_pct": MIN_METRIC_COVERAGE_PCT,
                "minimum_observations": MIN_METRIC_OBSERVATIONS,
                "status": "USABLE" if rates[name] is not None else "INSUFFICIENT_COVERAGE",
            }
        role_resolution = resolve_dominant_role(matches)
        match_roles = defaultdict(int)
        for match in matches:
            match_roles[match["role"]] += 1
        dominant_role = role_resolution["dominant_role"]
        # A broad goalkeeper family is sufficient to select the goalkeeper
        # relevance template, but never invents a specialised or tactical role.
        profile_template_key = dominant_role if dominant_role != "unclassified" else (
            "goalkeeper" if role_resolution["position_family"] == "goalkeeper" else "unclassified"
        )
        role_dimensions = ROLE_METRICS.get(profile_template_key, {})
        role_profile = {
            dimension: {
                "metrics": {
                    metric: {
                        "season_total": totals.get(metric),
                        "per90": per90.get(metric),
                        "rate_pct": rates.get(metric),
                        "coverage": coverage.get(metric),
                    } for metric in metrics
                },
                "status": "ROLE_RELEVANCE_TEMPLATE_NOT_VALIDATED_WEIGHTS",
            }
            for dimension, metrics in role_dimensions.items()
        }
        role_metrics = [metric for metrics in role_dimensions.values() for metric in metrics]

        stability: dict[str, Any] = {}
        for metric in role_metrics:
            match_values = []
            for match in matches:
                mins = match["minutes"]
                value = match["metrics"].get(metric)
                if value is None:
                    continue
                if metric in COUNT_METRICS and mins and mins > 0:
                    match_values.append(value * 90 / mins)
                elif metric in RATE_METRICS:
                    match_values.append(value)
            stability[metric] = _stability(match_values)

        role_source_counts = defaultdict(int)
        for match in matches:
            role_source_counts[match["role_source"]] += 1
        output.append({
            "player_id": pid,
            "name": player.get("name", ""),
            "listed_position": player.get("position", ""),
            "dominant_role_group": dominant_role,
            "evaluation_template_role": profile_template_key,
            "evaluation_template_status": "GOALKEEPER_FAMILY_TEMPLATE_ONLY" if profile_template_key == "goalkeeper" and dominant_role == "unclassified" else "SPECIALISED_POSITION_TEMPLATE" if profile_template_key != "unclassified" else "NO_ROLE_TEMPLATE_AVAILABLE",
            "dominant_specialised_position": dominant_role,
            "position_family": role_resolution["position_family"],
            "dominant_role_confidence_pct": role_resolution["dominant_role_confidence_pct"],
            "role_resolution_status": role_resolution["role_resolution_status"],
            "dominant_tactical_role": role_resolution["dominant_tactical_role"],
            "tactical_role_confidence_pct": role_resolution["tactical_role_confidence_pct"],
            "tactical_role_resolution_status": role_resolution["tactical_role_resolution_status"],
            "tactical_role_minutes_distribution": role_resolution["tactical_role_minutes"],
            "role_resolution_threshold_pct": role_resolution["threshold_pct"],
            "role_minutes_distribution": role_resolution["role_minutes"],
            "family_minutes_distribution": role_resolution["family_minutes"],
            "role_distribution_by_match": dict(match_roles),
            "role_source_counts": dict(role_source_counts),
            "matches_played_in_input": len(matches),
            "starts": sum(m["started"] is True for m in matches),
            "starts_known": sum(m["started"] is not None for m in matches),
            "total_minutes_observed": total_minutes,
            "per_match": matches,
            "season_observed_totals": totals,
            "per90": per90,
            "efficiency_rates": rates,
            "role_profile": role_profile,
            "match_to_match_consistency": stability,
            "data_coverage": coverage,
            "metric_quality": metric_quality,
            "evaluation_status": "ROLE_REVIEW_REQUIRED" if dominant_role == "unclassified" else "DESCRIPTIVE_ROLE_PROFILE_ONLY",
        })

    quality_blockers = bool(duplicate_player_ids or duplicate_appearances or duplicate_stats or invalid_minutes or unknown_players)
    return {
        "engine": "KPE",
        "version": VERSION,
        "team": team,
        "season": season,
        "status": "DATA_QUALITY_REVIEW_REQUIRED" if quality_blockers else "DESCRIPTIVE_ONLY_NOT_CERTIFIED",
        "players": output,
        "quality": {
            "players_loaded": len(player_map),
            "appearances_loaded": len(appearances),
            "stats_rows_loaded": len(stats_rows),
            "duplicate_player_ids": sorted(set(duplicate_player_ids)),
            "duplicate_player_match_pairs": duplicate_appearances,
            "duplicate_stat_player_match_pairs": duplicate_stats,
            "invalid_or_missing_minutes": invalid_minutes,
            "excluded_non_playing_or_invalid_rows": excluded_non_playing_rows,
            "appearances_for_unknown_players": unknown_players,
            "stats_without_appearance": [
                {"player_id": pid, "match_id": mid}
                for pid, mid in stats_map if (pid, mid) not in appearance_map
            ],
            "team_ids_in_appearances": sorted({(a.get("team_id") or "").strip() for a in appearances if (a.get("team_id") or "").strip()}),
            "integrity": {
                "odds_used": False,
                "h2h_used": False,
                "friendlies_included": False,
                "missing_metrics_converted_to_zero": False,
                "database_writes": False,
                "model_training": False,
            },
            "limitations": [
                "Les statistiques absentes restent null et leur couverture est affichée.",
                "Les indicateurs per90 et taux d’efficacité exigent 80 % de couverture et au moins 3 observations.",
                "Les codes G/D/M/F ne sont jamais convertis en rôles tactiques.",
                "Le poste spécialisé et le rôle tactique sont résolus séparément par minutes jouées (seuil expérimental 60 %).",
                "Un poste indiqué sur la fiche joueur ne suffit pas à certifier un rôle tactique de match.",
                "Les priorités métriques par rôle sont des gabarits descriptifs, pas des poids validés ni un score.",
                "Les rôles par match nécessitent une preuve de composition ou une validation vidéo/documentaire.",
                "La stabilité affichée est une régularité descriptive, pas une fiabilité statistique test-retest.",
                "Aucun score global, classement inter-postes ou percentile n'est calculé sans population de référence comparable.",
                "Le contexte n'est exploité que lorsqu'il est explicitement fourni et traçable.",
                "Aucune écriture Neon, aucun entraînement KTE et aucun déploiement.",
            ],
        },
    }


def write_report(report: dict[str, Any], output_dir: str | Path) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "player_evaluation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (out / "player_match_minutes.csv").open("w", encoding="utf-8", newline="") as handle:
        fields = ["player_id", "player_name", "date", "competition", "match_id", "opponent",
                  "minutes", "started", "role", "role_source", "team_possession_pct",
                  "score_state", "formation", "home_away", "source_url", "observed_at"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for player in report["players"]:
            for match in player["per_match"]:
                context = match["context"]
                writer.writerow({
                    "player_id": player["player_id"], "player_name": player["name"],
                    "date": match["date"], "competition": match["competition"],
                    "match_id": match["match_id"], "opponent": match["opponent"],
                    "minutes": match["minutes"], "started": match["started"],
                    "role": match["role"], "role_source": match["role_source"],
                    "team_possession_pct": context["team_possession_pct"],
                    "score_state": context["score_state"], "formation": context["formation"],
                    "home_away": context["home_away"], "source_url": match["source_url"],
                    "observed_at": match["observed_at"],
                })
