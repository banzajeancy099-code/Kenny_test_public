#!/usr/bin/env python3
"""Read-only Bzzoiro MLS archive collector. No odds, H2H, training or DB writes."""
from __future__ import annotations
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
LEAGUE_ID = 18
SEASONS = [
    {"year": 2023, "season_id": 161},
    {"year": 2024, "season_id": 160},
    {"year": 2025, "season_id": 159},
]
OUT = Path("artifacts/bzzoiro_mls_2023_2025")
PAUSE = float(os.getenv("BZZOIRO_PAUSE_SECONDS", "0.25"))
TIMEOUT = 40

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

def get_json(path, params=None):
    token = os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
    if not token:
        raise RuntimeError("Secret Bzzoiro absent (BZZOIRO_API_KEY_5/BZZOIRO_API_KEY).")
    query = urllib.parse.urlencode(params or {})
    url = BASE + path + (("?" + query) if query else "")
    for attempt in range(8):
        req = urllib.request.Request(url, headers={
            "Authorization": "Token " + token,
            "Accept": "application/json",
            "User-Agent": "Kenny-MLS-Archive/1.0",
        })
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                payload = json.loads(response.read().decode("utf-8"))
            time.sleep(PAUSE)
            return payload
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                retry = exc.headers.get("Retry-After") if exc.headers else None
                try: delay = max(1, min(3600, int(float(retry)))) if retry else 2 ** attempt
                except (TypeError, ValueError): delay = 2 ** attempt
                # Daily quota exhaustion should stop rather than sleep for hours.
                try:
                    body = exc.read().decode("utf-8", "replace")
                except Exception:
                    body = ""
                if "taster_exhausted" in body or delay > 300:
                    raise RuntimeError("Quota journalière Bzzoiro épuisée; arrêt sûr, reprendre plus tard.") from None
                time.sleep(delay)
                continue
            if exc.code in (401, 402, 403):
                raise RuntimeError(f"Bzzoiro HTTP {exc.code} sur {path}; accès/abonnement à vérifier.") from None
            if exc.code >= 500 and attempt < 7:
                time.sleep(min(60, 2 ** attempt)); continue
            raise RuntimeError(f"Bzzoiro HTTP {exc.code} sur {path}.") from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt == 7:
                raise RuntimeError(f"Erreur réseau/JSON sur {path}: {type(exc).__name__}") from None
            time.sleep(min(30, 2 ** attempt))
    raise RuntimeError("Échec Bzzoiro après tentatives.")

def list_events(season_id):
    all_rows, offset, expected, seen = [], 0, None, set()
    while True:
        payload = get_json("/events/", {
            "league_id": LEAGUE_ID, "season_id": season_id,
            "status": "finished", "limit": 200, "offset": offset,
        })
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list) or not isinstance(payload.get("count"), int):
            raise RuntimeError(f"Réponse /events/ invalide pour season_id={season_id}.")
        if expected is None: expected = payload["count"]
        elif expected != payload["count"]: raise RuntimeError("Le count a changé pendant la pagination.")
        batch = payload["results"]
        if not batch and len(all_rows) < expected: raise RuntimeError("Pagination interrompue.")
        for row in batch:
            if not isinstance(row, dict) or row.get("id") is None: raise RuntimeError("Match sans identifiant.")
            eid = str(row["id"])
            if eid in seen: raise RuntimeError(f"Match dupliqué: {eid}")
            seen.add(eid); all_rows.append(row)
        if len(all_rows) == expected: return all_rows
        offset += len(batch)

def rows_from(payload):
    if isinstance(payload, list): return [r for r in payload if isinstance(r, dict)]
    if isinstance(payload, dict):
        for key in ("results", "players", "player_stats", "stats", "data"):
            value = payload.get(key)
            if isinstance(value, list): return [r for r in value if isinstance(r, dict)]
            if isinstance(value, dict):
                for nested in ("results", "players", "player_stats", "stats"):
                    if isinstance(value.get(nested), list): return [r for r in value[nested] if isinstance(r, dict)]
    return []

def flatten(row, prefix=""):
    out = {}
    if isinstance(row, dict):
        for k, v in row.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict): out.update(flatten(v, key))
            elif isinstance(v, list): out[key] = json.dumps(v, ensure_ascii=False)
            else: out[key] = v
    return out

