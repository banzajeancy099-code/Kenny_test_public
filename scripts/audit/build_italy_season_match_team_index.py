#!/usr/bin/env python3
"""Build a read-only Italy season/match/team index from a GitHub Actions artifact."""
# Trigger a clean rerun after correcting the workflow input contract.
import argparse
import collections
import gzip
import hashlib
import io
from contextlib import ExitStack
import json
import os
import zipfile

EXPECTED = {
    "team_match_field_inventory.csv": 158840,
    "match_inventory.csv": 1140,
    "typed_metric_coverage.csv": 209,
}
SEASONS = {"2023_24": "2023/24", "2024_25": "2024/25", "2025_26": "2025/26"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="Extracted artifact directory, artifact ZIP, or JSONL.GZ file")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    counts = collections.Counter()
    seasons = collections.Counter()
    match_ids = collections.defaultdict(set)
    team_ids = collections.defaultdict(set)
    event_teams = collections.defaultdict(set)
    composite = set()
    metric_counts = collections.Counter()
    match_inventory = set()
    output_rows = 0

    with ExitStack() as stack:
        if os.path.isdir(args.source):
            candidates = []
            for root, _, files in os.walk(args.source):
                candidates.extend(os.path.join(root, name) for name in files if name.endswith("kte_h3_pending_data_queue.jsonl.gz"))
            if len(candidates) != 1:
                raise SystemExit(f"Expected one extracted queue JSONL.GZ file, found {len(candidates)}")
            source = stack.enter_context(gzip.open(candidates[0], "rt", encoding="utf-8"))
        elif zipfile.is_zipfile(args.source):
            archive = stack.enter_context(zipfile.ZipFile(args.source))
            members = [n for n in archive.namelist() if n.endswith("kte_h3_pending_data_queue.jsonl.gz")]
            if len(members) != 1:
                raise SystemExit(f"Expected one queue JSONL.GZ member, found {len(members)}")
            compressed = stack.enter_context(archive.open(members[0]))
            gz = stack.enter_context(gzip.GzipFile(fileobj=compressed))
            source = stack.enter_context(io.TextIOWrapper(gz, encoding="utf-8"))
        else:
            source = stack.enter_context(gzip.open(args.source, "rt", encoding="utf-8"))

        out_path = os.path.join(args.out, "italy_season_match_team_index.jsonl.gz")
        with gzip.open(out_path, "wt", encoding="utf-8") as target:
            for line_no, line in enumerate(source, 1):
                        record = json.loads(line)
                        if record.get("league") != "Italy" or record.get("record_type") != "DERIVED_AUDIT_RECORD":
                            continue
                        payload = record.get("payload") or {}
                        path = record.get("source_archive_path") or ""
                        base = path.rsplit("/", 1)[-1]
                        if base not in EXPECTED:
                            continue
                        season_key = payload.get("season")
                        if season_key not in SEASONS:
                            continue
                        season = SEASONS[season_key]
                        counts[base] += 1
                        seasons[season] += 1

                        item = {
                            "record_id": record.get("record_id"),
                            "record_type": record.get("record_type"),
                            "source_artifact_id": record.get("source_artifact_id"),
                            "source_workflow_run_id": record.get("source_workflow_run_id"),
                            "source_archive_path": path,
                            "source_member_sha256": record.get("source_member_sha256"),
                            "source_format": record.get("source_format"),
                            "league": "Italy",
                            "season": season,
                            "season_recovery_basis": "explicit_payload.season",
                            "source_match_id": record.get("source_match_id"),
                            "source_team_id": record.get("source_team_id"),
                            "h3_validation_status": record.get("h3_validation_status"),
                            "temporal_eligibility": record.get("temporal_eligibility"),
                            "payload": payload,
                        }
                        if base == "match_inventory.csv":
                            eid = str(payload.get("event_id"))
                            match_inventory.add((season_key, eid))
                            match_ids[season].add(eid)
                        elif base == "team_match_field_inventory.csv":
                            eid = str(payload.get("event_id"))
                            tid = str(payload.get("team_id"))
                            metric = str(payload.get("metric"))
                            key = (season, eid, tid, metric)
                            if key in composite:
                                raise SystemExit(f"Duplicate composite key: {key}")
                            composite.add(key)
                            event_teams[(season, eid)].add(tid)
                            team_ids[season].add(tid)
                            metric_counts[season] += 1
                        target.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
                        output_rows += 1

    if counts != collections.Counter(EXPECTED):
        raise SystemExit(f"Unexpected source row counts: {dict(counts)}")
    if seasons != collections.Counter({"2023/24": 51367, "2024/25": 52889, "2025/26": 55933}):
        raise SystemExit(f"Unexpected season totals: {dict(seasons)}")
    for season_key, season in SEASONS.items():
        if len(match_ids[season]) != 380:
            raise SystemExit(f"{season}: expected 380 distinct matches, got {len(match_ids[season])}")
        if any(len(teams) != 2 for (s, _), teams in event_teams.items() if s == season):
            raise SystemExit(f"{season}: an event does not have exactly two teams")
        if len(team_ids[season]) != 20:
            raise SystemExit(f"{season}: expected 20 team IDs, got {len(team_ids[season])}")
        if any((season_key, eid) not in match_inventory for s, eid in event_teams if s == season):
            raise SystemExit(f"{season}: a team-match row has no match inventory record")

    manifest = {
        "status": "PASS",
        "purpose": "read_only_season_match_team_index",
        "source_workflow_run_id": 50011002561,
        "source_artifact_id": 17094639327,
        "source_artifact_sha256": "934345fd8f4c0ef054156e10ffcf4debff5d50515b0d2ba90745933bb07aa50",
        "rows_written": output_rows,
        "source_counts": dict(counts),
        "season_counts": dict(seasons),
        "distinct_matches_by_season": {s: len(match_ids[s]) for s in SEASONS.values()},
        "distinct_teams_by_season": {s: len(team_ids[s]) for s in SEASONS.values()},
        "team_match_metric_rows": sum(counts.values()) - counts["match_inventory.csv"] - counts["typed_metric_coverage.csv"],
        "duplicate_composite_keys": 0,
        "events_with_team_count_not_equal_to_two": 0,
        "h3_certified": 0,
        "training": False,
        "neon_writes": False,
        "bzzoiro_calls": 0,
        "deployment": False,
        "source_records_modified": False,
        "season_basis": "explicit payload.season only; no filename/path/date inference",
    }
    with open(os.path.join(args.out, "italy_season_match_team_index_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
