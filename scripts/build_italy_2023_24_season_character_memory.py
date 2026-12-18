#!/usr/bin/env python3
"""Build the first KTE championship/club descriptive memory from existing data."""
from __future__ import annotations
import argparse, csv, hashlib, json
from pathlib import Path
from kenny.kte.seasonal_character_engine import build_season_character_memory


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--output-dir", required=True, type=Path)
    args = ap.parse_args()
    raw = args.input.read_bytes()
    with args.input.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    memory = build_season_character_memory(rows)
    memory["source"] = {
        "dataset_path": str(args.input),
        "dataset_sha256": hashlib.sha256(raw).hexdigest(),
        "source_rows": len(rows),
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "kte_italy_2023_24_season_character_memory.json").write_text(
        json.dumps(memory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "engine": memory["engine"], "engine_version": memory["engine_version"],
        "status": memory["status"], "competition_id": memory["competition_id"],
        "season": memory["season"], "matches_processed": memory["matches_processed"],
        "clubs_processed": memory["clubs_processed"], "source_sha256": memory["source"]["dataset_sha256"],
        "championship_phase_coverage": {
            phase: item["matches"] for phase, item in memory["championship_memory"]["phase_profiles"].items()
        },
        "club_memory_count": len(memory["club_memories"]),
        "mercato": memory["coverage"]["mercato"],
        "player_identity": memory["coverage"]["player_identity_and_individual_contribution"],
        "cross_season": memory["coverage"]["cross_season_comparison"],
        "over_under_target_used": memory["safety"]["over_under_target_used"],
        "temporal_h3_certification": memory["safety"]["temporal_h3_certification"],
        "neon_written": memory["safety"]["neon_written"],
        "deployment": memory["safety"]["deployment"],
    }
    (args.output_dir / "kte_italy_2023_24_engine_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