def write_csv(path, rows):
    if not rows: return
    keys = sorted({k for row in rows for k in row.keys()})
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

def collect(season):
    year, sid = season["year"], season["season_id"]
    dest = OUT / str(year)
    dest.mkdir(parents=True, exist_ok=True)
    events = list_events(sid)
    # Strictly retain the requested competition and season; no fuzzy date guessing.
    invalid = [e for e in events if e.get("league_id") != LEAGUE_ID or (e.get("season_id") is not None and e.get("season_id") != sid)]
    if invalid:
        raise RuntimeError(f"{len(invalid)} événements ne portent pas les IDs MLS/saison attendus.")
    dump(dest / "matches.json", events)
    player_rows, match_stats, lineups, errors = [], [], [], []
    for i, event in enumerate(events, 1):
        eid = event["id"]
        pack = {"event_id": eid, "date": event.get("event_date") or event.get("date"),
                "season_id": sid, "league_id": LEAGUE_ID}
        for endpoint, target in (("player-stats", player_rows), ("stats", match_stats), ("lineups", lineups)):
            try:
                payload = get_json(f"/events/{eid}/{endpoint}/")
                dump(dest / "raw" / f"{eid}_{endpoint}.json", payload)
                if endpoint == "player-stats":
                    for row in rows_from(payload):
                        flat = flatten(row)
                        flat.update(pack)
                        flat["raw_player_row"] = json.dumps(row, ensure_ascii=False)
                        target.append(flat)
                else:
                    target.append({**pack, "payload": json.dumps(payload, ensure_ascii=False)})
            except Exception as exc:
                errors.append({**pack, "endpoint": endpoint, "error": str(exc)[:500]})
                if "Quota journalière" in str(exc): raise
        dump(dest / "checkpoint.json", {
            "year": year, "season_id": sid, "league_id": LEAGUE_ID,
            "matches_total": len(events), "matches_processed": i,
            "player_match_rows": len(player_rows), "errors": errors,
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        })
        if i % 25 == 0: print(f"MLS {year}: {i}/{len(events)} matchs traités", flush=True)
    write_csv(dest / "player_match_stats.csv", player_rows)
    write_csv(dest / "team_match_stats.csv", match_stats)
    write_csv(dest / "lineups.csv", lineups)
    coverage = {
        "provider": "Bzzoiro API v2", "league": "MLS", "league_id": LEAGUE_ID,
        "season_year": year, "season_id": sid,
        "finished_matches": len(events), "player_match_rows": len(player_rows),
        "player_rows_with_minutes": sum(r.get("minutes_played") not in (None, "") for r in player_rows),
        "player_rows_with_player_id": sum(r.get("player_id") not in (None, "") for r in player_rows),
        "lineup_payloads": len(lineups), "team_stats_payloads": len(match_stats),
        "errors": errors, "status": "RAW_CAPTURE_REQUIRES_AUDIT" if not errors else "PARTIAL_REQUIRES_RETRY",
        "read_only": True, "training": False, "database_writes": False,
        "odds_requested": False, "h2h_requested": False,
        "missing_values_policy": "preserve source values; never fill missing with zero",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    dump(dest / "coverage_report.json", coverage)
    return coverage

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summaries = []
    for season in SEASONS:
        print(f"Début MLS {season['year']} (season_id={season['season_id']})", flush=True)
        summaries.append(collect(season))
    dump(OUT / "manifest.json", {
        "provider": "Bzzoiro API v2", "competition": "MLS", "league_id": LEAGUE_ID,
        "seasons": summaries, "read_only": True, "training": False,
        "database_writes": False, "odds_requested": False, "h2h_requested": False,
    })
    print(json.dumps(summaries, ensure_ascii=False, indent=2), flush=True)

if __name__ == "__main__":
    try: main()
    except Exception as exc:
        dump(OUT / "failure_report.json", {
            "status": "STOPPED_WITHOUT_TRAINING_OR_DB_WRITES",
            "error": str(exc)[:1000], "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        })
        print(f"COLLECTOR_STOPPED: {exc}", file=sys.stderr, flush=True)
        raise
