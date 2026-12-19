from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from kenny_player_evaluation.bzzoiro_client import BzzoiroClient


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def team_norm(value):
    if isinstance(value, dict):
        value = value.get("name") or value.get("team_name") or ""
    tokens = norm(value).split()
    # Explicit, conservative aliases for the two clubs in this audit.
    tokens = [x for x in tokens if x not in {"fc", "cf", "cfc", "ssc", "calcio"}]
    result = " ".join(tokens)
    aliases = {"genoa c f c": "genoa", "napoli fc": "napoli"}
    return aliases.get(result, result)


def date_part(value):
    return str(value or "")[:10]


def player_obj(item):
    if not isinstance(item, dict):
        return {}
    p = item.get("player") if isinstance(item.get("player"), dict) else {}
    return {
        "id": item.get("player_id", item.get("id", p.get("id"))),
        "name": item.get("player_name", item.get("name", p.get("name"))),
    }


def side_lists(block):
    if not isinstance(block, dict):
        return [], []
    starters, bench = [], []
    starter_keys = (
        "starting", "starting_xi", "starting_players", "starting_eleven",
        "startXI", "startingXI", "xi", "lineup",
    )
    bench_keys = ("substitutes", "subs", "bench", "substitute_players")
    for key in starter_keys:
        if isinstance(block.get(key), list):
            starters = [player_obj(x) for x in block[key]]
            break
    for key in bench_keys:
        if isinstance(block.get(key), list):
            bench = [player_obj(x) for x in block[key]]
            break
    if not starters and not bench and isinstance(block.get("players"), list):
        for item in block["players"]:
            if not isinstance(item, dict):
                continue
            p = player_obj(item)
            is_sub = (
                item.get("is_substitute") is True
                or item.get("substitute") is True
                or item.get("type") in ("substitute", "bench")
            )
            (bench if is_sub else starters).append(p)
    return starters, bench


def lineup_blocks(payload):
    if not isinstance(payload, dict):
        return {}
    blocks = payload.get("lineups")
    if isinstance(blocks, dict):
        return blocks
    # Some provider payloads place the two team blocks at the root.
    if isinstance(payload.get("home"), dict) and isinstance(payload.get("away"), dict):
        return {"home": payload["home"], "away": payload["away"]}
    return {}


def incident_rows(payload):
    if not isinstance(payload, dict):
        return None
    for key in ("incidents", "results", "events"):
        if isinstance(payload.get(key), list):
            return payload[key]
    return None


def incident_players(payload):
    rows = incident_rows(payload)
    if rows is None:
        return set(), set(), False, "No recognized incident list"
    incoming, outgoing = set(), set()
    typed_rows = 0
    for ev in rows:
        if not isinstance(ev, dict):
            continue
        kind = norm(
            ev.get("type") or ev.get("incident_type") or ev.get("event_type")
            or ev.get("category") or ev.get("kind") or ""
        )
        if kind:
            typed_rows += 1
        if "sub" not in kind and kind not in {"player change", "player change"}:
            continue

        # Bzzoiro's observed schema uses player_in/player_out as short-name
        # strings and player_in_id/player_out_id as provider-local IDs.
        # Keep those fields separate: never treat a display name as an ID.
        out_name = ev.get("player_out") or ev.get("player_off") or ev.get("outgoing_player")
        in_name = ev.get("player_in") or ev.get("player_on") or ev.get("incoming_player")
        out_id = (
            ev.get("player_out_id") or ev.get("player_off_id")
            or ev.get("outgoing_player_id") or ev.get("player_id")
        )
        in_id = (
            ev.get("player_in_id") or ev.get("player_on_id")
            or ev.get("incoming_player_id") or ev.get("related_player_id")
        )
        out_obj = ev.get("player_out") if isinstance(ev.get("player_out"), dict) else {}
        in_obj = ev.get("player_in") if isinstance(ev.get("player_in"), dict) else {}
        outp = {
            "id": out_id or out_obj.get("id"),
            "name": out_name if isinstance(out_name, str) else out_obj.get("name"),
        }
        inp = {
            "id": in_id or in_obj.get("id"),
            "name": in_name if isinstance(in_name, str) else in_obj.get("name"),
        }
        for p, target in ((outp, outgoing), (inp, incoming)):
            if p.get("id") is not None:
                target.add("id:" + str(p["id"]))
            if p.get("name"):
                target.add("name:" + norm(p["name"]))

    # An explicitly present empty list is a valid empty incident feed.
    # A non-empty feed must expose typed events before absence of a sub can
    # be used as evidence that a player did not enter.
    structurally_valid = len(rows) == 0 or typed_rows == len([x for x in rows if isinstance(x, dict)])
    return incoming, outgoing, structurally_valid, (
        "empty incident list" if not rows else
        "typed incident feed" if structurally_valid else
        "incident schema not recognized"
    )


def event_names(event):
    home = event.get("home_team_name", event.get("home_team", event.get("home")))
    away = event.get("away_team_name", event.get("away_team", event.get("away")))
    return team_norm(home), team_norm(away)


