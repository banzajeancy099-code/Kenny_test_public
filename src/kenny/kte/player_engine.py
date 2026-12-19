"""KTE facade for individual player evaluation and optional cohort calibration."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from .player_evaluation import build_report, write_report
from .player_calibration import attach_training_scores
from .player_cohort_calibration import build_cohort_calibration


def build_player_report(
    team: str,
    season: str,
    input_dir: str | Path,
    training_report_path: str | Path | None = None,
    build_cohort_scores: bool = False,
) -> dict[str, Any]:
    """Build player profiles; optionally build or attach experimental cohort percentiles."""
    if build_cohort_scores and training_report_path is not None:
        raise ValueError("provide_training_report_or_build_cohort_scores_not_both")
    report = build_report(team=team, season=season, input_dir=input_dir)
    if build_cohort_scores:
        calibration = build_cohort_calibration(report)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cohort_calibration.json"
            path.write_text(json.dumps(calibration, ensure_ascii=False), encoding="utf-8")
            report = attach_training_scores(report, path)
    elif training_report_path is not None:
        report = attach_training_scores(report, training_report_path)
    integrity = report.get("quality", {}).get("integrity", {})
    return {
        "engine_id": "KTE_PLAYER_EVALUATION",
        "engine_status": "EXPERIMENTAL_DESCRIPTIVE_PLAYER_ENGINE",
        "analysis_status": report.get("status", "UNKNOWN"),
        "result": report,
        "safeguards": {
            "no_odds": integrity.get("odds_used") is False,
            "no_h2h": integrity.get("h2h_used") is False,
            "no_friendlies": integrity.get("friendlies_included") is False,
            "no_imputation": integrity.get("missing_metrics_converted_to_zero") is False,
            "no_neon_writes": integrity.get("database_writes") is False,
            "no_model_training": integrity.get("model_training") is False,
        },
    }
