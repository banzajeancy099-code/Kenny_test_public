#!/usr/bin/env python3
"""Bounded API.SH / Transfermarkt pilot for Kenny Football.

Tests five competition IDs across 2023/24, 2024/25 and 2025/26.
For each competition-season it retrieves competition clubs, then samples one
real club for its historical squad and arrivals/departures.
Maximum planned Transfermarkt calls: 15 competition + 15 squad + 15 transfers
= 45 credits. No database writes, ingestion, training, odds or model changes.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "https://api.api.sh"
OUT = Path("dist/apish-transfermarkt")
TIMEOUT = 120
MAX_CALLS = 45
SEASONS = (2023, 2024, 2025)
COMPETITIONS = {
    "lot6_greece_stoiximan": {"id": "GR1", "label": "Greece Super League 1"},
    "lot7_italy_serie_a": {"id": "IT1", "label": "Italy Serie A"},
    "lot8_japan_j1": {"id": "JAP1", "label": "Japan J1 League"},
    "lot12_tunisia_ligue1": {"id": "TUN1", "label": "Tunisia Ligue 1"},
    "lot13_turkey_1_lig": {"id": "TR2", "label": "Türkiye 1.Lig"},
}


def api_get(session: requests.Session, path: str, params: dict[str, Any] | None = None):
    query = dict(params or {})
    query.setdefault("raw", "0")
    return session.get(
        f"{BASE}{path}",
        params=query,
        headers={
            "x-api-key": os.environ["APISH_API_KEY"],
            "Accept": "application/json",
        },
        timeout=TIMEOUT,
    )


def payload(response: requests.Response) -> dict[str, Any]:
    try:
        value = response.json()
        return value if isinstance(value, dict) else {"data": value}
    except ValueError:
        return {"non_json_body": response.text[:1000]}


def extract_clubs(data: dict[str, Any]) -> list[dict[str, Any]]:
    candidates = data.get("clubs")
    if not isinstance(candidates, list):
        candidates = data.get("table")
    if not isinstance(candidates, list):
        candidates = []
    clubs: list[dict[str, Any]] = []
    for row in candidates:
        if not isinstance(row, dict):
            continue
        club = row.get("club") if isinstance(row.get("club"), dict) else row
        club_id = club.get("id") or club.get("club_id")
        name = club.get("name") or club.get("club_name")
        if club_id and name:
            clubs.append({"club_id": str(club_id), "club_name": str(name)})
    # Deduplicate while preserving API order.
    unique: dict[str, dict[str, Any]] = {}
    for club in clubs:
        unique.setdefault(club["club_id"], club)
    return list(unique.values())


def safe_summary(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "success": data.get("success"),
        "credits_used": data.get("credits_used", 0),
        "cached": data.get("cached"),
        "fetched_at": data.get("fetched_at"),
        "top_level_fields": sorted(data.keys()),
        "error": data.get("error"),
    }


def main() -> int:
    if not os.environ.get("APISH_API_KEY", "").strip():
        print("ERROR: GitHub secret APISH_API_KEY is missing.")
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    report: dict[str, Any] = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "API.SH / Transfermarkt",
        "branch_scope": "nouveau-systeme-zero",
        "historical_seasons": list(SEASONS),
        "competitions": COMPETITIONS,
        "maximum_planned_credits": MAX_CALLS,
        "database_writes": False,
        "training": False,
        "odds": False,
        "model_integration": False,
        "results": [],
        "total_credits_reported": 0,
    }

    # Free preflight: confirms key and account endpoint before paid lookups.
    try:
        account = session.get(
            f"{BASE}/v1/account",
            headers={"x-api-key": os.environ["APISH_API_KEY"], "Accept": "application/json"},
            timeout=TIMEOUT,
        )
        account_data = payload(account)
        report["account_check"] = {
            "http_status": account.status_code,
            "ok": account.ok,
            "success": account_data.get("success"),
            "credits_remaining": account.headers.get("x-credits-remaining"),
            "account_fields": sorted(account_data.keys()),
            "error": account_data.get("error"),
        }
        if not account.ok:
            (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1
    except requests.RequestException as exc:
        report["account_check"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1

    call_count = 0
    any_failure = False
    for lot, comp in COMPETITIONS.items():
        for season in SEASONS:
            item: dict[str, Any] = {
                "lot": lot,
                "competition_id": comp["id"],
                "competition": comp["label"],
                "season_start_year": season,
                "season_label": f"{season}/{str(season + 1)[-2:]}",
            }
            # Step 1: real participating clubs for this historical competition season.
            try:
                r = api_get(session, "/transfermarkt/v1/competition", {
                    "competition_id": comp["id"], "season": season, "include": "clubs"
                })
                d = payload(r)
                call_count += 1
                item["competition_lookup"] = {
                    "http_status": r.status_code, **safe_summary(d),
                    "credits_remaining": r.headers.get("x-credits-remaining"),
                }
                (OUT / f"{lot}_{season}_competition.json").write_text(
                    json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                clubs = extract_clubs(d) if r.ok else []
                item["clubs_returned"] = len(clubs)
                if not clubs:
                    item["status"] = "no_club_list_or_competition_unavailable"
                    any_failure = True
                    report["results"].append(item)
                    continue
                # Deterministic sample from the middle of the returned list,
                # avoiding assumptions about club identities or IDs.
                sample = clubs[len(clubs) // 2]
                item["sample_club"] = sample
            except requests.RequestException as exc:
                item["competition_lookup"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                item["status"] = "competition_request_failed"
                any_failure = True
                report["results"].append(item)
                continue

            club_id = sample["club_id"]
            # Step 2: historical squad for that real club and season.
            try:
                r = api_get(session, "/transfermarkt/v1/club/squad", {
                    "club_id": club_id, "season": season
                })
                d = payload(r)
                call_count += 1
                squad_items = d.get("items") if isinstance(d.get("items"), list) else []
                item["squad"] = {
                    "http_status": r.status_code, **safe_summary(d),
                    "club": d.get("club"), "season": d.get("season"),
                    "season_label": d.get("season_label"),
                    "count": d.get("count", len(squad_items)),
                    "items_with_player_id": sum(
                        1 for p in squad_items if isinstance(p, dict) and p.get("player_id")
                    ),
                    "sample_player_fields": sorted(squad_items[0].keys()) if squad_items and isinstance(squad_items[0], dict) else [],
                }
                (OUT / f"{lot}_{season}_squad.json").write_text(
                    json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                if not r.ok or not squad_items:
                    any_failure = True
            except requests.RequestException as exc:
                item["squad"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                any_failure = True

            # Step 3: arrivals/departures for same club and season.
            try:
                r = api_get(session, "/transfermarkt/v1/club/transfers", {
                    "club_id": club_id, "season": str(season)
                })
                d = payload(r)
                call_count += 1
                arrivals = d.get("arrivals") if isinstance(d.get("arrivals"), list) else []
                departures = d.get("departures") if isinstance(d.get("departures"), list) else []
                item["transfers"] = {
                    "http_status": r.status_code, **safe_summary(d),
                    "club": d.get("club"), "season": d.get("season"),
                    "season_label": d.get("season_label"),
                    "arrivals_count": d.get("arrivals_count", len(arrivals)),
                    "departures_count": d.get("departures_count", len(departures)),
                    "arrival_sample_fields": sorted(arrivals[0].keys()) if arrivals else [],
                    "departure_sample_fields": sorted(departures[0].keys()) if departures else [],
                    "sample_transfer_has_player_id": bool(
                        (arrivals or departures) and (arrivals or departures)[0].get("player_id")
                    ),
                }
                (OUT / f"{lot}_{season}_transfers.json").write_text(
                    json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                if not r.ok:
                    any_failure = True
            except requests.RequestException as exc:
                item["transfers"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                any_failure = True

            item["status"] = "sampled" if (
                item.get("squad", {}).get("http_status") == 200
                and item.get("transfers", {}).get("http_status") == 200
            ) else "partial_or_failed"
            report["results"].append(item)

    report["api_calls_attempted"] = call_count
    report["maximum_calls"] = MAX_CALLS
    report["total_credits_reported"] = sum(
        int((section or {}).get("credits_used") or 0)
        for row in report["results"]
        for section in [row.get("competition_lookup"), row.get("squad"), row.get("transfers")]
        if isinstance(section, dict)
    )
    report["successful_competition_seasons"] = sum(
        1 for row in report["results"] if row.get("clubs_returned", 0) > 0
    )
    report["successful_squad_samples"] = sum(
        1 for row in report["results"] if row.get("squad", {}).get("http_status") == 200
    )
    report["successful_transfer_samples"] = sum(
        1 for row in report["results"] if row.get("transfers", {}).get("http_status") == 200
    )
    report["overall_status"] = "completed_with_gaps" if any_failure else "all_samples_returned"
    (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if any_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
