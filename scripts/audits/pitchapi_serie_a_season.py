#!/usr/bin/env python3
"""Read-only PitchAPI Serie A season collector. No odds/H2H endpoints are called."""
from __future__ import annotations
import csv, hashlib, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.pitchapi.dev/v1"
SEASON = os.getenv("PITCHAPI_SEASON", "2025/2026")
OUT = Path(os.getenv("PITCHAPI_OUTPUT_DIR", "pitchapi_serie_a_2025_26"))
KEY = os.getenv("PITCHAPI_API_KEY") or os.getenv("PITCHAPI_KEY") or os.getenv("PITCHAPI_SECRET")
if not KEY:
    print("ERROR: missing PitchAPI key. Set PITCHAPI_API_KEY (or PITCHAPI_KEY).", file=sys.stderr)
    sys.exit(2)
HEADERS = {"X-API-KEY": KEY, "Accept": "application/json", "User-Agent": "Kenny-PitchAPI-archive/1.0"}

def get_json(path: str, params: dict | None = None):
    url = BASE + path + (("?" + urlencode(params)) if params else "")
    for attempt in range(5):
        req = Request(url, headers=HEADERS)
        try:
            with urlopen(req, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
                if "error" in payload:
                    raise RuntimeError(f"PitchAPI error: {payload['error']}")
                if "data" not in payload:
                    raise RuntimeError("Unexpected PitchAPI response: missing data envelope")
                return payload["data"]
        except HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:1000]
            if exc.code == 429 and attempt < 4:
                wait = int(exc.headers.get("Retry-After", "3"))
                print(f"Rate limited; waiting {wait}s (attempt {attempt+1}/5)")
                time.sleep(max(1, wait))
                continue
            raise RuntimeError(f"HTTP {exc.code} for {path}: {body}") from exc
        except URLError as exc:
            if attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"Network error for {path}: {exc}") from exc
    raise RuntimeError("Retry limit reached")

def as_list(value):
    return value if isinstance(value, list) else []

def getv(obj, *keys):
    if not isinstance(obj, dict): return None
    for key in keys:
        value = obj.get(key)
        if value is not None: return value
    return None

def team_name(value):
    if isinstance(value, dict):
        return getv(value, "name", "display_name", "short_name")
    return value

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    catalogue = get_json("/leagues")
    leagues = as_list(getv(catalogue, "leagues", "items", "results"))
    if not leagues and isinstance(catalogue, list): leagues = catalogue
    candidates = []
    for league in leagues:
        name = str(getv(league, "name", "title") or "").strip().lower()
        country = getv(league, "country", "country_name")
        country_name = str(getv(country, "name", "title") if isinstance(country, dict) else country or "").strip().lower()
        country_code = str(getv(league, "country_code", "countryCode", "code") or "").strip().upper()
        if name == "serie a" and (country_name in ("italy", "italie", "italia") or country_code in ("ITA", "IT")):
            candidates.append(league)
    if len(candidates) != 1:
        # Keep diagnostic catalogue without exposing credentials.
        (OUT / "league_catalogue.json").write_text(json.dumps(catalogue, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError(f"Expected exactly one Italy Serie A league, found {len(candidates)}. Inspect league_catalogue.json.")
    league = candidates[0]
    league_id = getv(league, "id")
    if not league_id:
        raise RuntimeError("Serie A catalogue entry has no id")
    print(f"Resolved Italy Serie A: {league_id}; requested season: {SEASON}")
    data = get_json(f"/leagues/{league_id}/matches", {"season": SEASON, "status": "all"})
    matches = as_list(getv(data, "matches", "items", "results"))
    if not matches:
        raise RuntimeError("PitchAPI returned zero matches; no empty archive will be presented as a successful collection.")
    raw = {"source": "PitchAPI", "endpoint": f"/leagues/{league_id}/matches", "query": {"season": SEASON, "status": "all"}, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(), "league": league, "data": data}
    raw_path = OUT / "serie_a_2025_26_matches_raw.json"
    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["match_id","season","league_id","round","matchday","date","time_utc","kickoff_utc","status","home_team_id","home_team","away_team_id","away_team","score_home","score_away","venue","referee","source"]
    rows = []
    for m in matches:
        home = getv(m, "home_team", "home")
        away = getv(m, "away_team", "away")
        rows.append({
            "match_id": getv(m, "id", "match_id"), "season": SEASON,
            "league_id": league_id, "round": getv(m, "round", "round_name", "stage"),
            "matchday": getv(m, "matchday", "round_number", "week"),
            "date": getv(m, "date", "match_date"),
            "time_utc": getv(m, "time_utc", "kickoff_utc", "datetime_utc"),
            "kickoff_utc": getv(m, "kickoff_utc", "time_utc", "datetime_utc"),
            "status": getv(m, "status", "match_status"),
            "home_team_id": getv(home, "id") if isinstance(home, dict) else getv(m, "home_team_id"),
            "home_team": team_name(home) or getv(m, "home_team_name"),
            "away_team_id": getv(away, "id") if isinstance(away, dict) else getv(m, "away_team_id"),
            "away_team": team_name(away) or getv(m, "away_team_name"),
            "score_home": getv(m, "score_home", "home_score"),
            "score_away": getv(m, "score_away", "away_score"),
            "venue": getv(m, "venue", "stadium"),
            "referee": getv(m, "referee"),
            "source": "PitchAPI"
        })
    csv_path = OUT / "serie_a_2025_26_matches.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    statuses = {}
    for row in rows:
        status = str(row["status"] or "NULL")
        statuses[status] = statuses.get(status, 0) + 1
    manifest = {
        "source": "PitchAPI", "season": SEASON, "league_id": league_id,
        "league_name": getv(league, "name"), "country": "Italy",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_status": "all", "returned_match_rows": len(rows),
        "unique_match_ids": len({r["match_id"] for r in rows if r["match_id"]}),
        "duplicate_match_ids": len([r["match_id"] for r in rows if r["match_id"]]) - len({r["match_id"] for r in rows if r["match_id"]}),
        "status_counts": statuses,
        "raw_json": raw_path.name, "normalized_csv": csv_path.name,
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (raw_path, csv_path)},
        "limitations": ["PitchAPI fixture listing is not evidence of the first official announcement.", "UTC timestamps are not converted to Europe/Rome.", "No H2H or odds endpoint was requested.", "Collection is exploratory and not certified for KTE training."]
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"season": SEASON, "league_id": league_id, "rows": len(rows), "unique_match_ids": manifest["unique_match_ids"], "duplicates": manifest["duplicate_match_ids"], "status_counts": statuses, "output": str(OUT)}, ensure_ascii=False))
    if manifest["duplicate_match_ids"]:
        raise RuntimeError("Duplicate match IDs detected; inspect output before using it.")
if __name__ == "__main__":
    main()
