from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

VERSION = "0.2.0"

# A role is an on-pitch function, not merely the provider's broad position code.
ROLE_ALIASES = {
    "goalkeeper": {"goalkeeper", "keeper", "gk", "gardien"},
    "centre_back": {"centre-back", "center-back", "cb", "dc", "défenseur central", "central defender"},
    "left_centre_back": {"left centre-back", "left center-back", "lcb", "défenseur central gauche"},
    "right_centre_back": {"right centre-back", "right center-back", "rcb", "défenseur central droit"},
    "full_back": {"full-back", "fullback", "right-back", "left-back", "rb", "lb", "latéral"},
    "wing_back": {"wing-back", "right wing-back", "left wing-back", "rwb", "lwb", "piston"},
    "defensive_midfielder": {"defensive midfielder", "dm", "mdf", "milieu défensif", "holding midfielder", "sentinelle"},
    "central_midfielder": {"central midfielder", "cm", "milieu relayeur", "box-to-box", "relayeur"},
    "attacking_midfielder": {"attacking midfielder", "am", "cam", "moc", "milieu offensif", "number 10"},
    "winger": {"winger", "lw", "rw", "ailier", "wide forward"},
    "second_striker": {"second striker", "ss", "support striker", "second attaquant"},
    "striker": {"striker", "centre-forward", "center-forward", "cf", "st", "avant-centre", "forward"},
}

ROLE_METRICS = {
    "goalkeeper": ["saves", "goals_conceded", "save_pct", "claims", "sweeper_actions", "passes_completed_pct"],
    "centre_back": ["aerial_duels_won_pct", "ground_duels_won_pct", "interceptions", "clearances", "passes_completed_pct", "progressive_passes"],
    "left_centre_back": ["aerial_duels_won_pct", "ground_duels_won_pct", "interceptions", "clearances", "passes_completed_pct", "progressive_passes"],
    "right_centre_back": ["aerial_duels_won_pct", "ground_duels_won_pct", "interceptions", "clearances", "passes_completed_pct", "progressive_passes"],
    "full_back": ["ground_duels_won_pct", "successful_dribbles", "progressive_carries", "crosses", "shot_assists", "interceptions"],
    "wing_back": ["ground_duels_won_pct", "successful_dribbles", "progressive_carries", "crosses", "shot_assists", "interceptions"],
    "defensive_midfielder": ["interceptions", "ground_duels_won_pct", "passes_completed_pct", "progressive_passes", "line_breaking_passes"],
    "central_midfielder": ["progressive_passes", "line_breaking_passes", "passes_completed_pct", "progressive_carries", "shot_assists", "ground_duels_won_pct"],
    "attacking_midfielder": ["shot_assists", "xg_assisted", "successful_dribbles", "progressive_passes", "line_breaking_passes", "key_passes"],
    "winger": ["successful_dribbles", "progressive_carries", "shot_assists", "shots", "xg", "crosses"],
    "second_striker": ["shots", "xg", "goals", "shot_assists", "successful_dribbles", "key_passes"],
    "striker": ["goals", "shots", "xg", "aerial_duels_won_pct", "shot_assists", "key_passes"],
}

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


def normalize_role(value: str | None) -> str:
    raw = " ".join((value or "").strip().lower().replace("_", " ").split())
    for role, aliases in ROLE_ALIASES.items():
        if raw == role.replace("_", " ") or raw in aliases:
            return role
    return "unclassified"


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
        match_role = normalize_role(app.get("role") or app.get("role_override") or app.get("tactical_role"))
        listed_role = normalize_role(player_map[pid].get("position"))
        role = match_role if match_role != "unclassified" else listed_role
        role_source = "MATCH_LEVEL_ROLE" if match_role != "unclassified" else (
            "PROVIDER_LISTED_POSITION_NOT_TACTICAL" if listed_role != "unclassified" else "UNCLASSIFIED"
        )
        grouped[pid].append({
            "match_id": mid,
            "date": app.get("date", ""),
            "competition": app.get("competition", ""),
            "opponent": app.get("opponent", ""),
            "minutes": mins,
            "started": parse_bool(app.get("started")),
            "role": role,
            "role_source": role_source,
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

        rates = _metric_rates(totals)
        per90 = {
            metric: round(value * 90 / total_minutes, 3)
            for metric, value in totals.items()
            if metric in COUNT_METRICS and total_minutes > 0
        }
        match_roles = defaultdict(int)
        for match in matches:
            match_roles[match["role"]] += 1
        dominant_role = max(match_roles, key=match_roles.get) if match_roles else "unclassified"
        role_metrics = ROLE_METRICS.get(dominant_role, [])
        role_profile = {
            metric: {
                "season_total": totals.get(metric),
                "per90": per90.get(metric),
                "rate_pct": rates.get(metric),
                "coverage": coverage.get(metric),
            }
            for metric in role_metrics
        }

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
            "evaluation_status": "ROLE_REVIEW_REQUIRED" if dominant_role == "unclassified" or role_source_counts.get("PROVIDER_LISTED_POSITION_NOT_TACTICAL", 0) else "DESCRIPTIVE_ROLE_PROFILE_ONLY",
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
                "Le poste fourni par le fournisseur n'est pas assimilé à un rôle tactique confirmé.",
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
