#!/usr/bin/env python3
"""Read-only DataFC/Sofascore discovery pilot for Italian Serie A.

Only tournament search and, if exactly one match is found, one season-list
lookup are allowed. HTTP 403 is recorded as provider access blocked; HTTP 429
is a hard stop. No automatic retry, alternate source, training or DB writes.
"""
from __future__ import annotations

import inspect
import json
import re
import sys
from pathlib import Path

OUT = Path("artifacts/datafc_italy_pilot")
OUT.mkdir(parents=True, exist_ok=True)
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")


def safe(value):
    if hasattr(value, "to_dict"):
        try:
            value = value.to_dict(orient="records")
        except TypeError:
            value = value.to_dict()
    if isinstance(value, dict):
        return {
            str(k): safe(v)
            for k, v in value.items()
            if not any(token in re.sub(r"[^a-z0-9_]", "", str(k).lower())
                       for token in FORBIDDEN)
        }
    if isinstance(value, (list, tuple)):
        return [safe(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def dump(name, value):
    (OUT / name).write_text(
        json.dumps(safe(value), ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def classify_error(exc):
    message = str(exc)[:1000]
    match = re.search(r"HTTP\s+(\d{3})", message, re.IGNORECASE)
    status = int(match.group(1)) if match else None
    if status == 403:
        return "provider_access_blocked", message, 0
    if status == 429 or "rate limit" in message.lower():
        return "rate_limited_stop", message, 2
    return "request_failed_no_retry", message, 1


def main():
    import datafc

    report = {
        "package": "datafc",
        "version": getattr(datafc, "__version__", "unknown"),
        "scope": "Italy / Serie A / tournament discovery and season listing only",
        "network_calls_max": 2,
        "network_calls_made": 0,
        "retry_policy": "none; each API operation is invoked at most once",
        "training": False,
        "neon_writes": False,
        "deployment": False,
        "odds_requested": False,
        "h2h_requested": False,
        "discovery_status": "not_started",
        "functions": {},
    }
    search = getattr(datafc, "search_data", None)
    seasons = getattr(datafc, "seasons_data", None)
    if not callable(search) or not callable(seasons):
        report["discovery_status"] = "unsupported_package_api"
        report["fatal_error"] = "search_data and seasons_data are required"
        dump("pilot_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1

    search_sig = inspect.signature(search)
    seasons_sig = inspect.signature(seasons)
    report["functions"] = {
        "search_data": str(search_sig),
        "seasons_data": str(seasons_sig),
    }
    dump("search_signature.json", report["functions"])

    # Choose the call shape from the signature; never retry after TypeError.
    kwargs = {}
    if "entity_type" in search_sig.parameters:
        kwargs["entity_type"] = "tournament"
    report["network_calls_made"] += 1
    try:
        found = search("Serie A", **kwargs)
    except Exception as exc:
        status, message, exit_code = classify_error(exc)
        report["discovery_status"] = status
        report["search_error"] = message
        dump("search_results.json", {"error": message, "status": status})
        dump("pilot_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return exit_code

    found_safe = safe(found)
    dump("search_results.json", found_safe)
    rows = found_safe if isinstance(found_safe, list) else (
        found_safe.get("data", found_safe.get("results", []))
        if isinstance(found_safe, dict) else []
    )
    if not isinstance(rows, list):
        rows = []

    candidates = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        searchable = " ".join(
            str(row.get(k, ""))
            for k in ("name", "tournament_name", "slug", "category", "country")
        ).lower()
        if "serie a" not in searchable:
            continue
        if not any(token in searchable for token in ("ital", "italy")):
            continue
        tournament_id = (
            row.get("id") or row.get("tournament_id")
            or row.get("unique_tournament_id")
        )
        if tournament_id is not None:
            candidates.append({"id": tournament_id, "record": row})

    unique = {str(item["id"]): item for item in candidates}
    report["search_result_count"] = len(rows)
    report["italian_serie_a_candidates"] = list(unique.values())

    if len(unique) != 1:
        report["discovery_status"] = (
            "ambiguous_tournament" if len(unique) > 1 else "no_tournament_candidate"
        )
        report["seasons_lookup"] = "skipped"
    else:
        tournament_id = next(iter(unique.values()))["id"]
        report["network_calls_made"] += 1
        try:
            season_data = seasons(tournament_id)
            season_safe = safe(season_data)
            dump("seasons.json", season_safe)
            report["seasons_lookup"] = "success"
            report["season_rows"] = len(season_safe) if isinstance(season_safe, list) else None
            report["discovery_status"] = "discovery_complete"
        except Exception as exc:
            status, message, exit_code = classify_error(exc)
            report["discovery_status"] = status
            report["seasons_error"] = message
            dump("pilot_report.json", report)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return exit_code

    dump("pilot_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
