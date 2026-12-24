#!/usr/bin/env python3
"""Read-only probe of three archived Serie A matches against Bzzoiro v2."""
import json, os, re, sys, urllib.error, urllib.request
from pathlib import Path

BASE = "https://sports.bzzoiro.com/api/v2"
MATCHES = [
    {"season": "2023-24", "event_id": 312750, "match": "Empoli 0-1 Hellas Verona"},
    {"season": "2024-25", "event_id": 307270, "match": "Genoa 2-2 Inter"},
    {"season": "2025-26", "event_id": 1071, "match": "Genoa 0-0 Lecce"},
]
ROUTES = ("stats", "lineups", "incidents")
BLOCKED = re.compile(r"(head.?to.?head|odds|cote)", re.I)

def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value

def get(token, event_id, route):
    req = urllib.request.Request(
        f"{BASE}/events/{event_id}/{route}/",
        headers={"Authorization": f"Token {token}", "Accept": "application/json",
                 "User-Agent": "Kenny-Bzzoiro-three-match-probe/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return response.status, json.loads(response.read().decode("utf-8")), None
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        return exc.code, None, body
    except Exception as exc:
        return None, None, type(exc).__name__

def list_len(x):
    if isinstance(x, list): return len(x)
    if isinstance(x, dict):
        for k in ("results", "players", "lineups", "incidents", "data"):
            if isinstance(x.get(k), list): return len(x[k])
    return None

def inspect_stats(payload):
    if not isinstance(payload, dict): return {"root_type": type(payload).__name__}
    avg = payload.get("average_positions")
    return {
        "root_keys": sorted(payload.keys()),
        "average_positions_type": type(avg).__name__,
        "average_positions_keys": sorted(avg.keys()) if isinstance(avg, dict) else [],
        "average_positions_home_count": list_len(avg.get("home")) if isinstance(avg, dict) else None,
        "average_positions_away_count": list_len(avg.get("away")) if isinstance(avg, dict) else None,
        "half_keys": [k for k in payload if "half" in k.lower()],
        "first_half_average_positions": "first_half" in avg if isinstance(avg, dict) else False,
        "second_half_average_positions": "second_half" in avg if isinstance(avg, dict) else False,
    }

def inspect_lineups(payload):
    if isinstance(payload, dict):
        keys = sorted(payload.keys())
        text = json.dumps(payload).lower()
        return {"root_keys": keys, "contains_formation_field": "formation" in text,
                "contains_substitute_field": "substitute" in text,
                "contains_period_or_half": any(s in text for s in ("first_half", "second_half", "period"))}
    return {"root_type": type(payload).__name__, "row_count": list_len(payload)}

def inspect_incidents(payload):
    rows = payload if isinstance(payload, list) else (
        next((payload[k] for k in ("incidents", "results", "data") if isinstance(payload.get(k), list)), [])
        if isinstance(payload, dict) else [])
    subs = [r for r in rows if isinstance(r, dict) and "sub" in str(r.get("type", r.get("incident_type", ""))).lower()]
    return {
        "incident_count": len(rows), "substitution_count": len(subs),
        "substitutions": [{
            "minute": r.get("minute", r.get("time")),
            "period_second": r.get("period_second"),
            "added_time": r.get("added_time"),
            "player_on": r.get("player_on", r.get("player_in")),
            "player_off": r.get("player_off", r.get("player_out")),
            "team": r.get("team", r.get("team_name")),
            "available_keys": sorted(r.keys()),
        } for r in subs],
    }

def main():
    token = os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
    if not token:
        print("ERROR: missing BZZOIRO_API_KEY_5/BZZOIRO_API_KEY; no API request made.")
        return 2
    out = Path("bzzoiro_three_match_probe")
    out.mkdir(exist_ok=True)
    report = {"provider": "Bzzoiro Football API v2", "read_only": True,
              "training": False, "neon_writes": False, "odds_requested": False,
              "h2h_requested": False, "matches": []}
    calls = 0
    for match in MATCHES:
        item = {**match, "routes": {}}
        for route in ROUTES:
            status, payload, error = get(token, match["event_id"], route)
            calls += 1
            route_info = {"http_status": status, "error": error}
            if payload is not None:
                payload = clean(payload)
                file = out / f'{match["season"]}_{match["event_id"]}_{route}.json'
                file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                route_info["saved_file"] = str(file)
                route_info["payload_type"] = type(payload).__name__
                if route == "stats": route_info["inspection"] = inspect_stats(payload)
                elif route == "lineups": route_info["inspection"] = inspect_lineups(payload)
                else: route_info["inspection"] = inspect_incidents(payload)
            item["routes"][route] = route_info
            print(f'{match["season"]} {match["event_id"]} {route}: HTTP {status if status is not None else "ERROR"}')
        report["matches"].append(item)
    report["api_calls"] = calls
    (out / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(r["http_status"] == 200 for m in report["matches"] for r in m["routes"].values()) else 1

if __name__ == "__main__":
    sys.exit(main())
