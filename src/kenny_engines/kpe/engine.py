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
    """Run the existing KPE descriptive report; no model fitting or persistence."""
    return build_report(team=team, season=season, input_dir=input_dir)
