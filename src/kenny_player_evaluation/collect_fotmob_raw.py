from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://www.fotmob.com/api/data"
LEAGUE_ID = 55  # Serie A
SEASON = "2023/2024"
TEAM = "Genoa"
OUT = Path("data/player_evaluation/external/fotmob_genoa_2023_24")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Kenny-KPE-research/1.0)",
    "Accept": "application/json",
    "Referer": "https://www.fotmob.com/",
}

def get_json(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=40) as response:
        return json.loads(response.read().decode("utf-8"))

def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)

def first_text(obj, keys):
    for key in keys:
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            for nested in ("name", "title", "shortName"):
                if isinstance(value.get(nested), str):
                    return value[nested]
    return ""

def fixture_date(obj):
    candidates = [obj.get("utcTime"), obj.get("date"), obj.get("kickoff"), obj.get("matchDate")]
    status = obj.get("status")
    if isinstance(status, dict):
        candidates += [status.get("utcTime"), status.get("date")]
    for value in candidates:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000 if value > 10**11 else value, timezone.utc).date().isoformat()
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
            except ValueError:
                if re.match(r"^\d{4}-\d{2}-\d{2}", value):
                    return value[:10]
    return ""

def fixtures_from(payload):
    found = {}
    for item in walk(payload):
        home = item.get("home") or item.get("homeTeam")
        away = item.get("away") or item.get("awayTeam")
        if not isinstance(home, dict) or not isinstance(away, dict):
            continue
        match_id = item.get("id") or item.get("matchId")
        if match_id is None or not str(match_id).isdigit():
            continue
        home_name = first_text({"x": home}, ["x"])
        away_name = first_text({"x": away}, ["x"])
        date = fixture_date(item)
        if not home_name or not away_name or not date:
            continue
        if TEAM.casefold() not in (home_name.casefold(), away_name.casefold()):
            continue
        found[str(match_id)] = {
            "match_id": str(match_id), "date": date,
            "home": home_name, "away": away_name,
            "league_id": LEAGUE_ID, "season": SEASON,
            "source": "FotMob", "source_url": f"https://www.fotmob.com/match/{match_id}",
        }
    return sorted(found.values(), key=lambda x: (x["date"], x["match_id"]))

def locate_player_stats(payload):
    for obj in walk(payload):
        value = obj.get("playerStats")
        if isinstance(value, dict) and value:
            return value
    return {}

def flatten_player_stats(player):
    result = {}
    groups = player.get("stats")
    if not isinstance(groups, list):
        return result
    for group in groups:
        if not isinstance(group, dict):
            continue
        entries = group.get("stats")
        if isinstance(entries, dict):
            for label, record in entries.items():
                if not isinstance(record, dict):
                    continue
                stat = record.get("stat") if isinstance(record.get("stat"), dict) else record
                if not isinstance(stat, dict):
                    continue
                result[str(label)] = {
                    "value": stat.get("value"),
                    "total": stat.get("total"),
                    "key": record.get("key", stat.get("key")),
                    "group": group.get("title") or group.get("key"),
                }
        elif isinstance(entries, list):
            for record in entries:
                if not isinstance(record, dict):
                    continue
                label = record.get("title") or record.get("name") or record.get("key")
                stat = record.get("stat") if isinstance(record.get("stat"), dict) else record
                if label:
                    result[str(label)] = {
                        "value": stat.get("value"),
                        "total": stat.get("total"),
                        "key": record.get("key"),
                        "group": group.get("title") or group.get("key"),
                    }
    return result

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    observed_at = datetime.now(timezone.utc).isoformat()
    league_url = f"{BASE}/leagues?id={LEAGUE_ID}&season={urllib.parse.quote(SEASON, safe='/')}"
    report = {
        "provider": "FotMob", "team": TEAM, "league": "Serie A",
        "fotmob_league_id": LEAGUE_ID, "season": SEASON,
        "observed_at": observed_at, "league_url": league_url,
        "expected_team_matches": 38, "matches_found": 0,
        "matches_downloaded": 0, "player_match_rows": 0,
        "failures": [], "status": "IN_PROGRESS",
        "important": "Raw source capture only; no Bzzoiro rows overwritten; no null converted to zero.",
    }
    payload = get_json(league_url)
    (OUT / "league_raw.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    matches = fixtures_from(payload)
    report["matches_found"] = len(matches)
    (OUT / "fixtures_genoa.json").write_text(json.dumps(matches, ensure_ascii=False, indent=2), encoding="utf-8")

    normalized = []
    for match in matches:
        match_id = match["match_id"]
        url = f"{BASE}/matchDetails?matchId={match_id}"
        try:
            detail = get_json(url)
            raw_path = OUT / "matches" / f"{match_id}.json"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")
            players = locate_player_stats(detail)
            for key, player in players.items():
                if not isinstance(player, dict):
                    continue
                stats = flatten_player_stats(player)
                if not stats:
                    continue
                normalized.append({
                    "provider": "FotMob",
                    "source_match_id": match_id,
                    "match_date": match["date"],
                    "home_team": match["home"], "away_team": match["away"],
                    "source_player_id": str(player.get("id") or key),
                    "player_name": player.get("name"),
                    "source_team_id": player.get("teamId"),
                    "source_team_name": player.get("teamName"),
                    "position": player.get("usualPosition"),
                    "minutes": stats.get("Minutes played", {}).get("value"),
                    "raw_stats": stats,
                    "source_url": url,
                    "observed_at": observed_at,
                })
            report["matches_downloaded"] += 1
            time.sleep(0.25)
        except Exception as exc:
            report["failures"].append({"match_id": match_id, "date": match["date"], "error": str(exc)[:500]})

    report["player_match_rows"] = len(normalized)
    (OUT / "player_match_stats_raw.json").write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    report["status"] = (
        "RAW_CAPTURE_COMPLETE_REQUIRES_IDENTITY_AND_METRIC_AUDIT"
        if len(matches) == 38 and report["matches_downloaded"] == 38 and normalized
        else "PARTIAL_CAPTURE_REQUIRES_REVIEW"
    )
    (OUT / "collection_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "RAW_CAPTURE_COMPLETE_REQUIRES_IDENTITY_AND_METRIC_AUDIT":
        raise SystemExit(2)

if __name__ == "__main__":
    main()
