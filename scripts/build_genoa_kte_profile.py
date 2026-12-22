"""Build an exploratory Genoa KTE profile from committed fixtures and Bzzoiro archive."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kte.genoa_adapter import build_genoa_2023_24_rows, build_verified_kickoff_map
from kte.identity import KTEScope
from kte.progressive_engine import KTEProgressiveEngine


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    root = ROOT
    match_log = read_csv(root / "data/research/genoa_2023_24_serie_a_match_log.csv")
    schedule = read_csv(root / "data/research/genoa_2023_24_kickoff_schedule.csv")
    with (args.artifact_dir / "bzzoiro_lineups_raw.json").open(encoding="utf-8") as handle:
        lineups = json.load(handle)
    player_rows = read_csv(args.artifact_dir / "player_match_metrics.csv")

    kickoff_map = build_verified_kickoff_map(lineups, schedule)
    team_rows = build_genoa_2023_24_rows(
        match_log, lineups, player_rows, kickoff_map
    )
    scope = KTEScope(
        "IT1", "Italy Serie A", "SERIE_A", "league",
        "2023-24", "2023/24", "59", "Genoa", "bzzoiro"
    )
    engine = KTEProgressiveEngine()
    prepared = engine.prepare_team_batch(team_rows, scope)
    analysis = engine.analyze_team_profile(scope)

    total_player_rows = sum(row["kpe_player_match_row_count"] for row in team_rows)
    if len(team_rows) != 38 or total_player_rows != 858:
        raise RuntimeError(
            f"unexpected_archive_coverage:matches={len(team_rows)}:player_rows={total_player_rows}"
        )
    report = {
        "status": "EXPLORATORY_PROFILE_PREPARED",
        "club": "Genoa",
        "championship": "Italy Serie A",
        "season": "2023/24",
        "matches_joined": len(team_rows),
        "first_kickoff_utc": team_rows[0]["kickoff_utc"],
        "last_kickoff_utc": team_rows[-1]["kickoff_utc"],
        "bzzoiro_event_ids": [row["event_id"] for row in team_rows],
        "player_match_rows_preserved": total_player_rows,
        "matches_with_explicit_formation": sum(bool(row["formation"]) for row in team_rows),
        "formation_sequence": [
            {"event_id": row["event_id"], "kickoff_utc": row["kickoff_utc"],
             "formation": row["formation"]}
            for row in team_rows
        ],
        "profile_update": prepared["profile_update"],
        "profile_summary": prepared["profile_summary"],
        "analysis": analysis,
        "kpe_policy": {
            "player_rows_preserved_as_evidence": True,
            "aggregate_kpe_metrics_attached": False,
            "pre_kickoff_t_minus_3h_publication_proof_available": False,
            "kpe_used_as_training_features": False,
            "missing_values_policy": "null_preserved_never_zero_filled",
        },
        "training_started": False,
        "model_fitted": False,
        "validation_or_certification_performed": False,
        "neon_written": False,
        "deployment": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "matches_joined": report["matches_joined"],
        "player_match_rows_preserved": total_player_rows,
        "formations": report["matches_with_explicit_formation"],
        "points": report["profile_summary"]["points"],
        "goals_for": report["profile_summary"]["goals_for"],
        "goals_against": report["profile_summary"]["goals_against"],
        "training_started": False,
        "neon_written": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
