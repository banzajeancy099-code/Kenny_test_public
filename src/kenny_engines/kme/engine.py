"""KME contract and evidence gate for transfers and post-move adaptation."""
from typing import Any
from ..contracts import EngineSpec, blocked_report

SPEC = EngineSpec(
    engine_id="KME", name="Kenny Market Engine",
    mission="Analyse arrivals/departures, player impact after a move and collective team evolution.",
    accepted_inputs=("transfer_event", "player_before_move", "player_after_move", "team_before_after", "observation_windows"),
    outputs=("transfer_timeline", "player_adaptation", "team_effect", "evidence_confidence"),
    status="ARCHITECTURE_SCAFFOLD_NOT_OPERATIONAL",
    boundaries=("A transfer alone does not prove player quality or impact.",
                "Separate mercato event, player adaptation and team evolution.",
                "Require post-transfer observations; distinguish correlation from causation."),
)

def inspect_transfer_case(case: Any) -> dict[str, Any]:
    if not isinstance(case, dict):
        return blocked_report(SPEC, "Expected a structured transfer-case dictionary.")
    required = {"player_id", "from_club", "to_club", "transfer_date"}
    missing = sorted(required - set(case))
    if missing:
        return blocked_report(SPEC, "Transfer case lacks required identity/timeline fields.", missing_fields=missing)
    return blocked_report(SPEC, "KME observation and adaptation pipeline are not implemented.",
                          player_id=case["player_id"], from_club=case["from_club"],
                          to_club=case["to_club"], transfer_date=case["transfer_date"])
