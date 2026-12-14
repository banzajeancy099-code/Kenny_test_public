#!/usr/bin/env python3
"""Read-only Bzzoiro player-data pilot for four competitions.
Uses BZZOIRO_API_KEY only. No DB writes, training, odds, or bulk collection.
"""
from __future__ import annotations
import json, os, re, time, unicodedata
from urllib.parse import urlencode, urlparse, parse_qsl
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://sports.bzzoiro.com/api/v2"
BASE_HOST = urlparse(BASE).netloc
TIMEOUT = 20
PAUSE = 0.65
MAX_PAGES = 100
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

def request_json(path_or_url, params=None):
    key = os.getenv("BZZOIRO_API_KEY", "").strip()
    if not key:
        raise RuntimeError("missing_BZZOIRO_API_KEY")
    if str(path_or_url).startswith("https://"):
        parsed = urlparse(path_or_url)
        if parsed.netloc != BASE_HOST or not parsed.path.startswith("/api/v2/"):
            raise RuntimeError("pagination_next_url_outside_api_origin")
        url = path_or_url
    else:
        url = f"{BASE}/{str(path_or_url).lstrip('/')}"
        if params:
            url += "?" + urlencode(params)
    req = Request(url, headers={
        "Authorization": f"Token {key}",
        "Accept": "application/json",
        "User-Agent": "Kenny-Football-Four-Leagues-Pilot/1.1",
    })
    try:
        with urlopen(req, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
            if not isinstance(data, dict):
                raise RuntimeError("unexpected_json_type")
            return data
    except HTTPError as exc:
        retry_after = exc.headers.get("Retry-After")
        raise RuntimeError(f"http_{exc.code}:retry_after={retry_after or 'none'}") from None
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"request_failed:{type(exc).__name__}") from None

def get_list(payload, keys):
    for key in keys:
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
    return []

def collect_pages(first_payload, path, keys):
    """Follow API-provided next links only on the Bzzoiro API origin."""
    rows = get_list(first_payload, keys)
    page_count = 1
    next_url = first_payload.get("next")
    seen = set()
    while next_url and page_count < MAX_PAGES:
        if next_url in seen:
            raise RuntimeError(f"pagination_loop:{path}")
        seen.add(next_url)
        time.sleep(PAUSE)
        payload = request_json(next_url)
        page_rows = get_list(payload, keys)
        rows.extend(page_rows)
        page_count += 1
        next_url = payload.get("next")
    return rows, {
        "pages_read": page_count,
        "page_limit": MAX_PAGES,
        "truncated_by_page_limit": bool(next_url),
        "next_page_remaining": bool(next_url),
    }


def extract_event_id(row):
    """Extract only explicit event/match identifiers from a player-stat row."""
    for key in ("event_id", "match_id", "fixture_id", "eventId", "matchId", "fixtureId"):
        value = row.get(key)
        if isinstance(value, (str, int)) and str(value).strip():
            return str(value).strip()
    for key in ("event", "match", "fixture"):
        value = row.get(key)
        if isinstance(value, dict):
            for id_key in ("id", "event_id", "match_id", "fixture_id"):
                candidate = value.get(id_key)
                if isinstance(candidate, (str, int)) and str(candidate).strip():
                    return str(candidate).strip()
        elif isinstance(value, (str, int)) and str(value).strip():
            return str(value).strip()
    return None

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
                    break
                time.sleep(PAUSE)
            if not player:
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
            transfers_first = request_json(f"players/{pid}/transfers/")
            transfer_rows, transfer_pages = collect_pages(
                transfers_first, f"players/{pid}/transfers/", ("transfers","results","data"))
            transfer_types = {}
            for row in transfer_rows:
                key = str(row.get("transfer_type")) if row.get("transfer_type") is not None else "NULL"
                transfer_types[key] = transfer_types.get(key, 0) + 1
            dates = [str(r.get("transfer_date")) for r in transfer_rows if r.get("transfer_date")]
            item["transfers"] = {
                "status":"http_ok", "top_level_fields":sorted(transfers_first.keys()),
                "reported_count":transfers_first.get("count"),
                "collected_row_count":len(transfer_rows), "pagination":transfer_pages,
                "row_fields":sorted(transfer_rows[0].keys()) if transfer_rows else [],
                "transfer_type_code_counts":transfer_types,
                "transfer_date_examples":dates[:12],
                "first_of_month_dates":sum(1 for d in dates if re.match(r"^\d{4}-\d{2}-01",d)),
                "date_count":len(dates),
            }
            time.sleep(PAUSE)
            stats_first = request_json(f"players/{pid}/stats/")
            stat_rows, stats_pages = collect_pages(
                stats_first, f"players/{pid}/stats/", ("results","stats","data"))
            item["stats"] = {
                "status":"http_ok", "top_level_fields":sorted(stats_first.keys()),
                "reported_count":stats_first.get("count"),
                "collected_row_count":len(stat_rows), "pagination":stats_pages,
                "row_fields":sorted(stat_rows[0].keys()) if stat_rows else [],
            }
            # Probe a small number of real event IDs exposed by the player's
            # own season-stat rows. Never invent IDs or enumerate all events.
            event_ids = list(dict.fromkeys(
                event_id for row in stat_rows
                if (event_id := extract_event_id(row)) is not None
            ))[:2]
            item["match_player_stats"] = {
                "route_template": "/events/{event_id}/player-stats/",
                "event_ids_found_in_player_stats": len(event_ids),
                "events_tested": [],
                "max_events_tested_per_player": 2,
            }
            for event_id in event_ids:
                time.sleep(PAUSE)
                try:
                    event_payload = request_json(f"events/{event_id}/player-stats/")
                    event_rows = get_list(
                        event_payload,
                        ("player_stats", "players", "results", "stats", "data")
                    )
                    if not event_rows and isinstance(event_payload.get("data"), dict):
                        event_rows = get_list(
                            event_payload["data"],
                            ("player_stats", "players", "results", "stats")
                        )
                    item["match_player_stats"]["events_tested"].append({
                        "event_id": event_id,
                        "status": "http_ok",
                        "top_level_fields": sorted(event_payload.keys()),
                        "reported_count": event_payload.get("count"),
                        "player_rows_found": len(event_rows),
                        "player_row_fields": sorted(event_rows[0].keys()) if event_rows else [],
                    })
                except RuntimeError as exc:
                    item["match_player_stats"]["events_tested"].append({
                        "event_id": event_id, "status": "blocked_or_error",
                        "error": str(exc),
                    })
            item["match_player_stats"]["route_verified_for_at_least_one_event"] = any(
                event.get("status") == "http_ok"
                for event in item["match_player_stats"]["events_tested"]
            )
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
