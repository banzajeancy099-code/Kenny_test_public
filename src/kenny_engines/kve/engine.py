"""KVE — non-mutating structural audit of sub-engine reports."""
from typing import Any
from ..contracts import EngineSpec

SPEC = EngineSpec(
    engine_id="KVE", name="Kenny Verification Engine",
    mission="Verify data quality, provenance, temporal integrity, model validation and engine safeguards.",
    accepted_inputs=("engine_reports", "dataset_audits", "model_validation_reports", "provenance"),
    outputs=("verification_status", "blocking_findings", "coverage_summary", "audit_trace"),
    status="BASIC_REPORT_AUDIT_IMPLEMENTED_NOT_CERTIFIED",
    boundaries=("Read-only: never repairs or overwrites source data.",
                "A successful pipeline run is not semantic certification.",
                "A model cannot pass without independent validation evidence."),
)

REQUIRED_SAFEGUARDS = ("no_odds", "no_h2h", "no_friendlies", "no_imputation", "no_neon_writes", "no_production_training")

def audit_engine_reports(reports: Any) -> dict[str, Any]:
    if not isinstance(reports, list):
        raise TypeError("reports must be a list of engine report dictionaries")
    findings: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, report in enumerate(reports):
        if not isinstance(report, dict):
            findings.append({"index": index, "severity": "BLOCKER", "code": "REPORT_NOT_OBJECT"})
            continue
        engine_id = report.get("engine_id")
        if not engine_id:
            findings.append({"index": index, "severity": "BLOCKER", "code": "MISSING_ENGINE_ID"})
        elif engine_id in seen:
            findings.append({"index": index, "severity": "BLOCKER", "code": "DUPLICATE_ENGINE_ID", "engine_id": engine_id})
        else:
            seen.add(engine_id)
        safeguards = report.get("safeguards")
        if not isinstance(safeguards, dict):
            findings.append({"index": index, "severity": "BLOCKER", "code": "MISSING_SAFEGUARDS"})
            continue
        for key in REQUIRED_SAFEGUARDS:
            if safeguards.get(key) is not True:
                findings.append({"index": index, "severity": "BLOCKER", "code": "SAFEGUARD_NOT_CONFIRMED",
                                 "engine_id": engine_id, "safeguard": key})
    return {
        "engine_id": "KVE",
        "audit_status": "PASS_STRUCTURAL_ONLY" if not findings else "BLOCKED",
        "reports_audited": len(reports),
        "engine_ids_seen": sorted(seen),
        "blocking_findings": findings,
        "scope": "Structural safeguard audit only; not semantic data certification or model validation.",
        "read_only": True,
    }
