"""KPE facade over the existing descriptive player-evaluation engine."""
from pathlib import Path
from typing import Any
from kenny_player_evaluation.engine import build_report

from ..contracts import EngineSpec

SPEC = EngineSpec(
    engine_id="KPE", name="Kenny Player Evaluation",
    mission="Evaluate individual player performance by specialised position and evidenced tactical role.",
    accepted_inputs=("players.csv", "appearances.csv", "player_match_stats.csv"),
    outputs=("player_profiles", "position_and_role_profiles", "coverage", "data_quality_warnings"),
    status="DESCRIPTIVE_EXPERIMENTAL_NOT_CERTIFIED",
    boundaries=("No certified 0–100 score yet.", "Role metric lists are relevance templates, not trained weights.",
                "Tactical roles require match-level evidence.", "No odds, H2H, friendlies or imputation."),
)

def build_player_report(team: str, season: str, input_dir: str | Path) -> dict[str, Any]:
    """Run KPE and expose a standard envelope consumable by read-only KVE."""
    report = build_report(team=team, season=season, input_dir=input_dir)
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
