"""KAE contract and input gate for current/daily match analysis."""
from typing import Any
from ..contracts import EngineSpec, blocked_report

SPEC = EngineSpec(
    engine_id="KAE", name="Kenny Analysis Engine",
    mission="Analyse an upcoming/live/recent match using current, time-stamped information.",
    accepted_inputs=("fixture", "current_team_context", "availability", "lineups_when_confirmed", "timestamped_updates"),
    outputs=("match_context", "scenario_analysis", "uncertainty", "source_timestamps"),
    status="ARCHITECTURE_SCAFFOLD_NOT_OPERATIONAL",
    boundaries=("Daily/current analysis only; not the KTE historical training pipeline.",
                "Separate confirmed facts from estimates.", "No odds/cotes as inputs or outputs."),
)

def inspect_match_context(context: Any) -> dict[str, Any]:
    if not isinstance(context, dict):
        return blocked_report(SPEC, "Expected a structured match-context dictionary.")
    required = {"fixture_id", "kickoff_utc", "as_of_utc"}
    missing = sorted(required - set(context))
    if missing:
        return blocked_report(SPEC, "Match context lacks required time/identity fields.", missing_fields=missing)
    return blocked_report(SPEC, "KAE source integration and scenario engine are not implemented.",
                          fixture_id=context["fixture_id"], as_of_utc=context["as_of_utc"])
