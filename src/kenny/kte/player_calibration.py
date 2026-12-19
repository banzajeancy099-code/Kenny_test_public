"""Attach experimental comparable-player percentiles to KTE player profiles."""
"""Attach quarantined cohort-calibration scores to individual KPE profiles."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DIMENSION_LABELS = {
    "defense": "Défense",
    "duels": "Duels",
    "passes": "Passes",
    "recoveries": "Récupérations",
    "creation": "Création",
    "finishing": "Finition",
    "security": "Sécurité de balle",
}
GROUP_TO_FAMILY = {"D": "defender", "M": "midfielder", "F": "forward", "G": "goalkeeper"}


def _normalise(value: Any) -> str:
    return str(value or "").strip().casefold()


def _profile_conclusion(dimensions: dict[str, dict[str, Any]]) -> str | None:
    scored = [(key, value["score_0_100"]) for key, value in dimensions.items()
              if isinstance(value.get("score_0_100"), (int, float))]
    if not scored:
        return None
    scored.sort(key=lambda item: (-item[1], item[0]))
    top_key, top_score = scored[0]
    if top_score < 70:
        return "Aucune dimension ne ressort nettement au-dessus du groupe de comparaison."
    top_label = DIMENSION_LABELS.get(top_key, top_key)
    supporting = [(key, score) for key, score in scored[1:] if score >= 75]
    if top_key == "defense" and supporting:
        labels = [DIMENSION_LABELS.get(key, key).lower() for key, _ in supporting[:2]]
        return ("Profil défensif solide, particulièrement performant dans "
                + " et ".join(labels) + ".")
    if supporting:
        labels = [DIMENSION_LABELS.get(key, key).lower() for key, _ in supporting[:2]]
        return (f"Profil à dominante {top_label.lower()}, avec des résultats également élevés en "
                + " et ".join(labels) + ".")
    return f"Profil à dominante {top_label.lower()} dans le groupe de comparaison."


def attach_training_scores(player_report: dict[str, Any], training_report_path: str | Path) -> dict[str, Any]:
    """Join training percentiles to player profiles using stable player IDs and position family."""
    training = json.loads(Path(training_report_path).read_text(encoding="utf-8"))
    dataset = training.get("dataset", {})
    if _normalise(dataset.get("team")) != _normalise(player_report.get("team")):
        raise ValueError("Training/player report team mismatch; refusing score attachment.")
    if _normalise(dataset.get("season")) != _normalise(player_report.get("season")):
        raise ValueError("Training/player report season mismatch; refusing score attachment.")

    trained_players = {str(p.get("player_id")): p for p in training.get("players", [])}
    attached = 0
    for player in player_report.get("players", []):
        source = trained_players.get(str(player.get("player_id")))
        player["performance_dimensions"] = {}
        player["performance_profile_conclusion"] = None
        if source is None:
            player["performance_scoring_status"] = "NO_MATCHING_TRAINING_PLAYER"
            continue
        expected_family = GROUP_TO_FAMILY.get(str(source.get("position_group") or ""))
        if expected_family is None or expected_family != player.get("position_family"):
            player["performance_scoring_status"] = "POSITION_FAMILY_MISMATCH_OR_UNRESOLVED"
            continue

        for key, detail in source.get("dimension_scores", {}).items():
            if key not in DIMENSION_LABELS:
                continue
            score = detail.get("score")
            player["performance_dimensions"][key] = {
                "label": DIMENSION_LABELS[key],
                "score_0_100": score,
                "status": detail.get("status", "UNKNOWN"),
                "metrics_scored": detail.get("metrics_scored", 0),
                "minimum_metrics_required": detail.get("minimum_metrics_required", 2),
                "metrics_evidence": detail.get("metrics", {}),
                "interpretation": "Percentile empirique parmi les joueurs comparables du groupe d'entraînement; pas une note absolue.",
            }
        player["performance_profile_conclusion"] = _profile_conclusion(player["performance_dimensions"])
        scored = [d for d in player["performance_dimensions"].values()
                  if isinstance(d.get("score_0_100"), (int, float))]
        player["performance_scoring_status"] = (
            "EXPERIMENTAL_COHORT_PERCENTILES_ATTACHED" if scored else "INSUFFICIENT_COMPARABLE_METRICS"
        )
        player["performance_reference"] = {
            "position_group": source.get("position_group"),
            "matches": source.get("matches"),
            "minutes": source.get("minutes"),
            "peer_minimum_per_metric": training.get("method", {}).get("minimum_peer_count", 4),
            "calibration_status": training.get("status", "UNKNOWN"),
        }
        attached += bool(scored)

    player_report["collective_calibration"] = {
        "status": "EXPERIMENTAL_COHORT_CALIBRATION_ATTACHED",
        "training_engine": training.get("engine"),
        "training_version": training.get("version"),
        "reference_dataset": dataset,
        "method": training.get("method", {}),
        "players_with_scores_attached": attached,
        "warning": "Scores relatifs à cette cohorte seulement; certification sémantique et validation multi-équipes/saisons encore requises.",
    }
    return player_report
