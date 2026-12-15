#!/usr/bin/env python3
"""Validate the curated 2023/24 datasets. This script does not train models."""
from __future__ import annotations
import argparse, csv, hashlib, io, json, zipfile
from pathlib import Path

EXPECTED = {
    "greece": {"season_id": "362", "rows": 240},
    "italy": {"season_id": "356", "rows": 380},
    "turkey": {"season_id": "2204", "rows": 311},
}
FORBIDDEN = ("h2h", "odds", "cote", "bookmaker", "market")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    report = {"status": "EXPLORATORY_NOT_CERTIFIED", "training_started": False,
              "database_written": False, "odds_used": False, "datasets": {}}
    with zipfile.ZipFile(args.archive) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f"Corrupt ZIP member: {bad}")
        names = set(z.namelist())
        required = {"manifest.json"}
        for lot in EXPECTED:
            required |= {f"{lot}/training_dataset.csv",
                         f"{lot}/training_dataset_summary.json"}
        if names != required:
            raise ValueError(f"Unexpected archive contents. Missing={sorted(required-names)}, extra={sorted(names-required)}")
        manifest = json.loads(z.read("manifest.json"))
        assert manifest["status"] == "EXPLORATORY_NOT_CERTIFIED"
        assert manifest["season"] == "2023-24"
        assert manifest["total_rows_expected"] == 931
        assert manifest["h2h_columns_removed"] is True
        assert manifest["odds_used"] is False
        assert manifest["database_written"] is False
        assert manifest["training_started"] is False
        assert manifest.get("imputation_applied") is False
        assert manifest.get("model_matrix_included") is False
        total = 0
        for lot, cfg in EXPECTED.items():
            csv_bytes = z.read(f"{lot}/training_dataset.csv")
            summary = json.loads(z.read(f"{lot}/training_dataset_summary.json"))
            reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig")))
            fields = reader.fieldnames or []
            bad_fields = [c for c in fields if any(x in c.lower() for x in FORBIDDEN)]
            if bad_fields:
                raise ValueError(f"{lot}: forbidden columns remain: {bad_fields}")
            rows = list(reader)
            if len(rows) != cfg["rows"]:
                raise ValueError(f"{lot}: expected {cfg['rows']} rows, got {len(rows)}")
            if any(r.get("season_id") != cfg["season_id"] for r in rows):
                raise ValueError(f"{lot}: unexpected season_id")
            ids = [r.get("event_id") for r in rows]
            if not all(ids) or len(set(ids)) != len(ids):
                raise ValueError(f"{lot}: missing or duplicate event_id")
            phases = {str(p): sum(1 for r in rows if r.get("phase_6") == str(p))
                      for p in range(1, 7)}
            if any(v == 0 for v in phases.values()):
                raise ValueError(f"{lot}: incomplete six-phase coverage: {phases}")
            classes = {r.get("target_result") for r in rows}
            if classes != {"H", "D", "A"}:
                raise ValueError(f"{lot}: target_result classes incomplete: {classes}")
            if not all(r.get("target_over_2_5") in {"0", "1"} for r in rows):
                raise ValueError(f"{lot}: invalid target_over_2_5 values")
            digest = hashlib.sha256(csv_bytes).hexdigest()
            if digest != summary["csv_sha256"]:
                raise ValueError(f"{lot}: CSV SHA256 mismatch")
            if summary["rows"] != cfg["rows"] or summary["season_id"] != cfg["season_id"]:
                raise ValueError(f"{lot}: summary does not match dataset")
            if summary["h2h_features_present"] is not False or summary["h2h_columns_removed"] is not True:
                raise ValueError(f"{lot}: H2H safety flags invalid")
            if summary["odds_used"] is not False or summary["database_written"] is not False:
                raise ValueError(f"{lot}: safety flags invalid")
            total += len(rows)
            report["datasets"][lot] = {
                "season_id": cfg["season_id"], "rows": len(rows),
                "unique_event_ids": len(set(ids)), "columns": len(fields),
                "phase_counts": phases, "sha256": digest,
                "h2h_columns_present": bad_fields,
                "imputation_applied": summary.get("imputation_applied"),
                "null_counts": summary.get("null_counts", {})
            }
        if total != 931:
            raise ValueError(f"Expected 931 total rows, got {total}")
    report["total_rows"] = total
    report["h2h_used"] = False
    report["odds_used"] = False
    report["database_written"] = False
    report["training_started"] = False
    report["temporal_availability"] = "NOT_CERTIFIED"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
