#!/usr/bin/env python3
"""Offline reconciliation and evidence validation for Genoa 2023/24 zero-minute rows.

The audit is descriptive only; it does not certify legal registration or authorize training.
"""
from __future__ import annotations
import argparse, csv, json, re, unicodedata
from collections import defaultdict, Counter
from pathlib import Path

def norm(v):
    s = unicodedata.normalize("NFKD", str(v or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.casefold()).strip()

def read_csv(p):
    with Path(p).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def num(v):
    try:
        return float(v) if v not in (None, "") else 0.0
    except (ValueError, TypeError):
        return 0.0

def truth(v):
    return str(v).strip().casefold() in {"true", "1", "yes", "y"}

def write_csv(p, rows, fields):
    with Path(p).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matches", required=True)
    ap.add_argument("--mercato", required=True)
    ap.add_argument("--first-appearances", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    matches, mercato, apps = read_csv(a.matches), read_csv(a.mercato), read_csv(a.first_appearances)

    required = {"event_id", "player_id", "player_name", "date", "team_id", "league_id",
                "minutes", "status", "is_starter", "lineup_status", "participation_status"}
    missing = sorted(required - set(matches[0] if matches else []))
    if missing:
        raise ValueError(f"Missing required evidence columns: {missing}")
    if len(matches) != 858:
        raise ValueError(f"Expected 858 Bzzoiro rows, got {len(matches)}")
    keys = [(str(r.get("event_id")), str(r.get("player_id"))) for r in matches]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate player-match rows detected")
    if len({str(r.get("event_id")) for r in matches}) != 38:
        raise ValueError("Expected exactly 38 matches")
    if any(str(r.get("team_id")) != "59" or str(r.get("league_id")) != "4" for r in matches):
        raise ValueError("Unexpected team/league scope")
    if any(num(r.get("minutes")) < 0 for r in matches):
        raise ValueError("Negative minutes detected")
    if any(not str(r.get("minutes", "")).strip() for r in matches):
        raise ValueError("Missing minutes detected")

    players, zero_events = defaultdict(list), []
    for r in matches:
        players[str(r.get("player_id") or "")].append(r)
        if num(r.get("minutes")) == 0:
            zero_events.append(r)

    # Do not infer bench status from zero minutes: require the explicit normalized
    # lineup/participation evidence on every zero-minute row.
    invalid_zero = [r for r in zero_events if
                    str(r.get("lineup_status", "")).casefold() != "confirmed"
                    or str(r.get("participation_status", "")).casefold() != "unused_substitute"
                    or truth(r.get("is_starter"))]
    if invalid_zero:
        raise ValueError(f"{len(invalid_zero)} zero-minute rows lack confirmed unused-substitute evidence")
    invalid_played = [r for r in matches if num(r.get("minutes")) > 0
                      and str(r.get("participation_status", "")).casefold() != "played"]
    if invalid_played:
        raise ValueError(f"{len(invalid_played)} positive-minute rows are not marked played")

    app_by = defaultdict(list)
    for r in apps:
        if norm(r.get("player")):
            app_by[norm(r["player"])].append(r)
    mercato_by = defaultdict(list)
    for r in mercato:
        if norm(r.get("transfermarkt_club")) != norm("Genoa CFC"):
            continue
        key = norm(r.get("transfermarkt_player_name"))
        if not key:
            continue
        sig = (r.get("movement_direction", ""), r.get("transfermarkt_player_id", ""),
               r.get("other_club", ""), r.get("loan_status", ""))
        if not any((x.get("movement_direction", ""), x.get("transfermarkt_player_id", ""),
                    x.get("other_club", ""), x.get("loan_status", "")) == sig for x in mercato_by[key]):
            mercato_by[key].append(r)

    summary, first_by_id = [], {}
    for pid, rr in players.items():
        name = next((r.get("player_name") for r in rr if r.get("player_name")), "")
        mins = sum(num(r.get("minutes")) for r in rr)
        posdates = sorted({str(r.get("date") or "")[:10] for r in rr
                           if num(r.get("minutes")) > 0 and r.get("date")})
        debut = posdates[0] if posdates else ""
        first_by_id[pid] = debut
        if not any(num(r.get("minutes")) == 0 for r in rr):
            continue
        ar = app_by.get(norm(name), [])
        app = ar[0] if len(ar) == 1 else {}
        mr = mercato_by.get(norm(name), [])
        dirs = sorted({r.get("movement_direction", "") for r in mr if r.get("movement_direction")})
        mstatus = ("GENOA_ARRIVAL_CANDIDATE" if "arrival" in dirs else
                   "GENOA_DEPARTURE_CANDIDATE" if "departure" in dirs else
                   "NO_MATCH_IN_859_ROW_GENOA_MERCATO_AUDIT")
        if mins == 0:
            zstatus = "ZERO_MINUTES_ACROSS_ALL_38_MATCHES"
        elif debut and any(str(r.get("date") or "")[:10] < debut
                           for r in rr if num(r.get("minutes")) == 0):
            zstatus = "UNUSED_SUBSTITUTE_BEFORE_FIRST_POSITIVE_MINUTE"
        else:
            zstatus = "UNUSED_SUBSTITUTE_AFTER_FIRST_POSITIVE_MINUTE"
        summary.append({
            "bzzoiro_player_id": pid, "player_name": name, "matches_in_archive": len(rr),
            "total_minutes": round(mins, 1),
            "zero_minute_match_rows": sum(num(r.get("minutes")) == 0 for r in rr),
            "first_positive_minute_date_bzzoiro": debut,
            "first_serie_a_date_register": app.get("first_serie_a_date", ""),
            "first_appearance_register_status": app.get("status", "NOT_IN_FIRST_APPEARANCE_REGISTER"),
            "first_appearance_register_notes": app.get("notes", ""),
            "mercato_status": mstatus, "mercato_directions": "|".join(dirs),
            "mercato_transfermarkt_ids": "|".join(sorted({r.get("transfermarkt_player_id", "") for r in mr if r.get("transfermarkt_player_id")})),
            "mercato_other_clubs": "|".join(sorted({r.get("other_club", "") for r in mr if r.get("other_club")})),
            "mercato_loan_statuses": "|".join(sorted({r.get("loan_status", "") for r in mr})),
            "zero_minute_interpretation": zstatus,
            "mercato_source_scope": "Transfermarkt-derived candidate movement rows; not legal registration proof"
        })
    summary.sort(key=lambda r: (r["total_minutes"] != 0, r["player_name"].casefold()))

    lookup = {r["bzzoiro_player_id"]: r for r in summary}
    event = []
    for r in zero_events:
        pid, name = str(r.get("player_id") or ""), r.get("player_name", "")
        debut, date = first_by_id.get(pid, ""), str(r.get("date") or "")[:10]
        s = lookup.get(pid, {})
        if not debut:
            status = "UNUSED_SUBSTITUTE_ZERO_MINUTES_IN_SEASON"
        elif date < debut:
            status = "UNUSED_SUBSTITUTE_BEFORE_FIRST_POSITIVE_MINUTE"
        else:
            status = "UNUSED_SUBSTITUTE_AFTER_FIRST_POSITIVE_MINUTE"
        event.append({
            "date": date, "match_id": r.get("event_id", ""), "player_id": pid,
            "player_name": name, "minutes": r.get("minutes", "0"),
            "lineup_status": r.get("lineup_status", ""),
            "participation_status": r.get("participation_status", ""),
            "is_starter": r.get("is_starter", ""),
            "first_positive_minute_date_bzzoiro": debut, "event_status": status,
            "mercato_status": s.get("mercato_status", ""),
            "mercato_directions": s.get("mercato_directions", ""),
            "first_serie_a_date_register": s.get("first_serie_a_date_register", ""),
            "first_appearance_register_status": s.get("first_appearance_register_status", "")
        })

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "genoa_zero_minutes_mercato_player_reconciliation.csv", summary, list(summary[0]))
    write_csv(out / "genoa_zero_minute_match_rows.csv", event, list(event[0]))
    season_zero = [r for r in summary if num(r["total_minutes"]) == 0]
    row_counts = Counter(r["event_status"] for r in event)
    player_counts = Counter(r["zero_minute_interpretation"] for r in summary)
    report = {
        "status": "ZERO_MINUTE_AUDIT_VALIDATED_CONFIRMED_UNUSED_SUBSTITUTES",
        "scope": {"team": "Genoa", "team_id": 59, "competition": "Serie A", "league_id": 4, "season": "2023/24"},
        "bzzoiro": {
            "player_match_rows": len(matches), "matches": 38,
            "unique_players": len(players), "zero_minute_match_rows": len(zero_events),
            "players_with_at_least_one_zero_minute_row": len(summary),
            "players_with_zero_minutes_across_all_matches": len(season_zero)
        },
        "zero_minute_evidence_validation": {
            "all_rows_lineup_status_confirmed": all(str(r.get("lineup_status", "")).casefold() == "confirmed" for r in zero_events),
            "all_rows_participation_status_unused_substitute": all(str(r.get("participation_status", "")).casefold() == "unused_substitute" for r in zero_events),
            "all_rows_not_starters": all(not truth(r.get("is_starter")) for r in zero_events),
            "invalid_zero_minute_rows": len(invalid_zero),
            "duplicate_player_match_rows": 0,
            "missing_or_negative_minutes": 0
        },
        "zero_minute_match_row_classification_counts": dict(row_counts),
        "zero_minute_player_classification_counts": dict(player_counts),
        "mercato_source": {
            "artifact_run_id": 50378535617, "artifact_id": 17262093816,
            "rows": len(mercato),
            "genoa_rows": sum(norm(r.get("transfermarkt_club")) == norm("Genoa CFC") for r in mercato),
            "limitation": "Transfermarkt-derived movement candidates, not proof of FIGC registration or legal eligibility"
        },
        "first_appearance_source": {
            "file": "data/research/genoa_2023_24_first_serie_a_appearances_verified.csv",
            "limitation": "Missing register row is not interpreted as no appearance"
        },
        "season_zero_players": [
            {"player": r["player_name"], "bzzoiro_player_id": r["bzzoiro_player_id"],
             "mercato_status": r["mercato_status"], "mercato_directions": r["mercato_directions"],
             "first_appearance_register_status": r["first_appearance_register_status"]}
            for r in season_zero
        ],
        "safeguards": {"api_calls": False, "neon_writes": False, "training": False,
                       "odds": False, "h2h": False, "imputation": False}
    }
    (out / "genoa_zero_minutes_mercato_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
