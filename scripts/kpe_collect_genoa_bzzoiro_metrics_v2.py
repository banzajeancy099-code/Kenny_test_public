#!/usr/bin/env python3
"""Independent full Genoa 2023/24 Bzzoiro player-metrics collector.

Read-only: no database writes, no training, no odds/H2H requests.
Uses both configured Bzzoiro keys with per-request 401/403 failover.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
OUT = Path("artifacts/kpe_genoa_bzzoiro_metrics_v2")
TEAM_ID = int(os.getenv("BZZOIRO_GENOA_TEAM_ID", "59"))
LEAGUE_ID = 4
DATE_FROM = "2023-08-01"
DATE_TO = "2024-06-30"
EXPECTED_MATCHES = 38
PAGE_SIZE = 200
TIMEOUT = 30
PAUSE = float(os.getenv("BZZOIRO_PAUSE_SECONDS", "0.35"))

METRIC_ALIASES = {
    # Bzzoiro v2 native field names are listed first. Earlier aliases missed
    # these names and silently produced all-null columns in the CSV export.
    "minutes": ("minutes_played", "minutes", "games_minutes"),
    "rating": ("rating", "performance_rating", "games_rating"),
    "goals": ("goals", "goals_total"),
    "assists": ("goal_assist", "assists", "goal_assists"),
    "shots": ("total_shots", "shots", "shots_total"),
    "shots_on_target": ("shots_on_target", "on_target", "shots_on_goal", "shots_on"),
    "key_passes": ("key_pass", "key_passes", "shot_assists", "passes_key"),
    "passes_total": ("total_pass", "passes_total", "total_passes", "passes"),
    "passes_completed": ("accurate_pass", "passes_completed", "accurate_passes"),
    "tackles": ("total_tackle", "tackles", "total_tackles", "tackles_total"),
    "interceptions": ("interception", "interceptions", "tackles_interceptions"),
    "blocks": ("outfielder_block", "blocks", "shots_blocked"),
    "duels_won": ("duel_won", "duels_won", "total_duels_won"),
    "duels_lost": ("duel_lost", "duels_lost"),
    "aerial_duels_won": ("aerial_won", "aerial_duels_won"),
    "aerial_duels_lost": ("aerial_lost", "aerial_duels_lost"),
    "fouls_committed": ("fouls", "fouls_committed"),
    "fouls_drawn": ("was_fouled", "fouls_drawn"),
    "yellow_cards": ("yellow_card", "yellow_cards", "yellow"),
    "red_cards": ("red_card", "red_cards", "red"),
    "xg": ("expected_goals", "xg"),
    "xa": ("expected_assists", "xa", "xg_assisted"),
    "clearances": ("total_clearance", "clearances"),
    "recoveries": ("ball_recovery", "recoveries"),
    "dispossessed": ("dispossessed",),
    "possession_lost": ("possession_lost",),
    "errors_leading_to_goal": ("error_lead_to_a_goal", "errors_leading_to_goal"),
    "errors_leading_to_shot": ("error_lead_to_a_shot", "errors_leading_to_shot"),
    "big_chances_created": ("big_chance_created", "big_chances_created"),
    "big_chances_missed": ("big_chance_missed", "big_chances_missed"),
}

def scalar_flatten(value, prefix=""):
    out = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}_{key}" if prefix else str(key)
            if isinstance(item, dict):
                out.update(scalar_flatten(item, name))
            elif isinstance(item, (str, int, float, bool)) or item is None:
                out[name.casefold()] = item
    return out

def first_present(flat, aliases):
    for alias in aliases:
        key = alias.casefold()
        if key in flat and flat[key] is not None and flat[key] != "":
            return flat[key]
    return None

def rows_from(payload):
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("results", "players", "player_stats", "stats", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
            if isinstance(value, dict):
                for nested in ("results", "players", "player_stats", "stats"):
                    if isinstance(value.get(nested), list):
                        return [x for x in value[nested] if isinstance(x, dict)]
    return []

class BzzoiroClient:
    def __init__(self):
        self.keys = []
        for name in ("BZZOIRO_API_KEY_5", "BZZOIRO_API_KEY"):
            value = os.getenv(name, "").strip()
            if value and all(value != item[1] for item in self.keys):
                self.keys.append((name, value))
        if not self.keys:
            raise RuntimeError("Aucune clé Bzzoiro configurée.")
        self.active_key_name = self.keys[0][0]

    def get(self, path, params=None):
        query = urllib.parse.urlencode(params or {})
        url = BASE + "/" + path.lstrip("/")
        if query:
            url += "?" + query
        last_error = None
        for key_name, key in self.keys:
            req = urllib.request.Request(url, headers={
                "Authorization": "Token " + key,
                "Accept": "application/json",
                "User-Agent": "Kenny-KPE-Genoa-Collector/2.0",
            })
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, (dict, list)):
                    raise RuntimeError(f"Réponse JSON inattendue: {path}")
                self.active_key_name = key_name
                return payload
            except urllib.error.HTTPError as exc:
                last_error = exc
                # Try the other configured key for authentication/authorization
                # errors and rate limits. Never print credentials or response body.
                if exc.code in (401, 403, 429):
                    continue
                raise RuntimeError(f"HTTP {exc.code} sur {path}") from None
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                break
        if isinstance(last_error, urllib.error.HTTPError):
            raise RuntimeError(f"HTTP {last_error.code} sur {path} avec les clés configurées") from None
        raise RuntimeError(f"Échec réseau/JSON sur {path}: {type(last_error).__name__ if last_error else 'unknown'}")

    def list_events(self):
        all_rows, offset, expected, seen = [], 0, None, set()
        while True:
            payload = self.get("/events/", {
                "team_id": TEAM_ID, "league_id": LEAGUE_ID,
                "date_from": DATE_FROM, "date_to": DATE_TO,
                "status": "finished", "limit": PAGE_SIZE, "offset": offset,
            })
            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                raise RuntimeError("Réponse /events/ sans liste results exploitable.")
            count = payload.get("count")
            if not isinstance(count, int):
                raise RuntimeError("Réponse /events/ sans count entier.")
            if expected is None:
                expected = count
            elif expected != count:
                raise RuntimeError("Le count /events/ a changé pendant la pagination.")
            batch = payload["results"]
            if not batch and len(all_rows) < expected:
                raise RuntimeError("Pagination /events/ interrompue avant la fin.")
            for row in batch:
                if not isinstance(row, dict) or row.get("id") is None:
                    raise RuntimeError("Événement sans identifiant.")
                eid = str(row["id"])
                if eid in seen:
                    raise RuntimeError(f"Événement dupliqué: {eid}")
                seen.add(eid)
                all_rows.append(row)
            if len(all_rows) >= expected:
                break
            offset += len(batch)
            time.sleep(PAUSE)
        return all_rows

def safe_event_meta(event):
    def team(side):
        val = event.get(side + "_team")
        if isinstance(val, dict):
            return val.get("name") or ""
        return event.get(side + "_team_name") or val or ""
    return {
        "event_id": event.get("id"),
        "date": str(event.get("event_date") or event.get("date") or "")[:10],
        "home_team_id": event.get("home_team_id"),
        "away_team_id": event.get("away_team_id"),
        "home_team": team("home"),
        "away_team": team("away"),
        "league_id": event.get("league_id"),
        "status": event.get("status"),
    }

def player_identity(row):
    player = row.get("player") if isinstance(row.get("player"), dict) else {}
    pid = row.get("player_id") or player.get("id")
    name = row.get("player_name") or player.get("name") or row.get("name")
    team = row.get("team") if isinstance(row.get("team"), dict) else {}
    team_id = row.get("team_id") or team.get("id")
    return (str(pid) if pid is not None else None, name, team_id)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    client = BzzoiroClient()
    report = {
        "provider": "Bzzoiro API v2", "team": "Genoa", "team_id": TEAM_ID,
        "competition": "Serie A", "league_id": LEAGUE_ID, "season": "2023/24",
        "read_only": True, "database_writes": False, "training": False,
        "odds_requested": False, "h2h_requested": False,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "credential_names_configured": [name for name, _ in client.keys],
        "matches_expected": EXPECTED_MATCHES, "errors": [],
    }

    # Important: this copy deliberately bypasses /teams/, the route that
    # returned HTTP 401 in the previous run. It resolves fixtures directly
    # from /events/ using the previously recorded Genoa team ID.
    events = client.list_events()
    events = [e for e in events if e.get("league_id") in (None, LEAGUE_ID)]
    if len(events) != EXPECTED_MATCHES:
        raise RuntimeError(
            f"Arrêt avant collecte détaillée: {len(events)} matchs trouvés, "
            f"{EXPECTED_MATCHES} attendus. Vérifier l'identifiant d'équipe et la période."
        )
    for event in events:
        meta = safe_event_meta(event)
        if TEAM_ID not in (meta["home_team_id"], meta["away_team_id"]):
            raise RuntimeError(f"Événement {meta['event_id']} ne contient pas l'équipe {TEAM_ID}.")
        if meta["status"] not in ("finished", "FT", "full_time", None):
            raise RuntimeError(f"Événement non terminé: {meta['event_id']} / {meta['status']}")
        if not (DATE_FROM <= meta["date"] <= DATE_TO):
            raise RuntimeError(f"Date hors saison: {meta['event_id']} / {meta['date']}")

    raw_players, raw_match_stats, raw_lineups = [], [], []
    normalized = []
    unresolved_player_rows = []
    metric_counts = Counter()
    for index, event in enumerate(events, 1):
        eid = event["id"]
        meta = safe_event_meta(event)
        try:
            player_payload = client.get(f"/events/{eid}/player-stats/")
            time.sleep(PAUSE)
            match_payload = client.get(f"/events/{eid}/stats/")
            time.sleep(PAUSE)
            lineup_payload = client.get(f"/events/{eid}/lineups/")
            raw_players.append({**meta, "payload": player_payload})
            raw_match_stats.append({**meta, "payload": match_payload})
            raw_lineups.append({**meta, "payload": lineup_payload})

            for row in rows_from(player_payload):
                pid, name, row_team_id = player_identity(row)
                if row_team_id is not None and str(row_team_id) != str(TEAM_ID):
                    continue
                if row_team_id is None:
                    unresolved_player_rows.append({
                        **meta, "player_id": pid, "player_name": name,
                        "reason": "missing_team_id", "raw_player_row": row,
                    })
                    continue
                if pid is None and not name:
                    unresolved_player_rows.append({
                        **meta, "reason": "missing_player_identity",
                        "raw_player_row": row,
                    })
                    continue
                flat = scalar_flatten(row)
                out = {
                    **meta, "player_id": pid, "player_name": name,
                    "team_id": row_team_id,
                    "raw_player_row": row,
                }
                for metric, aliases in METRIC_ALIASES.items():
                    value = first_present(flat, aliases)
                    out[metric] = value
                    if value is not None:
                        metric_counts[metric] += 1
                normalized.append(out)
            print(f"[{index}/{EXPECTED_MATCHES}] match={eid}: player-stats/stats/lineups OK", flush=True)
        except Exception as exc:
            report["errors"].append({"event_id": eid, "error": str(exc)[:400]})
            print(f"[{index}/{EXPECTED_MATCHES}] match={eid}: ERROR {str(exc)[:220]}", flush=True)
        time.sleep(PAUSE)

    # Resolve missing player names from the same event's confirmed lineups and substitutes.
    # This is an event-scoped identity join; it does not rely on a name-only cross-season match.
    event_player_names = {}
    for pack in raw_lineups:
        event_id = str(pack.get("event_id"))
        sides = (pack.get("payload") or {}).get("lineups") or {}
        for side in ("home", "away"):
            squad = sides.get(side) or {}
            for group in ("players", "substitutes"):
                for person in squad.get(group) or []:
                    if person.get("id") is not None and person.get("name"):
                        event_player_names[(event_id, str(person["id"]))] = person["name"]
    for row in normalized:
        if not row.get("player_name") and row.get("player_id") is not None:
            resolved = event_player_names.get((str(row["event_id"]), str(row["player_id"])))
            if resolved:
                row["player_name"] = resolved
                row["identity_source"] = "same_match_lineup_or_substitutes"

    # Keep ambiguous provider fields separate rather than relabelling them.
    for row in normalized:
        raw = row.get("raw_player_row") or {}
        won, lost = raw.get("duel_won"), raw.get("duel_lost")
        if won is not None and lost is not None:
            row["duels_total_derived"] = won + lost
        aerial_won, aerial_lost = raw.get("aerial_won"), raw.get("aerial_lost")
        if aerial_won is not None and aerial_lost is not None:
            row["aerial_duels_total_derived"] = aerial_won + aerial_lost
        row["blocked_scoring_attempts"] = raw.get("blocked_scoring_attempt")
        row["bsd_rating"] = raw.get("bsd_rating")
        row["xgot_player_stats"] = raw.get("expected_goals_on_target")
        row["total_contest_unclassified"] = raw.get("total_contest")
        row["won_contest_unclassified"] = raw.get("won_contest")

    # Add per-player xG/xGOT totals from shotmaps when the provider supplies them.
    # Keep measured/estimated xG distinct; never turn missing values into zero.
    shotmap_rows = 0
    shotmap_totals = defaultdict(lambda: {"xg_measured": None, "xg_estimated": None, "xgot": None})
    for pack in raw_match_stats:
        payload = pack.get("payload")
        if not isinstance(payload, dict) or not isinstance(payload.get("shotmap"), list):
            continue
        for shot in payload["shotmap"]:
            if not isinstance(shot, dict) or str(shot.get("sit", "")).casefold() == "shootout":
                continue
            pid = shot.get("player_id")
            if pid is None:
                continue
            shotmap_rows += 1
            target = shotmap_totals[(str(pack["event_id"]), str(pid))]
            for source, dest in (("xg", "xg_measured" if shot.get("xg_estimated") is False else "xg_estimated" if shot.get("xg_estimated") is True else None), ("xgot", "xgot")):
                value = shot.get(source)
                if value is None or dest is None:
                    continue
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    continue
                target[dest] = (target[dest] or 0.0) + number

    # Attach shotmap totals only to matching event/player rows; preserve nulls.
    for row in normalized:
        values = shotmap_totals.get((str(row["event_id"]), str(row["player_id"]))) if row.get("player_id") else None
        if values:
            row.update(values)

    (OUT / "bzzoiro_player_stats_raw.json").write_text(json.dumps(raw_players, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "bzzoiro_match_stats_shotmap_raw.json").write_text(json.dumps(raw_match_stats, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "bzzoiro_lineups_raw.json").write_text(json.dumps(raw_lineups, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "unresolved_player_rows.json").write_text(json.dumps(unresolved_player_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "player_match_metrics.json").write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    if normalized:
        fields = sorted({key for row in normalized for key in row if key != "raw_player_row"})
        with (OUT / "player_match_metrics.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for row in normalized:
                writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in row.items() if k in fields})

    report.update({
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "credential_used_last": client.active_key_name,
        "matches_found": len(events),
        "player_stats_matches_captured": len(raw_players),
        "match_stats_matches_captured": len(raw_match_stats),
        "lineup_matches_captured": len(raw_lineups),
        "player_match_rows": len(normalized),
        "unresolved_player_rows_quarantined": len(unresolved_player_rows),
        "metric_non_null_row_counts": dict(metric_counts),
        "shotmap_shots_excluding_shootouts": shotmap_rows,
        "shotmap_player_match_pairs": len(shotmap_totals),
        "all_requested_metric_groups": {
            "defensive": ["interceptions", "tackles", "duels_won", "duels_total", "blocks"],
            "offensive": ["shots", "shots_on_target", "key_passes", "dribbles_attempted", "dribbles_successful", "goals", "assists"],
            "advanced": ["xg", "xa", "xg_measured", "xg_estimated", "xgot"],
            "context": ["minutes", "rating", "passes_total", "passes_completed", "fouls_committed", "fouls_drawn", "yellow_cards", "red_cards"],
        },
        "missing_values_policy": "null_preserved_never_zero_filled",
        "status": "COMPLETE_RAW_CAPTURE_REQUIRES_IDENTITY_AND_COVERAGE_AUDIT" if len(raw_players) == EXPECTED_MATCHES and len(raw_match_stats) == EXPECTED_MATCHES and len(raw_lineups) == EXPECTED_MATCHES and not report["errors"] else "PARTIAL_OR_FAILED",
    })
    (OUT / "collection_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"].startswith("COMPLETE") else 2

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        OUT.mkdir(parents=True, exist_ok=True)
        failure = {
            "status": "FAILED_BEFORE_OR_DURING_COLLECTION",
            "error": str(exc)[:800],
            "team_id": TEAM_ID, "league_id": LEAGUE_ID,
            "season": "2023/24", "read_only": True,
            "database_writes": False, "training": False,
            "odds_requested": False, "h2h_requested": False,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }
        (OUT / "failure_report.json").write_text(json.dumps(failure, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(failure, ensure_ascii=False, indent=2))
        raise
