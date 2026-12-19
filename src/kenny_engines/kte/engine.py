"""KTE contract and safe readiness gate for team-behaviour datasets."""
from typing import Any
from ..contracts import EngineSpec, blocked_report

SPEC = EngineSpec(
    engine_id="KTE", name="Kenny Team Engine",
    mission="Learn each team's collective behaviour by competition, season stage and match context.",
    accepted_inputs=("chronological_team_matches", "pre_kickoff_features", "season_stage", "competition_id"),
    outputs=("team_behaviour_profiles", "stage_profiles", "evidence_trace", "temporal_validation"),
    status="ARCHITECTURE_SCAFFOLD_NOT_TRAINED",
    boundaries=("Independent model/profile per championship.", "Historical features must be known before kickoff.",
                "Training seasons and current-season catch-up remain separate.", "No odds, H2H or friendlies."),
)

def inspect_team_dataset(dataset: Any) -> dict[str, Any]:
    """Reject unknown/unstructured inputs instead of pretending to learn."""
    if not isinstance(dataset, dict):
        return blocked_report(SPEC, "Expected a structured dataset dictionary.")
    required = {"competition_id", "season", "matches"}
    missing = sorted(required - set(dataset))
    if missing:
        return blocked_report(SPEC, "Required dataset metadata is missing.", missing_fields=missing)
    if not isinstance(dataset["matches"], list) or not dataset["matches"]:
        return blocked_report(SPEC, "No match rows supplied.")
    return blocked_report(SPEC, "KTE training pipeline and temporal feature certification are not implemented.",
                          observed_match_rows=len(dataset["matches"]),
                          competition_id=dataset["competition_id"], season=dataset["season"])
