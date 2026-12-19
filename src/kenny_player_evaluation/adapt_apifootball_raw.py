from __future__ import annotations
import argparse, csv, json
from collections import Counter
from pathlib import Path

TEAM_ID = "495"
PLAYER_FIELDS = ["player_id", "name", "position"]
APP_FIELDS = ["player_id", "match_id", "date", "competition", "opponent", "minutes", "started", "role", "team_id", "source_url", "observed_at", "home_away", "formation", "team_possession_pct", "score_state", "opponent_strength_band"]
STAT_FIELDS = ["player_id", "match_id", "goals", "assists", "shots", "shots_on_target", "key_passes", "interceptions", "successful_dribbles"]
METRICS = {"minutes": ("games", "minutes"), "rating": ("games", "rating"), "goals": ("goals", "total"), "assists": ("goals", "assists"), "shots": ("shots", "total"), "shots_on_target": ("shots", "on"), "key_passes": ("passes", "key"), "interceptions": ("tackles", "interceptions"), "successful_dribbles": ("dribbles", "success")}

def read_rows(path: Path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    rows = obj if isinstance(obj, list) else obj.get("response", obj.get("data", obj.get("results", []))) if isinstance(obj, dict) else None
    if not isinstance(rows, list):
        raise ValueError(f"{path}: JSON must contain a list")
    return [r for r in rows if isinstance(r, dict)]

def val(v):
    return "" if v is None else str(v)

def stat_group(row, group):
    stats = row.get("statistics")
    return stats[0].get(group) or {} if isinstance(stats, list) and stats and isinstance(stats[0], dict) else {}

def adapt(input_json: Path, output_dir: Path, team_id: str = TEAM_ID, fixtures_json: Path | None = None):
    raw = read_rows(input_json)
    fixture_rows = read_rows(fixtures_json) if fixtures_json else []
    fixtures = {str(f.get("fixture_id")): f for f in fixture_rows if f.get("fixture_id") is not None}
    players, apps, stat_rows = {}, [], []
    seen, duplicates, excluded, missing_ids = set(), [], Counter(), []
    positions = Counter()
    selected_raw = []
    unmatched_fixtures, date_mismatches = set(), []
    for row in raw:
        tid = val(row.get("source_team_id"))
        if tid != str(team_id):
            excluded[tid or "MISSING"] += 1
            continue
        pid, mid = val(row.get("source_player_id")).strip(), val(row.get("source_fixture_id")).strip()
        if not pid or not mid:
            missing_ids.append({"player_id": pid, "match_id": mid})
            continue
        pair = (pid, mid)
        if pair in seen:
            duplicates.append({"player_id": pid, "match_id": mid})
            continue
        seen.add(pair)
        selected_raw.append(row)
        fixture = fixtures.get(mid)
        if fixtures_json and fixture is None:
            unmatched_fixtures.add(mid)
        if fixture:
            date = val(fixture.get("date") or row.get("fixture_date"))
            if val(row.get("fixture_date"))[:10] != date[:10]:
                date_mismatches.append({"match_id": mid, "raw_date": val(row.get("fixture_date")), "fixture_date": date})
            home_id = val(fixture.get("home_team_id"))
            home_away = "home" if home_id == str(team_id) else "away"
            opponent = val(fixture.get("away_team") if home_away == "home" else fixture.get("home_team"))
            competition = val(fixture.get("league_name"))
        else:
            date, home_away, opponent, competition = val(row.get("fixture_date")), "", val(row.get("opponent")), val(row.get("competition"))
        games = stat_group(row, "games")
        position = val(games.get("position")).strip()
        positions[position or "MISSING"] += 1
        if pid not in players:
            players[pid] = {"player_id": pid, "name": val(row.get("player_name")), "position": position}
        elif not players[pid]["position"] and position:
            players[pid]["position"] = position
        substitute = games.get("substitute")
        started = ("false" if substitute else "true") if isinstance(substitute, bool) else ""
        apps.append({"player_id": pid, "match_id": mid, "date": date, "competition": competition, "opponent": opponent, "minutes": val(games.get("minutes")), "started": started, "role": "", "team_id": tid, "source_url": val(row.get("source_url")), "observed_at": val(row.get("observed_at")), "home_away": home_away, "formation": "", "team_possession_pct": "", "score_state": "", "opponent_strength_band": ""})
        groups = {k: stat_group(row, k) for k in ("goals", "shots", "passes", "tackles", "dribbles")}
        stat_rows.append({"player_id": pid, "match_id": mid, "goals": val(groups["goals"].get("total")), "assists": val(groups["goals"].get("assists")), "shots": val(groups["shots"].get("total")), "shots_on_target": val(groups["shots"].get("on")), "key_passes": val(groups["passes"].get("key")), "interceptions": val(groups["tackles"].get("interceptions")), "successful_dribbles": val(groups["dribbles"].get("success"))})
    if fixtures_json and unmatched_fixtures:
        raise ValueError(f"Fixture join failed for IDs: {sorted(unmatched_fixtures)}")
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, fields, rows in (("players.csv", PLAYER_FIELDS, list(players.values())), ("appearances.csv", APP_FIELDS, apps), ("player_match_stats.csv", STAT_FIELDS, stat_rows)):
        with (output_dir / filename).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    coverage = {}
    for name, (group, key) in METRICS.items():
        coverage[name] = {"observed_rows": sum(stat_group(r, group).get(key) is not None for r in selected_raw), "eligible_rows": len(selected_raw)}
    fixture_ids = {a["match_id"] for a in apps}
    audit = {"adapter": "KPE API-Football raw adapter", "version": "1.1.0", "input_file": input_json.name, "fixtures_file": fixtures_json.name if fixtures_json else None, "team_id_filter": str(team_id), "source_rows_total": len(raw), "source_rows_selected_team": len(selected_raw), "source_rows_excluded_other_teams": dict(excluded), "rows_missing_player_or_fixture_id": len(missing_ids), "missing_id_rows": missing_ids, "duplicate_player_fixture_rows_excluded": duplicates, "output_players": len(players), "output_appearances": len(apps), "output_stat_rows": len(stat_rows), "unique_fixtures": len(fixture_ids), "unique_player_ids": len(players), "fixture_join": {"fixtures_available": len(fixtures), "matched_player_rows": sum(a["match_id"] in fixtures for a in apps), "unmatched_fixture_ids": sorted(unmatched_fixtures), "date_mismatches": date_mismatches, "competition_counts": dict(Counter(a["competition"] for a in apps)), "opponent_missing_rows": sum(not a["opponent"] for a in apps)}, "provider_broad_position_counts": dict(positions), "metric_coverage": coverage, "tactical_roles_assigned": 0, "xg_xa_source_fields_present": False, "nulls_preserved": True, "odds_used": False, "h2h_used": False, "database_writes": False, "model_training": False, "limitations": ["G/D/M/F sont des positions larges, pas des rôles tactiques.", "Titulaire est dérivé du booléen substitute et reste une inférence fournisseur.", "Aucune métrique absente n'est convertie en zéro.", "xG/xA, passes réussies, sous-types de duels et rôles tactiques ne sont pas inventés.", "Les joueurs adverses sont exclus du profil Genoa."]}
    (output_dir / "adapter_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    return audit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--team-id", default=TEAM_ID)
    args = parser.parse_args()
    print(json.dumps(adapt(args.input, args.output_dir, args.team_id, args.fixtures), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
