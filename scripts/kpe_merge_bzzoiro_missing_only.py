from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rows_from(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("results", "players", "player_stats", "stats"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


def flatten(row):
    out = {}
    for key, value in row.items():
        if isinstance(value, (str, int, float)) or value is None:
            out[key.casefold()] = value
    for group in ("statistics", "stats", "advanced", "Advanced"):
        nested = row.get(group)
        if isinstance(nested, dict):
            for key, value in nested.items():
                if isinstance(value, (str, int, float)) or value is None:
                    out[key.casefold()] = value
    return out


def number(value):
    if value is None or value == "":
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None  # Bzzoiro may emit 0 when a stat was not supplied.


def first_positive(flat, aliases):
    for key in aliases:
        if key.casefold() in flat:
            value = number(flat[key.casefold()])
            if value is not None:
                return value
    return None


def match_key(date, home, away):
    return (str(date or "")[:10], norm(home), norm(away))


def main():
    ap = argparse.ArgumentParser(description="Conservative missing-only Bzzoiro -> API-Football KPE merge.")
    ap.add_argument("--base-dir", required=True, type=Path, help="Normalized API-Football directory.")
    ap.add_argument("--bzzoiro-dir", required=True, type=Path, help="Directory containing Bzzoiro raw JSON captures.")
    ap.add_argument("--output", required=True, type=Path, help="New merged ZIP; input archive is never modified.")
    ap.add_argument("--genoa-team-id", required=True, help="Bzzoiro Genoa team ID.")
    args = ap.parse_args()

    base = args.base_dir
    required = ("players.csv", "appearances.csv", "player_match_stats.csv")
    for name in required:
        if not (base / name).is_file():
            raise SystemExit(f"Missing normalized API-Football file: {base / name}")

    players = read_csv(base / "players.csv")
    apps = read_csv(base / "appearances.csv")
    stats = read_csv(base / "player_match_stats.csv")
    app_by_pair = {(r["player_id"], r["match_id"]): r for r in apps}
    stats_by_pair = {(r["player_id"], r["match_id"]): r for r in stats}
    if len(app_by_pair) != len(apps) or len(stats_by_pair) != len(stats):
        raise SystemExit("Duplicate player-match key in base archive; merge refused.")

    player_names = defaultdict(list)
    for player in players:
        player_names[norm(player.get("name"))].append(str(player.get("player_id")))

    fixture_path = base / "fixtures_genoa.json"
    if not fixture_path.is_file():
        raise SystemExit("fixtures_genoa.json is required to map matches safely.")
    fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
    fixture_index = defaultdict(list)
    for fixture in fixtures:
        key = match_key(fixture.get("date"), fixture.get("home_team"), fixture.get("away_team"))
        fixture_index[key].append(str(fixture.get("fixture_id")))

    player_raw_path = args.bzzoiro_dir / "bzzoiro_player_stats_raw.json"
    match_raw_path = args.bzzoiro_dir / "bzzoiro_match_stats_shotmap_raw.json"
    if not player_raw_path.is_file() or not match_raw_path.is_file():
        raise SystemExit("Both Bzzoiro raw capture files are required.")

    player_packs = json.loads(player_raw_path.read_text(encoding="utf-8"))
    match_packs = json.loads(match_raw_path.read_text(encoding="utf-8"))
    bzz_by_event = {str(p["event_id"]): p for p in player_packs}
    match_by_event = {str(p["event_id"]): p for p in match_packs}
    if len(bzz_by_event) != 38 or len(match_by_event) != 38:
        raise SystemExit("Expected exactly 38 unique Bzzoiro player-stat and match-stat captures.")

    # Build Bzzoiro event -> API-Football fixture crosswalk by exact date + home + away.
    event_to_fixture = {}
    ambiguous_events = []
    for pack in player_packs:
        event_id = str(pack["event_id"])
        key = match_key(pack.get("event_date"), pack.get("home_team"), pack.get("away_team"))
        candidates = fixture_index.get(key, [])
        if len(candidates) != 1:
            ambiguous_events.append({"event_id": event_id, "key": key, "candidate_fixture_ids": candidates})
        else:
            event_to_fixture[event_id] = candidates[0]
    if ambiguous_events or len(event_to_fixture) != 38 or len(set(event_to_fixture.values())) != 38:
        report = {"status": "REFUSED_AMBIGUOUS_MATCH_CROSSWALK", "ambiguous_matches": ambiguous_events}
        (args.output.parent / "merge_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        raise SystemExit("Match crosswalk is not one-to-one; no merged archive written.")

    additions = []
    unresolved = []
    ambiguous_players = []
    unchanged_existing = 0
    updated_cells = 0
    metric_aliases = {
        "interceptions": ("interceptions",),
        "tackles": ("tackles", "total_tackles"),
        "duels_won": ("duels_won", "total_duels_won", "ground_duels_won"),
        "shots": ("shots", "total_shots"),
        "shots_on_target": ("shots_on_target", "on_target"),
        "key_passes": ("key_passes", "shot_assists"),
        "dribbles_attempted": ("dribbles_attempted", "dribbles"),
        "successful_dribbles": ("dribbles_successful", "successful_dribbles"),
        "xa": ("xa", "xg_assisted", "expected_assists"),
    }
    new_columns = ("tackles", "duels_won", "dribbles_attempted", "xg_measured", "xg_estimated", "xgot", "xa")
    for row in stats:
        for column in new_columns:
            row.setdefault(column, "")

    for pack in player_packs:
        event_id = str(pack["event_id"])
        fixture_id = event_to_fixture[event_id]
        payload_rows = rows_from(pack.get("payload"))
        for row in payload_rows:
            if not isinstance(row, dict):
                continue
            team = row.get("team") if isinstance(row.get("team"), dict) else {}
            team_id = row.get("team_id", team.get("id"))
            if str(team_id) != str(args.genoa_team_id):
                continue
            mins = row.get("minutes_played")
            if mins is not None:
                try:
                    if float(mins) <= 0:
                        continue
                except (TypeError, ValueError):
                    pass
            player = row.get("player") if isinstance(row.get("player"), dict) else {}
            name = row.get("player_name") or player.get("name") or row.get("name")
            normalized_name = norm(name)
            ids = player_names.get(normalized_name, [])
            if not normalized_name or len(ids) != 1:
                item = {"event_id": event_id, "fixture_id": fixture_id, "player_name": name, "candidate_api_player_ids": ids}
                (ambiguous_players if len(ids) > 1 else unresolved).append(item)
                continue
            pair = (ids[0], fixture_id)
            target = stats_by_pair.get(pair)
            if target is None or pair not in app_by_pair:
                unresolved.append({"event_id": event_id, "fixture_id": fixture_id, "player_name": name, "reason": "no_api_football_appearance"})
                continue
            flat = flatten(row)
            changes = {}
            for metric, aliases in metric_aliases.items():
                value = first_positive(flat, aliases)
                if value is None:
                    continue
                # Existing API-Football values are immutable, including zero.
                if target.get(metric) not in (None, ""):
                    unchanged_existing += 1
                    continue
                target[metric] = str(value)
                changes[metric] = value
                updated_cells += 1
            if changes:
                additions.append({"player_id": ids[0], "match_id": fixture_id, "player_name": name, "added": changes})

    # Shotmap xG is aggregated per Bzzoiro player ID; measured and estimated stay separate.
    # We only map shotmap values through the corresponding player-stats row names.
    for pack in match_packs:
        event_id = str(pack["event_id"])
        fixture_id = event_to_fixture[event_id]
        payload = pack.get("payload") if isinstance(pack.get("payload"), dict) else {}
        shots = payload.get("shotmap")
        if not isinstance(shots, list):
            continue
        bzz_player_names = {}
        for row in rows_from(bzz_by_event[event_id].get("payload")):
            if not isinstance(row, dict):
                continue
            p = row.get("player") if isinstance(row.get("player"), dict) else {}
            pid = row.get("player_id", p.get("id"))
            name = row.get("player_name") or p.get("name") or row.get("name")
            if pid is not None and name:
                bzz_player_names[str(pid)] = name
        agg = defaultdict(lambda: defaultdict(float))
        for shot in shots:
            if not isinstance(shot, dict) or str(shot.get("sit", "")).casefold() == "shootout":
                continue
            pid = shot.get("player_id")
            if pid is None:
                continue
            if shot.get("xg") is not None:
                try:
                    xg = float(shot["xg"])
                except (TypeError, ValueError):
                    xg = None
                if xg is not None:
                    agg[str(pid)]["xg_estimated" if shot.get("xg_estimated") is True else "xg_measured" if shot.get("xg_estimated") is False else "xg_unknown"] += xg
            if shot.get("xgot") is not None:
                try:
                    agg[str(pid)]["xgot"] += float(shot["xgot"])
                except (TypeError, ValueError):
                    pass
        for bzz_pid, values in agg.items():
            name = bzz_player_names.get(bzz_pid)
            ids = player_names.get(norm(name), []) if name else []
            if len(ids) != 1:
                if name:
                    unresolved.append({"event_id": event_id, "fixture_id": fixture_id, "player_name": name, "reason": "shotmap_player_crosswalk_unresolved"})
                continue
            target = stats_by_pair.get((ids[0], fixture_id))
            if target is None:
                continue
            changes = {}
            for metric in ("xg_measured", "xg_estimated", "xgot"):
                value = values.get(metric)
                if value is None or value <= 0:
                    continue
                if target.get(metric) not in (None, ""):
                    unchanged_existing += 1
                    continue
                target[metric] = str(round(value, 6))
                changes[metric] = round(value, 6)
                updated_cells += 1
            if changes:
                additions.append({"player_id": ids[0], "match_id": fixture_id, "player_name": name, "added": changes})

    outdir = args.output.parent / (args.output.stem + "_contents")
    outdir.mkdir(parents=True, exist_ok=True)
    for filename, rows in (("players.csv", players), ("appearances.csv", apps), ("player_match_stats.csv", stats)):
        if not rows:
            continue
        fields = list(rows[0].keys())
        with (outdir / filename).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    # Copy the original adapter audit unchanged; record the merge separately.
    audit_path = base / "adapter_audit.json"
    if audit_path.exists():
        (outdir / "adapter_audit.json").write_bytes(audit_path.read_bytes())
    report = {
        "status": "MERGED_MISSING_VALUES_ONLY",
        "base_provider": "API-Football",
        "supplement_provider": "Bzzoiro",
        "base_files_modified_in_place": False,
        "existing_non_null_values_overwritten": 0,
        "existing_non_null_values_preserved_or_skipped": unchanged_existing,
        "new_cells_added": updated_cells,
        "new_player_match_stat_rows": len(additions),
        "ambiguous_player_matches_quarantined": len(ambiguous_players),
        "unresolved_player_matches_quarantined": len(unresolved),
        "match_crosswalk": "unique exact normalized date + home + away",
        "player_crosswalk": "unique exact normalized full name within Genoa player roster",
        "zero_values_from_bzzoiro_ignored": True,
        "xg_measured_and_estimated_kept_separate": True,
        "additions": additions,
        "ambiguous_players": ambiguous_players,
        "unresolved": unresolved,
    }
    report_json = json.dumps(report, ensure_ascii=False, indent=2)
    (outdir / "bzzoiro_missing_only_merge_audit.json").write_text(report_json, encoding="utf-8")
    (args.output.parent / "merge_audit.json").write_text(report_json, encoding="utf-8")
    with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(outdir.iterdir()):
            if path.is_file():
                z.write(path, path.name)
    print(json.dumps({k: v for k, v in report.items() if k not in ("additions", "ambiguous_players", "unresolved")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