def event_date(event):
    return date_part(event.get("event_date", event.get("date", event.get("datetime", ""))))


def map_event(fixture, event_index):
    fdate = date_part(fixture.get("date"))
    home = team_norm(fixture.get("home_team"))
    away = team_norm(fixture.get("away_team"))
    exact = event_index.get((fdate, home, away), [])
    if len(exact) == 1:
        return exact[0], "exact_date_and_teams"
    if len(exact) > 1:
        return None, "ambiguous_exact_match"

    # A one-day tolerance is used only when both normalized team names and
    # home/away orientation match uniquely (UTC/local-date boundary).
    try:
        base = date.fromisoformat(fdate)
    except ValueError:
        return None, "invalid_fixture_date"
    nearby = []
    for delta in (-1, 1):
        key = ((base + timedelta(days=delta)).isoformat(), home, away)
        nearby.extend(event_index.get(key, []))
    unique = {str(row.get("id")): row for row in nearby}
    if len(unique) == 1:
        return next(iter(unique.values())), "same_teams_date_plus_minus_1_day"
    if len(unique) > 1:
        return None, "ambiguous_nearby_date"
    return None, "no_exact_or_nearby_match"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--raw-player-stats", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    fixtures = read_json(args.fixtures)
    raw = read_json(args.raw_player_stats)

    candidates_by_fixture = {}
    for pack in raw:
        api_fid = str(pack.get("fixture_id"))
        payload = pack.get("payload") or {}
        for team_block in payload.get("response", []) or []:
            team = team_block.get("team") or {}
            if team_norm(team.get("name")) != "genoa":
                continue
            for pb in team_block.get("players", []) or []:
                player = pb.get("player") or {}
                stats_list = pb.get("statistics") or []
                games = (stats_list[0].get("games") or {}) if stats_list else {}
                if games.get("substitute") is True and games.get("minutes") is None:
                    candidates_by_fixture.setdefault(api_fid, []).append({
                        "api_fixture_id": api_fid,
                        "api_player_id": player.get("id"),
                        "player_name": player.get("name"),
                        "minutes": None,
                        "substitute": True,
                    })

    candidates = [row for rows in candidates_by_fixture.values() for row in rows]
    client = BzzoiroClient()
    team_candidates = client.find_team_candidates("Genoa")
    eligible = []
    for team in team_candidates:
        tid = team.get("id")
        if isinstance(tid, int):
            events = client.list_team_matches(tid, 4, "2023-08-01", "2024-06-30")
            if events:
                eligible.append((team, events))
    if len(eligible) != 1:
        raise RuntimeError(
            "Équipe Genoa/Serie A non résolue sans ambiguïté: "
            + str(len(eligible)) + " candidat(s) avec matchs."
        )

    _, bzz_events = eligible[0]
    event_index = {}
    for ev in bzz_events:
        key = (event_date(ev), *event_names(ev))
        event_index.setdefault(key, []).append(ev)

    lineups_saved, incidents_saved, report, failures = [], [], [], []
    mapped_fixtures = 0

    for i, fixture in enumerate(fixtures, 1):
        api_fid = str(fixture["fixture_id"])
        fixture_candidates = candidates_by_fixture.get(api_fid, [])
        event, mapping_method = map_event(fixture, event_index)

        if event is None:
            failures.append({
                "api_fixture_id": api_fid,
                "mapping_key": [
                    date_part(fixture.get("date")),
                    team_norm(fixture.get("home_team")),
                    team_norm(fixture.get("away_team")),
                ],
                "matches_found": 0,
                "mapping_reason": mapping_method,
                "error": "Bzzoiro match mapping unresolved",
            })
            for candidate in fixture_candidates:
                report.append({
                    **candidate,
                    "bzzoiro_event_id": None,
                    "lineup_status": None,
                    "verdict": "UNRESOLVED",
                    "reason": "match_mapping_unresolved:" + mapping_method,
                    "identity_crosswalk": "not_attempted",
                })
            continue

        mapped_fixtures += 1
        bzz_id = str(event["id"])
        try:
            lu = client.get(f"/events/{bzz_id}/lineups/")
            inc = client.get(f"/events/{bzz_id}/incidents/")
            lineups_saved.append({
                "api_fixture_id": api_fid, "bzzoiro_event_id": bzz_id, "payload": lu
            })
            incidents_saved.append({
                "api_fixture_id": api_fid, "bzzoiro_event_id": bzz_id, "payload": inc
            })

            status = str(lu.get("lineup_status") or "").casefold()
            confirmed = status in {"confirmed", "complete", "completed"}
            blocks = lineup_blocks(lu)
            incoming, outgoing, incident_ok, incident_note = incident_players(inc)

            for candidate in fixture_candidates:
                name_key = "name:" + norm(candidate["player_name"])
                matches_in_lineup = []
                if confirmed:
                    for side in ("home", "away"):
                        block = blocks.get(side)
                        if not isinstance(block, dict):
                            continue
                        starters, bench = side_lists(block)
                        all_players = starters + bench
                        found = [p for p in all_players if norm(p.get("name")) == norm(candidate["player_name"])]
                        if len(found) == 1:
                            matches_in_lineup.append((side, starters, bench))
                        elif len(found) > 1:
                            matches_in_lineup.append((side, starters, bench, "duplicate_player"))
                if not confirmed:
                    verdict, reason = "LINEUP_UNAVAILABLE", "lineup_not_explicitly_confirmed"
                elif len(matches_in_lineup) != 1 or len(matches_in_lineup[0]) > 3:
                    verdict, reason = "UNRESOLVED", "player_not_found_uniquely_in_confirmed_lineup"
                else:
                    side, starters, bench = matches_in_lineup[0]
                    bench_players = [
                        p for p in bench
                        if norm(p.get("name")) == norm(candidate["player_name"])
                    ]
                    bench_match = len(bench_players) == 1
                    bzz_player_id = bench_players[0].get("id") if bench_match else None
                    incoming_match = (
                        name_key in incoming
                        or (bzz_player_id is not None and "id:" + str(bzz_player_id) in incoming)
                    )
                    if not bench_match:
                        verdict, reason = "UNRESOLVED", "player_not_on_confirmed_bench_or_duplicate"
                    elif incoming_match:
                        verdict, reason = "SUBSTITUTE_ENTERED", "incoming_substitution_incident_found_by_name_or_bzzoiro_id"
                    elif not incident_ok:
                        verdict, reason = "UNRESOLVED", "incident_feed_not_structurally_valid"
                    else:
                        # Candidate, not confirmed: cross-provider identity is
                        # still based on normalized names, never assumed IDs.
                        verdict, reason = "UNUSED_SUBSTITUTE_CANDIDATE", (
                            "confirmed_bench_and_no_incoming_incident; identity_review_required"
                        )

                side_value = matches_in_lineup[0][0] if len(matches_in_lineup) == 1 else None
                report.append({
                    **candidate,
                    "bzzoiro_event_id": bzz_id,
                    "mapping_method": mapping_method,
                    "lineup_status": status or None,
                    "bzzoiro_side": side_value,
                    "bench_name_match": bool(
                        len(matches_in_lineup) == 1
                        and any(norm(p.get("name")) == norm(candidate["player_name"])
                                for p in matches_in_lineup[0][2])
                    ),
                    "substitution_incoming_name_match": name_key in incoming,
                    "bzzoiro_player_id_match": bool(
                        len(matches_in_lineup) == 1
                        and any(
                            p.get("id") is not None and "id:" + str(p.get("id")) in incoming
                            for p in matches_in_lineup[0][2]
                            if norm(p.get("name")) == norm(candidate["player_name"])
                        )
                    ),
                    "incident_feed_valid": incident_ok,
                    "incident_feed_note": incident_note,
                    "verdict": verdict,
                    "reason": reason,
                    "identity_crosswalk": "exact normalized name; provider IDs not assumed equivalent",
                })
        except Exception as exc:
            failures.append({
                "api_fixture_id": api_fid,
                "bzzoiro_event_id": bzz_id,
                "error": str(exc)[:500],
            })
            for candidate in fixture_candidates:
                report.append({
                    **candidate,
                    "bzzoiro_event_id": bzz_id,
                    "verdict": "UNRESOLVED",
                    "reason": "endpoint_or_payload_error:" + str(exc)[:250],
                    "identity_crosswalk": "not_verified",
                })

        print(f"[{i}/{len(fixtures)}] API fixture={api_fid}; Bzzoiro event={bzz_id}")
        time.sleep(0.2)

    (out / "bzzoiro_lineups_raw.json").write_text(
        json.dumps(lineups_saved, ensure_ascii=False, indent=2)
    )
    (out / "bzzoiro_incidents_raw.json").write_text(
        json.dumps(incidents_saved, ensure_ascii=False, indent=2)
    )
    (out / "missing_minutes_280_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )

    counts = {}
    for row in report:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1

    summary = {
        "provider": "Bzzoiro",
        "api_fixtures_expected": len(fixtures),
        "bzzoiro_events_available": len(bzz_events),
        "fixtures_mapped": mapped_fixtures,
        "lineups_captured": len(lineups_saved),
        "incidents_captured": len(incidents_saved),
        "api_football_missing_minute_candidates": len(candidates),
        "audit_rows": len(report),
        "unaccounted_candidates": len(candidates) - len(report),
        "verdict_counts": counts,
        "failures": failures,
        "odds_requested": False,
        "h2h_requested": False,
        "database_writes": False,
        "model_training": False,
        "note": (
            "All missing-minute candidates are retained in the report. "
            "A one-day date tolerance is accepted only with unique exact normalized "
            "home/away team names. Name-based player matches remain provisional; "
            "UNUSED_SUBSTITUTE_CANDIDATE is not a confirmed identity verdict."
        ),
    }
    summary["status"] = (
        "CAPTURE_COMPLETE_REQUIRES_IDENTITY_REVIEW"
        if not failures and len(report) == len(candidates)
        and summary["unaccounted_candidates"] == 0
        else "PARTIAL_OR_UNRESOLVED"
    )
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2)
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if failures or summary["unaccounted_candidates"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
