#!/usr/bin/env python3
"""Read-only Bzzoiro route/data-shape pilot for four target competitions.
Uses BZZOIRO_API_KEY only. No DB writes, training, odds, or full collection.
"""
from __future__ import annotations
import json, os, re, sys, time, unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://sports.bzzoiro.com/api/v2"
TIMEOUT = 20
PAUSE = 0.8
SAMPLES = [
    {"competition": "Greece Super League 1", "player": "Lorenzo Pirola", "club_hint": "Olympiacos"},
    {"competition": "Italy Serie A", "player": "Mike Maignan", "club_hint": "AC Milan"},
    {"competition": "Japan J1 League", "players": ["Yuya Osako", "Anderson Lopes", "Yuki Soma"], "club_hint": "J1 League"},
    {"competition": "Türkiye 1. Lig", "player": "Mustafa Yumlu", "club_hint": "Erzurumspor"},
]

def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

def request_json(path, params=None):
    key = os.getenv("BZZOIRO_API_KEY", "").strip()
    if not key:
        raise RuntimeError("missing_BZZOIRO_API_KEY")
    url = f"{BASE}/{path.lstrip('/')}"
    if params:
        url += "?" + urlencode(params)
    req = Request(url, headers={
        "Authorization": f"Token {key}",
        "Accept": "application/json",
        "User-Agent": "Kenny-Football-Four-Leagues-Pilot/1.0",
    })
    try:
        with urlopen(req, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
            if not isinstance(data, dict):
                raise RuntimeError(f"unexpected_json_type:{path}")
            return data
    except HTTPError as exc:
        retry_after = exc.headers.get("Retry-After")
        raise RuntimeError(f"http_{exc.code}:{path}:retry_after={retry_after or 'none'}") from None
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"request_failed:{path}:{type(exc).__name__}") from None

def get_list(payload, keys):
    for key in keys:
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
    return []

def main():
    report = {
        "credential_selected": "BZZOIRO_API_KEY only",
        "read_only": True, "database_writes": False, "training": False, "odds": False,
        "samples": []
    }
    for sample in SAMPLES:
        player_names = sample.get("players") or [sample["player"]]
        item = {"competition": sample["competition"], "candidate_names_tested": []}
        try:
            candidates = []
            player = None
            for candidate_name in player_names:
                item["candidate_names_tested"].append(candidate_name)
                search = request_json("players/", {"name": candidate_name})
                found = get_list(search, ("results", "players", "data"))
                if not found and isinstance(search.get("data"), dict):
                    found = get_list(search["data"], ("results", "players"))
                item["last_search"] = {"status": "http_ok", "count": len(found),
                                       "response_fields": sorted(search.keys())}
                if found:
                    wanted = norm(candidate_name)
                    exact = [p for p in found if norm(p.get("name") or p.get("full_name")) == wanted]
                    player = exact[0] if exact else found[0]
                    item["requested_player"] = candidate_name
                    item["match_quality"] = "exact_name" if exact else "first_search_result"
                    candidates = found
                    break
                time.sleep(PAUSE)
            if not candidates:
                item["status"] = "no_search_match_for_candidates"
                report["samples"].append(item); time.sleep(PAUSE); continue
            pid = player.get("id") or player.get("player_id")
            item["matched_name"] = player.get("name") or player.get("full_name")
            item["matched_team"] = player.get("current_team") or player.get("team")
            if not pid:
                item["status"] = "candidate_missing_id"
                report["samples"].append(item); time.sleep(PAUSE); continue
            item["player_id_found"] = True
            time.sleep(PAUSE)
            profile = request_json(f"players/{pid}/")
            item["profile"] = {"status":"http_ok", "fields":sorted(profile.keys())}
            time.sleep(PAUSE)
            transfers = request_json(f"players/{pid}/transfers/")
            transfer_rows = get_list(transfers, ("transfers","results","data"))
            item["transfers"] = {
                "status":"http_ok", "top_level_fields":sorted(transfers.keys()),
                "count": transfers.get("count", len(transfer_rows)),
                "row_count":len(transfer_rows),
                "row_fields":sorted(transfer_rows[0].keys()) if transfer_rows else [],
                "date_like_fields":[k for k in (sorted(transfer_rows[0].keys()) if transfer_rows else [])
                                    if "date" in k.lower() or k.lower() in ("joined","effective_date","start_date")],
                "transfer_date_examples":[r.get("transfer_date") for r in transfer_rows[:3]],
                "transfer_type_examples":[r.get("transfer_type") for r in transfer_rows[:3]]
            }
            time.sleep(PAUSE)
            stats = request_json(f"players/{pid}/stats/")
            stat_rows = get_list(stats, ("results","stats","data"))
            item["stats"] = {
                "status":"http_ok", "top_level_fields":sorted(stats.keys()),
                "count":stats.get("count",len(stat_rows)), "page_row_count":len(stat_rows),
                "has_next_page":bool(stats.get("next")), "row_fields":sorted(stat_rows[0].keys()) if stat_rows else []
            }
            item["status"] = "all_routes_http_ok"
        except RuntimeError as exc:
            item["status"] = "blocked_or_error"
            item["error"] = str(exc)
        report["samples"].append(item)
        time.sleep(PAUSE)
    report["successful_samples"] = sum(x.get("status") == "all_routes_http_ok" for x in report["samples"])
    report["overall_status"] = "pilot_completed" if report["successful_samples"] == 4 else "pilot_partial"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["successful_samples"] == 4 else 1

if __name__ == "__main__":
    raise SystemExit(main())
