#!/usr/bin/env python3
"""Exécute l'audit temporel historique KTE sans modifier les données sources."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from kenny.kte.historical_data_audit import audit_historical_data, load_audit_inputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", type=Path, required=True, help="CSV des matchs avec event_id, competition_id/league, season_id, kickoff_utc")
    parser.add_argument("--evidence", type=Path, required=True, help="JSON contenant la liste evidence")
    parser.add_argument("--features", nargs="*", default=[], help="Noms des variables attendues, pour détecter les preuves manquantes")
    parser.add_argument("--cutoff-hours", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    matches, evidence = load_audit_inputs(args.matches, args.evidence)
    registry = json.loads(args.evidence.read_text(encoding="utf-8"))
    if registry.get("schema_version") != 1:
        raise ValueError("unsupported_evidence_registry_schema_version")
    expected_features = args.features or registry.get("expected_features", [])
    report = audit_historical_data(
        matches, evidence, cutoff_hours=args.cutoff_hours,
        expected_features=expected_features,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "findings_detail"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
