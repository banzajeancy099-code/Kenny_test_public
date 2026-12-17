#!/usr/bin/env python3
"""Audit 2023/24 Bzzoiro matchday squad/minutes for seven transferred players.

Finds candidate matches from the archived raw player-match stats where a target
player had 0 minutes for the old club, then calls ONLY:
  /events/{event_id}/player-stats/
  /events/{event_id}/lineups/
No odds, H2H, database writes, or training.
"""
from __future__ import annotations
import json, os, sys, time, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime, timezone

BASE = "https://sports.bzzoiro.com/api/v2"
ROOT = Path("data/raw/bzzoiro_historical/italy_serie_a/2023_24")
OUT = ROOT / "targeted_player_match_checks"
PAUSE = 0.5
TARGETS = {
    28558: {"name":"Andrea Petagna","old_team_id":1286,"old_team":"Monza"},
    6938: {"name":"Caleb Okoli","old_team_id":71,"old_team":"Atalanta"},
    12997: {"name":"Demba Seck","old_team_id":78,"old_team":"Torino"},
    11376: {"name":"Luka Jović","old_team_id":68,"old_team":"Fiorentina"},
    2597: {"name":"Lorenzo Colombo","old_team_id":63,"old_team":"AC Milan"},
    1066: {"name":"Matías Soulé","old_team_id":73,"old_team":"Juventus"},
    28712: {"name":"Niccolò Pierozzi","old_team_id":68,"old_team":"Fiorentina"},
}

def read_json(p):
    return json.loads(p.read_text(encoding="utf-8"))

def candidates():
    found = {}
    files = sorted((ROOT/"events").glob("*.json"))
    if not files:
        raise RuntimeError("No archived event envelopes found")
    for p in files:
        env = read_json(p)
        event_id = int(env.get("event_id") or p.stem)
        detail = env.get("event_detail") or {}
        stats = (env.get("player_match_stats") or {}).get("player_stats") or []
        for row in stats:
            pid = row.get("player_id")
            target = TARGETS.get(pid)
            if not target or row.get("team_id") != target["old_team_id"] or row.get("minutes_played") != 0:
                continue
            item = found.setdefault(event_id, {
                "event_id": event_id,
                "event_date": detail.get("event_date"),
                "home_team": detail.get("home_team"),
                "away_team": detail.get("away_team"),
                "home_team_id": detail.get("home_team_id"),
                "away_team_id": detail.get("away_team_id"),
                "players": []
            })
            item["players"].append({
                "player_id": pid, "player": target["name"],
                "old_team_id": target["old_team_id"], "old_team": target["old_team"],
                "archived_minutes": row.get("minutes_played")
            })
    return [found[k] for k in sorted(found)]

def api_get(token, event_id, endpoint):
    url = f"{BASE}/events/{event_id}/{endpoint}/"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Token {token}",
        "Accept": "application/json",
        "User-Agent": "KTE-Italy-Targeted-Matchday-Audit/1.0"
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read().decode("utf-8")
        return json.loads(raw)
    except urllib.error.HTTPError as e:
        detail=e.read().decode("utf-8","replace")[:1000]
        if e.code == 429:
            raise RuntimeError(f"BZZOIRO_429 event={event_id} endpoint={endpoint} retry_after={e.headers.get('Retry-After')}")
        raise RuntimeError(f"HTTP_{e.code} event={event_id} endpoint={endpoint}: {detail}")

def locate_player_stats(payload, pid):
    rows = payload.get("player_stats", []) if isinstance(payload,dict) else []
    for row in rows:
        if row.get("player_id") == pid or row.get("id") == pid:
            return row
    return None

def lineup_membership(payload, pid):
    if not isinstance(payload, dict):
        return "unknown"
    status = payload.get("lineup_status", "unknown")
    found_paths=[]
    def walk(node, path=""):
        if isinstance(node, dict):
            ident = node.get("player_id")
            player = node.get("player")
            if ident == pid or (isinstance(player,dict) and player.get("id")==pid) or node.get("id")==pid:
                found_paths.append(path.lower())
            for k,v in node.items():
                walk(v, f"{path}/{k}")
        elif isinstance(node,list):
            for i,v in enumerate(node):
                walk(v, f"{path}[{i}]")
    walk(payload.get("lineups"))
    if not found_paths:
        return "not_listed_on_lineup_payload"
    path=" ".join(found_paths)
    if any(x in path for x in ("substitute","bench","substitutes")):
        return "bench"
    if any(x in path for x in ("starting","starter","lineup","formation")):
        return "starting_xi"
    return "listed_position_unknown"

def main():
    token=(os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY") or "").strip()
    if not token:
        raise SystemExit("Missing BZZOIRO_API_KEY_5 or BZZOIRO_API_KEY")
    matches=candidates()
    OUT.mkdir(parents=True,exist_ok=True)
    report={"status":"RUNNING","league":"Italy Serie A","season":"2023/24",
            "candidate_matches":len(matches),"players":list(TARGETS.values()),
            "api_calls_attempted":0,"api_calls_completed":0,"results":[],"errors":[],
            "odds_requested":False,"h2h_requested":False,
            "database_writes":False,"training":False,
            "started_at":datetime.now(timezone.utc).isoformat()}
    for idx, match in enumerate(matches,1):
        eid=match["event_id"]
        result={**match,"api":{}}
        for endpoint in ("player-stats","lineups"):
            try:
                report["api_calls_attempted"]+=1
                payload=api_get(token,eid,endpoint)
                report["api_calls_completed"]+=1
                (OUT/f"{eid}_{endpoint.replace('-','_')}.json").write_text(
                    json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
                result["api"][endpoint]=payload
            except Exception as exc:
                result["api"][endpoint]={"error":str(exc)}
                report["errors"].append({"event_id":eid,"endpoint":endpoint,"error":str(exc)})
                if "BZZOIRO_429" in str(exc):
                    report["status"]="STOPPED_429"
                    report["results"].append(result)
                    break
            time.sleep(PAUSE)
        ps=result["api"].get("player-stats",{})
        lu=result["api"].get("lineups",{})
        for p in match["players"]:
            row=locate_player_stats(ps,p["player_id"]) if isinstance(ps,dict) else None
            result.setdefault("player_checks",[]).append({
                **p,
                "api_minutes_played":row.get("minutes_played") if row else None,
                "player_stats_row_found":row is not None,
                "lineup_status":lu.get("lineup_status") if isinstance(lu,dict) else None,
                "lineup_membership":lineup_membership(lu,p["player_id"]) if isinstance(lu,dict) else "unknown",
            })
        report["results"].append(result)
        print(f"[{idx}/{len(matches)}] event={eid} {match.get('home_team')} - {match.get('away_team')}")
        if report["status"]=="STOPPED_429":
            break
    # Keep raw API payloads in individual files; compact report is machine-readable.
    compact=[]
    for m in report["results"]:
        compact.append({k:v for k,v in m.items() if k not in ("api",)})
    report["results"]=compact
    report["completed_at"]=datetime.now(timezone.utc).isoformat()
    if report["status"]=="RUNNING":
        report["status"]="COMPLETED" if not report["errors"] else "COMPLETED_WITH_ERRORS"
    
    (OUT/"targeted_player_match_audit_report.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 3 if report["status"]=="STOPPED_429" else (1 if report["errors"] else 0)

if __name__=="__main__":
    sys.exit(main())
