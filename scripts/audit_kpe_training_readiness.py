#!/usr/bin/env python3
"""Audit whether the archived KPE cohort is ready for defensible supervised training.

This is a readiness gate only. It deliberately does not fit a model or manufacture
labels from provider ratings. Provider ratings are reported as possible benchmarks,
not accepted as independent ground truth.
"""
from __future__ import annotations
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path

REQUIRED = ("player_id", "event_id", "date", "minutes", "position_code")
CANDIDATE_LABELS = ("rating", "bsd_rating")
FEATURES = (
    "goals", "assists", "xg", "xa", "xgot", "shots", "shots_on_target",
    "passes_total", "passes_completed", "key_passes", "tackles", "tackles_won",
    "interceptions", "clearances", "blocked_scoring_attempt", "outfielder_blocks",
    "ball_recoveries", "duels_won", "duels_lost", "aerial_duels_won",
    "aerial_duels_lost", "dispossessed", "possession_lost",
    "errors_lead_to_goal", "errors_lead_to_shot",
)

def numeric(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with Path(args.input).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit("Empty normalized dataset")
    columns = set(rows[0])
    missing = [field for field in REQUIRED if field not in columns]
    if missing:
        raise SystemExit(f"Missing required columns: {missing}")

    positive = [r for r in rows if (numeric(r.get("minutes")) or 0) > 0]
    players = defaultdict(list)
    for row in positive:
        players[str(row["player_id"])].append(row)
    position_minutes = defaultdict(lambda: defaultdict(float))
    for row in positive:
        pos = (row.get("position_code") or "UNKNOWN").upper()
        position_minutes[str(row["player_id"])][pos] += numeric(row.get("minutes")) or 0
    resolved = {}
    ambiguous = []
    for pid, groups in position_minutes.items():
        ordered = sorted(groups.items(), key=lambda item: (-item[1], item[0]))
        total = sum(groups.values())
        if ordered and (len(ordered) == 1 or ordered[0][1] > ordered[1][1]) and total and ordered[0][1] / total >= .60:
            resolved[pid] = ordered[0][0]
        else:
            ambiguous.append(pid)

    coverage = {}
    for field in (*CANDIDATE_LABELS, *FEATURES):
        observed = sum(numeric(r.get(field)) is not None for r in positive)
        coverage[field] = {
            "observed_positive_minute_rows": observed,
            "eligible_positive_minute_rows": len(positive),
            "coverage_pct": round(100 * observed / len(positive), 2) if positive else 0.0,
            "distinct_players_with_value": len({str(r["player_id"]) for r in positive if numeric(r.get(field)) is not None}),
        }

    candidate_summary = {}
    for label in CANDIDATE_LABELS:
        vals = [numeric(r.get(label)) for r in positive]
        vals = [v for v in vals if v is not None]
        candidate_summary[label] = {
            **coverage[label],
            "status": "PROVIDER_BENCHMARK_ONLY_NOT_APPROVED_GROUND_TRUTH",
            "warning": "Using this value as the target would train Kenny to reproduce the provider's rating, not independently measure player performance."
        }

    # This archive has one team and one season; no verified tactical-role labels,
    # independently adjudicated performance outcomes, or chronological holdout.
    unique_dates = sorted({r.get("date", "") for r in positive if r.get("date")})
    reasons = [
        "No independently adjudicated target/ground-truth label is present in the archive.",
        "rating and bsd_rating are provider-generated benchmarks; neither is approved as an independent target.",
        "Provider position_code is only G/D/M/F and is not a verified tactical role.",
        "The sample covers one team and one season; it cannot support league-wide role calibration.",
        "A chronological train/validation/test split cannot be meaningfully evaluated with this single-team cohort and current target state.",
        "Provider event-attribution rules and historical rating/xG/xA model provenance remain uncertified."
    ]
    report = {
        "engine": "KPE supervised-training readiness audit",
        "version": "0.1.0",
        "status": "BLOCKED_NO_DEFENSIBLE_SUPERVISED_TARGET",
        "training_executed": False,
        "dataset": {
            "rows": len(rows),
            "positive_minute_rows": len(positive),
            "zero_or_nonpositive_minute_rows": len(rows) - len(positive),
            "distinct_players_total": len({str(r["player_id"]) for r in rows}),
            "distinct_players_with_positive_minutes": len(players),
            "distinct_matches": len({str(r["event_id"]) for r in rows}),
            "date_range": [unique_dates[0], unique_dates[-1]] if unique_dates else None,
            "broad_position_counts": dict(sorted((pos, sum(1 for pid, p in resolved.items() if p == pos)) for pos in {p for p in resolved.values()})),
            "ambiguous_or_unresolved_position_players": len(ambiguous),
        },
        "candidate_provider_benchmarks": candidate_summary,
        "feature_coverage": {field: coverage[field] for field in FEATURES if field in coverage},
        "blocking_reasons": reasons,
        "requirements_before_supervised_training": [
            "Obtain an independently defined target that is not derived from the same predictor statistics.",
            "Document target semantics, adjudication protocol, provider/model version and historical availability.",
            "Acquire multiple teams and seasons with sufficient examples per verified tactical role.",
            "Certify match-level source semantics and preserve nulls without imputation.",
            "Use strictly chronological train/validation/test partitions and report calibration plus role-specific errors.",
            "Keep provider ratings as external benchmarks unless a separately approved target study explicitly changes that decision."
        ],
        "integrity": {
            "odds_used": False, "h2h_used": False, "friendlies_included": False,
            "imputation": False, "api_calls": False, "neon_writes": False,
            "model_fit": False, "production_model": False
        }
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "kpe_training_readiness.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "status": report["status"],
        "rows": len(rows),
        "positive_minute_rows": len(positive),
        "players": len(players),
        "matches": report["dataset"]["distinct_matches"],
        "rating_coverage": candidate_summary["rating"]["coverage_pct"],
        "bsd_rating_coverage": candidate_summary["bsd_rating"]["coverage_pct"],
        "training_executed": False,
        "report": "kpe_training_readiness.json"
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
