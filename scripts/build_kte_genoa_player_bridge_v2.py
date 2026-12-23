#!/usr/bin/env python3
"""Build a leakage-aware Genoa KPE-to-KTE bridge with season and recent form layers.

Creates:
- one match-level row for each Genoa fixture, with cumulative-season and last-five
  team/player aggregates available before that fixture;
- one player-level row per previously rostered player and target fixture, preserving
  individual development, playing time, starts, production, and position changes;
- an audit with coverage, exclusions, chronology, and null-preservation details.

Only strictly earlier calendar dates are eligible because source kickoff timestamps
are not available for all KPE matches. Same-day fixtures are excluded. Zero-minute
unused substitutes count as squad selections, never as played appearances.
No API calls, database writes, odds, H2H, or imputation.
"""
import argparse, csv, io, json, math, zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

METRICS = [
    "minutes", "goals", "assists", "xg", "xa", "shots", "shots_on_target",
    "key_passes", "passes_total", "passes_completed", "duels_won", "tackles",
    "tackles_won", "interceptions", "clearances", "ball_recoveries",
    "big_chances_created", "big_chances_missed",
]
KTE_MAP = {
    "minutes": "player_minutes_played_sum",
    "goals": "player_goals_sum",
    "assists": "player_goal_assist_sum",
    "shots": "player_total_shots_sum",
    "shots_on_target": "player_shots_on_target_sum",
    "key_passes": "player_key_pass_sum",
    "passes_total": "player_total_pass_sum",
    "duels_won": "player_duel_won_sum",
    "tackles": "player_total_tackle_sum",
    "interceptions": "player_interception_sum",
    "ball_recoveries": "player_ball_recovery_sum",
    "big_chances_created": "player_big_chance_created_sum",
    "big_chances_missed": "player_big_chance_missed_sum",
    "xg": "player_expected_goals_sum",
    "xa": "player_expected_assists_sum",
}
NEW_METRICS = ["passes_completed", "tackles_won", "clearances"]

def read_csv_text(s):
    return list(csv.DictReader(io.StringIO(s)))

