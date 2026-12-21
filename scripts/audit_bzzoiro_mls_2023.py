#!/usr/bin/env python3
"""Audit Bzzoiro MLS 2023 artifact; read-only, no training or database writes."""
from __future__ import annotations
import argparse, csv, json, collections
from pathlib import Path
from datetime import datetime

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def present(v):
    return v not in (None, "")

def pct(n, d):
    return round(100 * n / d, 2) if d else None

def audit(root: Path):
    matches = load_json(root / "matches.json")
    players = load_csv(root / "player_match_stats.csv")
    team_rows = load_csv(root / "team_match_stats.csv")
    lineup_rows = load_csv(root / "lineups.csv")
    match_ids = [str(m.get("id")) for m in matches]
    unique_match_ids = set(match_ids)
    by_event = collections.defaultdict(list)
    for row in players:
        by_event[str(row.get("event_id"))].append(row)

    league_counts = collections.Counter(str(m.get("league_id")) for m in matches)
    season_counts = collections.Counter(str(m.get("season_id")) for m in matches)
    status_counts = collections.Counter(str(m.get("status")) for m in matches)
    stage_counts = collections.Counter(str(m.get("stage")) for m in matches)
    dates = [(m.get("event_date") or m.get("date") or "")[:10] for m in matches]
    regular_cutoff = "2023-10-22"  # UTC date; MLS final regular-season matchday was Oct 21 local time.
    regular = [m for m in matches if (m.get("event_date") or m.get("date") or "")[:10] <= regular_cutoff]
    postseason_candidates = [m for m in matches if (m.get("event_date") or m.get("date") or "")[:10] > regular_cutoff]

    duplicate_pairs = collections.Counter((str(r.get("event_id")), str(r.get("player_id"))) for r in players)
    duplicate_player_match_rows = sum(n - 1 for n in duplicate_pairs.values() if n > 1)
    missing_player_ids = sum(not present(r.get("player_id")) for r in players)
    missing_team_ids = sum(not present(r.get("team_id")) for r in players)
    minute_values = []
    invalid_minutes = []
    for r in players:
        raw = r.get("minutes_played")
        try:
            value = float(raw)
            minute_values.append(value)
            if value < 0 or value > 130:
                invalid_minutes.append({"event_id": r.get("event_id"), "player_id": r.get("player_id"), "minutes": raw})
        except (TypeError, ValueError):
            invalid_minutes.append({"event_id": r.get("event_id"), "player_id": r.get("player_id"), "minutes": raw})

    lineup_status = collections.Counter()
    player_names = collections.defaultdict(set)
    lineup_crosswalk = {"rows": 0, "matched_starter": 0, "matched_substitute": 0, "not_found": 0}
    zero_minute = {"rows": 0, "matched_substitute": 0, "matched_starter": 0, "not_found": 0}
    raw_missing = {"player-stats": [], "stats": [], "lineups": []}
    lineup_cache = {}
    for m in matches:
        eid = str(m["id"])
        raw_base = root / "raw"
        for endpoint in raw_missing:
            if not (raw_base / f"{eid}_{endpoint}.json").exists():
                raw_missing[endpoint].append(eid)
        p = raw_base / f"{eid}_lineups.json"
        if p.exists():
            obj = load_json(p)
            lineup_cache[eid] = obj
            lineup_status[str(obj.get("lineup_status"))] += 1
            for side in (obj.get("lineups") or {}).values():
                for person in side.get("players", []) + side.get("substitutes", []):
                    if present(person.get("id")) and present(person.get("name")):
                        player_names[str(person["id"])].add(str(person["name"]))

    for row in players:
        lineup_crosswalk["rows"] += 1
        eid, pid, tid = str(row.get("event_id")), str(row.get("player_id")), str(row.get("team_id"))
        obj = lineup_cache.get(eid, {})
        found = None
        for side in (obj.get("lineups") or {}).values():
            if str(side.get("team_id")) != tid:
                continue
            if pid in {str(x.get("id")) for x in side.get("players", [])}:
                found = "starter"
            elif pid in {str(x.get("id")) for x in side.get("substitutes", [])}:
                found = "substitute"
            break
        if found:
            lineup_crosswalk["matched_" + found] += 1
        else:
            lineup_crosswalk["not_found"] += 1
        try:
            is_zero = float(row.get("minutes_played")) == 0
        except (TypeError, ValueError):
            is_zero = False
        if is_zero:
            zero_minute["rows"] += 1
            if found:
                zero_minute["matched_" + found] += 1
            else:
                zero_minute["not_found"] += 1

    player_fields = [
        "minutes_played", "rating", "bsd_rating", "expected_goals", "expected_assists",
        "total_pass", "accurate_pass", "total_tackle", "won_tackle", "duel_won",
        "duel_lost", "interception", "outfielder_block", "ball_recovery",
        "possession_lost", "error_lead_to_a_goal",
    ]
    player_coverage = {}
    for field in player_fields:
        count = sum(present(r.get(field)) for r in players)
        player_coverage[field] = {"present": count, "missing": len(players) - count, "coverage_pct": pct(count, len(players))}

    active_players = [r for r in players if present(r.get("minutes_played")) and float(r.get("minutes_played")) > 0]
    active_coverage = {}
    for field in player_fields:
        count = sum(present(r.get(field)) for r in active_players)
        active_coverage[field] = {"present": count, "missing": len(active_players) - count, "coverage_pct": pct(count, len(active_players))}
    player_team_ids = collections.defaultdict(set)
    for r in players:
        if present(r.get("player_id")) and present(r.get("team_id")):
            player_team_ids[str(r["player_id"])].add(str(r["team_id"]))

    team_stat_coverage = collections.Counter()
    team_stat_missing = collections.Counter()
    team_fields = ["expected_goals", "expected_goals_on_target", "passes", "accurate_passes", "tackles", "interceptions", "recoveries", "duels", "clearances"]
    team_side_count = 0
    for tr in team_rows:
        try:
            payload = json.loads(tr.get("payload") or "{}")
        except json.JSONDecodeError:
            payload = {}
        stats = payload.get("stats") or {}
        for side in ("home", "away"):
            data = stats.get(side) or {}
            team_side_count += 1
            for field in team_fields:
                if field in data and data[field] is not None:
                    team_stat_coverage[field] += 1
                else:
                    team_stat_missing[field] += 1

    team_match_counts = collections.Counter()
    for m in regular:
        team_match_counts[str(m.get("home_team"))] += 1
        team_match_counts[str(m.get("away_team"))] += 1

    raw_errors = []
    for p in sorted(root.glob("*/failure_report.json")):
        raw_errors.append(load_json(p))

    report = {
        "audit": "BZZOIRO_MLS_2023",
        "provider": "Bzzoiro API v2",
        "league_id_expected": 18,
        "season_id_expected": 161,
        "read_only": True,
        "training_started": False,
        "database_writes": False,
        "odds_used": False,
        "h2h_used": False,
        "match_scope": {
            "matches_total": len(matches),
            "unique_match_ids": len(unique_match_ids),
            "duplicate_match_ids": len(match_ids) - len(unique_match_ids),
            "league_id_counts": dict(league_counts),
            "season_id_counts": dict(season_counts),
            "status_counts": dict(status_counts),
            "stage_counts": dict(stage_counts),
            "date_min_utc": min(dates) if dates else None,
            "date_max_utc": max(dates) if dates else None,
            "regular_season_candidate_cutoff_utc": regular_cutoff,
            "matches_on_or_before_cutoff": len(regular),
            "matches_after_cutoff_requiring_postseason_classification": len(postseason_candidates),
            "post_cutoff_stage_counts": dict(collections.Counter(str(m.get("stage")) for m in postseason_candidates)),
            "team_regular_candidate_match_count_distribution": dict(collections.Counter(team_match_counts.values())),
            "team_count_in_regular_candidate_window": len(team_match_counts),
        },
        "player_rows": {
            "total": len(players),
            "distinct_event_ids": len({str(r.get("event_id")) for r in players}),
            "distinct_player_ids": len({str(r.get("player_id")) for r in players if present(r.get("player_id"))}),
            "duplicate_event_player_rows": duplicate_player_match_rows,
            "missing_player_ids": missing_player_ids,
            "missing_team_ids": missing_team_ids,
            "player_ids_with_lineup_names": len(player_names),
            "player_ids_missing_lineup_names": len({str(r.get("player_id")) for r in players if present(r.get("player_id"))} - set(player_names)),
            "player_ids_with_multiple_names": sum(len(v) > 1 for v in player_names.values()),
            "player_ids_with_multiple_teams": sum(len(v) > 1 for v in player_team_ids.values()),
            "minutes_positive": sum(v > 0 for v in minute_values),
            "minutes_zero": sum(v == 0 for v in minute_values),
            "minutes_missing_or_invalid": len(invalid_minutes),
            "invalid_minutes_examples": invalid_minutes[:25],
            "field_coverage": player_coverage,
            "active_minutes_rows_field_coverage": active_coverage,
        },
        "lineup_validation": {
            "lineup_payloads": len(lineup_rows),
            "lineup_status_counts": dict(lineup_status),
            "player_row_crosswalk": lineup_crosswalk,
            "zero_minute_crosswalk": zero_minute,
        },
        "team_stats": {
            "payload_rows": len(team_rows),
            "team_sides_checked": team_side_count,
            "field_coverage": {
                field: {
                    "present": team_stat_coverage[field],
                    "missing": team_stat_missing[field],
                    "coverage_pct": pct(team_stat_coverage[field], team_side_count),
                } for field in team_fields
            },
        },
        "raw_files_missing_by_endpoint": {k: len(v) for k, v in raw_missing.items()},
        "raw_missing_examples": {k: v[:20] for k, v in raw_missing.items()},
        "raw_failure_reports": raw_errors,
    }

    scope_ok = (len(matches) == len(unique_match_ids) and league_counts == {"18": len(matches)}
                and season_counts == {"161": len(matches)} and status_counts == {"finished": len(matches)})
    player_ok = (duplicate_player_match_rows == 0 and missing_player_ids == 0 and missing_team_ids == 0
                 and not invalid_minutes and lineup_crosswalk["not_found"] == 0
                 and zero_minute["matched_substitute"] == zero_minute["rows"])
    raw_ok = all(not v for v in raw_missing.values()) and not raw_errors
    report["checks"] = {
        "match_identity_and_ids": "PASS" if scope_ok else "REVIEW",
        "player_ids_minutes_and_lineup_crosswalk": "PASS" if player_ok else "REVIEW",
        "raw_endpoint_completeness": "PASS" if raw_ok else "REVIEW",
        "competition_scope": "REVIEW_REQUIRED",
        "rating_xg_xa_coverage": "REVIEW_REQUIRED",
        "overall_status": "EXPLORATORY_NOT_CERTIFIED",
    }
    return report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, type=Path, help="Folder containing 2023 archive files")
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    report = audit(args.input)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "mls_2023_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    scope = report["match_scope"]
    pr = report["player_rows"]
    lc = report["lineup_validation"]
    lines = [
        "# MLS 2023 — audit Bzzoiro",
        "",
        f"**Statut : {report['checks']['overall_status']}**",
        "",
        "## Périmètre des matchs",
        f"- {scope['matches_total']} événements; {scope['unique_match_ids']} identifiants uniques.",
        f"- {scope['matches_on_or_before_cutoff']} événements jusqu'au {scope['regular_season_candidate_cutoff_utc']} UTC; {scope['matches_after_cutoff_requiring_postseason_classification']} événements après cette date à classer séparément.",
        f"- Phases déclarées : {scope['stage_counts']}.",
        f"- Après la date de coupure : {scope['post_cutoff_stage_counts']}.",
        "",
        "## Joueurs et minutes",
        f"- {pr['total']} lignes joueur-match; {pr['distinct_player_ids']} identifiants joueurs.",
        f"- Identités : {pr['player_ids_with_lineup_names']} IDs avec nom; {pr['player_ids_missing_lineup_names']} sans nom; {pr['player_ids_with_multiple_names']} IDs avec plusieurs graphies; {pr['player_ids_with_multiple_teams']} IDs associés à plusieurs équipes.",
        f"- Minutes positives : {pr['minutes_positive']}; minutes nulles : {pr['minutes_zero']}; minutes invalides/manquantes : {pr['minutes_missing_or_invalid']}.",
        f"- Correspondance compositions : {lc['player_row_crosswalk']}.",
        f"- Lignes à 0 minute dans les remplaçants : {lc['zero_minute_crosswalk']}.",
        "",
        "## Couverture des statistiques",
    ]
    for field, values in pr["field_coverage"].items():
        lines.append(f"- {field}: {values['present']}/{pr['total']} ({values['coverage_pct']} %).")
    lines += ["", "## Couverture parmi les joueurs ayant joué", ""]
    for field, values in pr["active_minutes_rows_field_coverage"].items():
        lines.append(f"- {field}: {values['present']}/{pr['minutes_positive']} ({values['coverage_pct']} %).")
    lines += ["", "## Statistiques collectives", ""]
    for field, values in report["team_stats"]["field_coverage"].items():
        lines.append(f"- {field}: {values['present']}/{report['team_stats']['team_sides_checked']} ({values['coverage_pct']} %).")
    lines += ["", "## Décision", "- Aucun entraînement ni écriture base de données.", "- Données exploratoires uniquement; la saison n'est pas certifiée."]
    (args.output / "mls_2023_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report["checks"], ensure_ascii=False))
    print(json.dumps({"matches": scope["matches_total"], "regular_window": scope["matches_on_or_before_cutoff"],
                      "post_cutoff": scope["matches_after_cutoff_requiring_postseason_classification"],
                      "player_rows": pr["total"], "zero_minutes": pr["minutes_zero"],
                      "zero_minute_subs_matched": lc["zero_minute_crosswalk"]["matched_substitute"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
