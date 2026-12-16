#!/usr/bin/env python3
"""Read-only DataFC/Sofascore discovery pilot for Italian Serie A.

This pilot performs only tournament search and (when an unambiguous tournament
is found) one seasons_data call. It does not fetch match statistics, odds, H2H,
or player data. It never trains or writes to Neon.
"""
from __future__ import annotations
import inspect, json, re, sys, traceback
from pathlib import Path

OUT = Path("artifacts/datafc_italy_pilot")
OUT.mkdir(parents=True, exist_ok=True)
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")

def safe(value):
    if hasattr(value, "to_dict"):
        try: return value.to_dict(orient="records")
        except TypeError: return value.to_dict()
    if isinstance(value, dict):
        return {str(k): safe(v) for k, v in value.items()
                if not any(x in re.sub(r"[^a-z0-9_]", "", str(k).lower()) for x in FORBIDDEN)}
    if isinstance(value, (list, tuple)): return [safe(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)): return value
    if hasattr(value, "isoformat"): return value.isoformat()
    return str(value)

def dump(name, value):
    (OUT / name).write_text(json.dumps(safe(value), ensure_ascii=False, indent=2, default=str), encoding="utf-8")

def main():
    import datafc
    report = {
        "package": "datafc",
        "version": getattr(datafc, "__version__", "unknown"),
        "scope": "Italy / Serie A / tournament discovery and season listing only",
        "network_calls_max": 2,
        "training": False, "neon_writes": False, "deployment": False,
        "odds_requested": False, "h2h_requested": False,
        "functions": {}
    }
    search = getattr(datafc, "search_data", None)
    seasons = getattr(datafc, "seasons_data", None)
    if not callable(search) or not callable(seasons):
        raise RuntimeError("Expected search_data and seasons_data are not both available")
    report["functions"]["search_data"] = str(inspect.signature(search))
    report["functions"]["seasons_data"] = str(inspect.signature(seasons))
    dump("search_signature.json", report["functions"])

    # One search request. Do not retry on any exception, including HTTP 429.
    try:
        try:
            found = search("Serie A", entity_type="tournament")
        except TypeError:
            found = search("Serie A")
    except Exception as exc:
        msg = str(exc)
        report["search_error"] = msg[:1000]
        report["rate_limited_or_failed"] = ("429" in msg or "rate limit" in msg.lower())
        dump("search_results.json", {"error": msg[:1000]})
        dump("pilot_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if report["rate_limited_or_failed"] else 1

    found_safe = safe(found)
    dump("search_results.json", found_safe)
    rows = found_safe if isinstance(found_safe, list) else (
        found_safe.get("data", found_safe.get("results", [])) if isinstance(found_safe, dict) else [])
    if not isinstance(rows, list): rows = []
    candidates = []
    for row in rows:
        if not isinstance(row, dict): continue
        text_blob = " ".join(str(row.get(k, "")) for k in ("name", "tournament_name", "slug", "category", "country"))
        if "serie a" in text_blob.lower() and ("ital" in text_blob.lower() or "serie a" in text_blob.lower()):
            tid = row.get("id") or row.get("tournament_id") or row.get("unique_tournament_id")
            if tid is not None: candidates.append({"id": tid, "name": text_blob[:300], "record": row})
    # Search results may wrap tournament records in nested containers. Do not guess IDs.
    unique = {str(x["id"]): x for x in candidates}
    report["search_result_count"] = len(rows)
    report["italian_serie_a_candidates"] = list(unique.values())
    if len(unique) == 1:
        candidate = next(iter(unique.values()))
        try:
            # Exactly one seasons lookup; no retries.
            season_data = seasons(candidate["id"])
            dump("seasons.json", season_data)
            report["seasons_lookup"] = "success"
            report["season_rows"] = len(safe(season_data)) if isinstance(safe(season_data), list) else None
        except Exception as exc:
            msg = str(exc)
            report["seasons_error"] = msg[:1000]
            report["rate_limited_or_failed"] = ("429" in msg or "rate limit" in msg.lower())
    else:
        report["seasons_lookup"] = "skipped_ambiguous_or_no_candidate"
    dump("pilot_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report.get("rate_limited_or_failed") else 0

if __name__ == "__main__":
    sys.exit(main())