def num(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def truth(v):
    return str(v).strip().lower() in ("true", "1", "yes")

def write_csv(path, rows, fields=None):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if not fields:
        fields = list(rows[0]) if rows else []
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def complete_sum(rows, metric):
    vals = [num(r.get(metric)) for r in rows]
    observed = [v for v in vals if v is not None]
    return {
        "sum": round(sum(observed), 8) if observed else None,
        "observed": len(observed),
        "missing": len(vals) - len(observed),
        "complete": bool(vals) and len(observed) == len(vals),
    }

def fmt(v):
    return "" if v is None else v

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--kte", required=True)
    ap.add_argument("--out", required=True, help="match-level CSV")
    ap.add_argument("--players-out", required=True, help="player-level CSV")
    ap.add_argument("--audit", required=True)
    args = ap.parse_args()

    archive_path = Path(args.archive)
    member = "normalized/player_match_metrics_corrected.csv"
    if archive_path.is_dir():
        source_path = archive_path / member
        if not source_path.exists():
            raise SystemExit(f"BLOCKED: normalized KPE CSV missing at {source_path}")
        source_text = source_path.read_text(encoding="utf-8-sig")
    else:
        with zipfile.ZipFile(archive_path) as z:
            if member not in z.namelist():
                raise SystemExit("BLOCKED: normalized KPE CSV missing in archive")
            source_text = z.read(member).decode("utf-8-sig")

    source = read_csv_text(source_text)
    with open(args.kte, newline="", encoding="utf-8-sig") as f:
        kte = list(csv.DictReader(f))
    if not source or not kte:
        raise SystemExit("BLOCKED: empty input")

    geno_source = [r for r in source if r["home_team"] == "Genoa" or r["away_team"] == "Genoa"]
    source_events = {r["event_id"] for r in geno_source}
    geno_kte = [r for r in kte if r["home_team_name"] == "Genoa" or r["away_team_name"] == "Genoa"]
    kte_events = {r["event_id"] for r in geno_kte}
    if len(source_events) != 38 or len(geno_kte) != 38 or source_events != kte_events:
        raise SystemExit(f"BLOCKED: Genoa event mapping mismatch source={len(source_events)} KTE={len(geno_kte)} shared={len(source_events & kte_events)}")

    by_event = defaultdict(list)
    meta = {}
    for r in geno_source:
        by_event[r["event_id"]].append(r)
        meta[r["event_id"]] = {
            "date": date.fromisoformat(r["date"][:10]),
            "home": r["home_team"], "away": r["away_team"], "status": r["status"],
        }
        if str(r["team_id"]) != "59":
            raise SystemExit(f"BLOCKED: unexpected team_id in Genoa source event {r['event_id']}")
    for k in geno_kte:
        m = meta[k["event_id"]]
        if m["home"] != k["home_team_name"] or m["away"] != k["away_team_name"]:
            raise SystemExit(f"BLOCKED: home/away mismatch for {k['event_id']}")

    ordered_events = sorted(
        [eid for eid, m in meta.items() if m["status"].lower() in ("finished", "ft", "ended")],
        key=lambda eid: (meta[eid]["date"], eid)
    )
    rows_by_player = defaultdict(list)
    selections_by_player = defaultdict(list)
    for eid in ordered_events:
        for r in by_event[eid]:
            pid = str(r["player_id"])
            selections_by_player[pid].append(r)
            mins = num(r.get("minutes"))
            played = (mins is not None and mins > 0 and
                      str(r.get("participation_status", "")).lower() == "played")
            if played:
                rows_by_player[pid].append(r)

    match_rows = []
    player_rows = []
    comparisons = []
    player_ids = sorted(selections_by_player, key=lambda x: (selections_by_player[x][0].get("player_name", ""), x))
    for k in sorted(geno_kte, key=lambda x: (x["kickoff_utc"], x["event_id"])):
        eid = k["event_id"]
        cutoff = date.fromisoformat(k["kickoff_utc"][:10])
        prior_events = [pid for pid in ordered_events if meta[pid]["date"] < cutoff]
        recent_events = prior_events[-5:]
        side = "home" if k["home_team_name"] == "Genoa" else "away"
        prior_set, recent_set = set(prior_events), set(recent_events)

        eligible_selections = [r for pe in prior_events for r in by_event[pe]]
        eligible_played = [r for pe in prior_events for r in by_event[pe]
                           if (num(r.get("minutes")) or 0) > 0 and
                           str(r.get("participation_status", "")).lower() == "played"]
        recent_played = [r for pe in recent_events for r in by_event[pe]
                         if (num(r.get("minutes")) or 0) > 0 and
                         str(r.get("participation_status", "")).lower() == "played"]
        # Preserve the original-provider basis for the historical KTE overlap check.
        # Effective externally certified minutes still drive the rebuilt KPE history.
        raw_recent_played = [r for pe in recent_events for r in by_event[pe]
                             if (num(r.get("minutes_raw_bzzoiro", r.get("minutes"))) or 0) > 0 and
                             str(r.get("participation_status_raw", r.get("participation_status", ""))).lower() == "played"]

        match = {
            "event_id": eid, "kickoff_utc": k["kickoff_utc"], "genoa_side": side,
            "genoa_prior_match_count": len(prior_events),
            "genoa_prior_event_ids": ";".join(prior_events),
            "genoa_recent5_event_ids": ";".join(recent_events),
            "season_player_appearances": len(eligible_played),
            "season_squad_selections": len(eligible_selections),
            "recent5_player_appearances": len(recent_played),
            "lookback_rule": "all_prior_Genoa_Serie_A_matches_on_strictly_earlier_calendar_dates",
            "recent_rule": "last_up_to_5_prior_Genoa_Serie_A_matches",
            "source_run_id": "50544970909",
        }
        for metric in METRICS:
            s = complete_sum(eligible_played, metric)
            r5 = complete_sum(recent_played, metric)
            match[f"kpe_season_{metric}_sum"] = fmt(s["sum"] if s["complete"] else None)
            match[f"kpe_season_{metric}_observed_rows"] = s["observed"]
            match[f"kpe_season_{metric}_missing_rows"] = s["missing"]
            match[f"kpe_recent5_{metric}_sum"] = fmt(r5["sum"] if r5["complete"] else None)
            match[f"kpe_recent5_{metric}_observed_rows"] = r5["observed"]
            match[f"kpe_recent5_{metric}_missing_rows"] = r5["missing"]
        match_rows.append(match)

        for pid in player_ids:
            psel = [r for r in selections_by_player[pid] if r["event_id"] in prior_set]
            pplayed = [r for r in rows_by_player[pid] if r["event_id"] in prior_set]
            if not psel:
                continue
            p_recent = [r for r in rows_by_player[pid] if r["event_id"] in recent_set]
            positions = [str(r.get("position_code", "")).strip() for r in pplayed
                         if str(r.get("position_code", "")).strip()]
            distinct_positions = sorted(set(positions))
            transitions = sum(1 for a, b in zip(positions, positions[1:]) if a != b)
            pr = {
                "target_event_id": eid, "target_kickoff_utc": k["kickoff_utc"],
                "genoa_side": side, "player_id": pid,
                "player_name": psel[-1].get("player_name", ""),
                "prior_squad_selections": len(psel),
                "prior_played_appearances": len(pplayed),
                "prior_starts": sum(1 for r in pplayed if truth(r.get("is_starter"))),
                "prior_substitute_appearances": sum(1 for r in pplayed if not truth(r.get("is_starter"))),
                "recent5_played_appearances": len(p_recent),
                "season_position_codes": ";".join(distinct_positions),
                "season_distinct_position_count": len(distinct_positions),
                "season_position_transition_count": transitions,
                "season_position_changed": len(distinct_positions) > 1,
                "last_played_position_code": positions[-1] if positions else "",
                "prior_minutes": fmt(complete_sum(pplayed, "minutes")["sum"]
                                     if pplayed and complete_sum(pplayed, "minutes")["complete"] else None),
            }
            for metric in METRICS:
                ss = complete_sum(pplayed, metric)
                rr = complete_sum(p_recent, metric)
                pr[f"season_{metric}_sum"] = fmt(ss["sum"] if ss["complete"] else None)
                pr[f"season_{metric}_observed_appearances"] = ss["observed"]
                pr[f"season_{metric}_missing_appearances"] = ss["missing"]
                pr[f"recent5_{metric}_sum"] = fmt(rr["sum"] if rr["complete"] else None)
                pr[f"recent5_{metric}_observed_appearances"] = rr["observed"]
                pr[f"recent5_{metric}_missing_appearances"] = rr["missing"]
            player_rows.append(pr)

        comp = {"event_id": eid, "genoa_side": side, "compared_metrics": 0,
                "exact_matches": 0, "mismatches": [], "unavailable": []}
        # Existing KTE prior-five variables are checked against the new recent-five
        # totals, never overwritten. Incomplete source coverage is reported as unavailable.
        for metric, kte_suffix in KTE_MAP.items():
            feature = f"{side}_prior5_{kte_suffix}"
            if metric == "minutes" and raw_recent_played:
                raw_minutes_sum = complete_sum(raw_recent_played, "minutes_raw_bzzoiro")
                a = num(raw_minutes_sum["sum"] if raw_minutes_sum["complete"] else None)
            else:
                a = num(match[f"kpe_recent5_{metric}_sum"])
            b = num(k.get(feature))
            if a is None or b is None:
                comp["unavailable"].append(metric)
                continue
            comp["compared_metrics"] += 1
            if abs(a - b) <= 1e-6:
                comp["exact_matches"] += 1
            else:
                comp["mismatches"].append({
                    "metric": metric, "kpe_recent5": a, "kte_prior5": b,
                    "difference": round(a-b, 8)
                })
        comparisons.append(comp)

    write_csv(args.out, match_rows)
    player_fields = list(player_rows[0]) if player_rows else []
    write_csv(args.players_out, player_rows, player_fields)
    total = sum(x["compared_metrics"] for x in comparisons)
    exact = sum(x["exact_matches"] for x in comparisons)
    mismatches = [{"event_id": x["event_id"], **m} for x in comparisons for m in x["mismatches"]]
    report = {
        "status": "GENOA_SEASON_AND_RECENT_PLAYER_BRIDGE_BUILT",
        "source_run_id": 50544970909, "source_rows": len(source),
        "genoa_source_events": len(source_events), "kte_italy_rows": len(kte),
        "genoa_kte_fixtures": len(geno_kte), "event_id_exact_match": True,
        "home_away_identity_match": True, "match_level_rows": len(match_rows),
        "player_level_rows": len(player_rows), "distinct_players": len(player_ids),
        "prior_match_selection": "all finished Genoa Serie A matches on strictly earlier calendar dates",
        "recent_form_selection": "last up to five matches from the same prior Genoa match history",
        "same_day_matches_excluded": True,
        "only_positive_minute_played_rows_count_as_appearances": True,
        "zero_minute_unused_substitutes_counted_only_as_squad_selections": True,
        "player_level_tracking": [
            "minutes", "starts", "substitute appearances", "goals", "assists", "xG", "xA",
            "completed passes", "tackles", "duels won", "position codes and transitions"
        ],
        "overlap_metric_comparisons": total, "exact_overlap_values": exact,
        "overlap_value_match_rate": round(exact/total, 6) if total else None,
        "overlap_mismatches": len(mismatches), "mismatch_examples": mismatches[:100],
        "minutes_overlay": {
            "numeric_certified_rows": sum(1 for r in source if r.get("minutes_basis") == "EXTERNAL_CERTIFIED_NUMERIC"),
            "certified_interval_rows_not_applied": sum(1 for r in source if r.get("minutes_basis") == "EXTERNAL_CERTIFIED_INTERVAL_NOT_APPLIED"),
            "effective_minutes_used_for_player_history": True,
            "raw_bzzoiro_minutes_used_for_kte_overlap_comparison": True,
            "raw_minutes_preserved": all("minutes_raw_bzzoiro" in r for r in source)
        },
        "nulls_preserved": True, "partial_metric_sums_suppressed": True,
        "imputation": False, "odds_used": False, "h2h_used": False,
        "same_match_postmatch_features_used": False, "provider_api_calls": False,
        "neon_writes": False,
        "limitations": [
            "This archive covers only Genoa's 38 Serie A fixtures, not all competitions or all Italian clubs.",
            "Calendar-date ordering is used; all same-day fixtures are excluded because reliable kickoff timestamps are unavailable in the KPE player archive.",
            "A cumulative metric is null when any eligible appearance for that player or aggregate has a missing value; observed and missing coverage counts remain visible.",
            "Position changes are based on observed position_code sequence only; D/G/M/F codes do not establish tactical role.",
            "The player-level table is a historical snapshot before each target match; it does not claim player performance in the target match."
        ]
    }
    Path(args.audit).parent.mkdir(parents=True, exist_ok=True)
    Path(args.audit).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
