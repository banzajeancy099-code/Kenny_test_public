"""Shared, deliberately small contracts for Kenny sub-engines."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Any

@dataclass(frozen=True)
class EngineSpec:
    engine_id: str
    name: str
    mission: str
    accepted_inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    status: str
    boundaries: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in ("accepted_inputs", "outputs", "boundaries"):
            data[key] = list(data[key])
        return data

def blocked_report(spec: EngineSpec, reason: str, **details: Any) -> dict[str, Any]:
    """Return a transparent non-result; never fabricate an analysis."""
    return {
        "engine_id": spec.engine_id,
        "engine_status": spec.status,
        "analysis_status": "BLOCKED_NOT_IMPLEMENTED_OR_NOT_CERTIFIED",
        "reason": reason,
        "result": None,
        "details": details,
        "safeguards": {
            "no_odds": True,
            "no_h2h": True,
            "no_friendlies": True,
            "no_imputation": True,
            "no_neon_writes": True,
            "no_production_training": True,
        },
    }
