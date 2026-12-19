"""KPE facade joining individual evaluation to the existing cohort-learning output."""
from pathlib import Path
from typing import Any
from kenny_player_evaluation.engine import build_report
from kenny_player_evaluation.training_integration import attach_training_scores

from ..contracts import EngineSpec

SPEC = EngineSpec(
    engine_id="KPE", name="Kenny Player Evaluation",
    mission="Evaluate individual player performance and calibrate dimensions against comparable-player cohort evidence.",
    accepted_inputs=("players.csv", "appearances.csv", "player_match_stats.csv", "optional:kpe_experimental_training_report.json"),
    outputs=("player_profiles", "position_and_role_profiles", "performance_dimensions_0_100", "coverage", "data_quality_warnings"),
    status="EXPERIMENTAL_COHORT_CALIBRATION_NOT_CERTIFIED",
    boundaries=("0–100 values are within-cohort empirical percentiles, not absolute grades.",
                "The current reference cohort is limited to the training dataset and broad positions.",
                "Tactical-role-specific scoring awaits validated match-level tactical-role labels.",
                "No odds, H2H, friendlies, imputation, Neon writes or production training."),
)

def build_player_report(
    team: str, season: str, input_dir: str | Path,
    training_report_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run player evaluation, then optionally attach the existing cohort calibration."""
    report = build_report(team=team, season=season, input_dir=input_dir)
    if training_report_path is not None:
        report = attach_training_scores(report, training_report_path)
    integrity = report.get("quality", {}).get("integrity", {})
    return {
        "engine_id": "KPE",
        "engine_status": SPEC.status,
        "analysis_status": report.get("status", "UNKNOWN"),
        "result": report,
        "safeguards": {
            "no_odds": integrity.get("odds_used") is False,
            "no_h2h": integrity.get("h2h_used") is False,
            "no_friendlies": integrity.get("friendlies_included") is False,
            "no_imputation": integrity.get("missing_metrics_converted_to_zero") is False,
            "no_neon_writes": integrity.get("database_writes") is False,
            "no_production_training": integrity.get("model_training") is False,
        },
    }
