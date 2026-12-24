#!/usr/bin/env python3
"""Free Playwright adapter for a strictly limited WhoScored match-page pilot.

Input: exactly three explicit WhoScored match URLs in WHOSCORED_MATCH_URLS.
Output: sanitized raw event/formation JSON artifacts only.
No database writes, no Neon, no training, no odds/H2H.
"""
import json, os, re, sys, time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright
import json5

BLOCKED = re.compile(r"(h2h|head.?to.?head|odds|cote)", re.I)
URLS = [x.strip() for x in os.getenv("WHOSCORED_MATCH_URLS", "").splitlines() if x.strip()]
OUT = Path("whoscored_free_pilot")

def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if not BLOCKED.search(str(k))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value

def extract_args(html):
    # WhoScored embeds matchCentreData in its page bootstrap JS.
    patterns = [
        r'require\.config\.params\["args"\]\s*=\s*(\{.*?\})\s*;\s*(?:</script>|)',
        r'(?s)require\.config\.params\["args"\]\s*=\s*(\{.*?\})\s*;'
    ]
    for pattern in patterns:
        for raw in re.findall(pattern, html):
            try:
                obj = json5.loads(raw)
                if isinstance(obj, dict) and "matchCentreData" in obj:
                    return obj
            except Exception:
                continue
    # Some pages serialize the bootstrap under a script tag.
    for raw in re.findall(r'(?s)<script[^>]*>(.*?)</script>', html):
        if "matchCentreData" not in raw:
            continue
        start = raw.find('{"matchId"')
        if start < 0:
            continue
        for end in range(len(raw), start, -1):
            candidate = raw[start:end].strip().rstrip(";")
            try:
                obj = json5.loads(candidate)
                if "matchCentreData" in obj:
                    return obj
            except Exception:
                continue
    raise ValueError("matchCentreData bootstrap not found or not parseable")

def walk_formations(node, found=None):
    found = found if found is not None else []
    if isinstance(node, dict):
        if any(k in node for k in ("formationName", "formationPositions")):
            found.append({k: node.get(k) for k in (
                "formationName", "startMinuteExpanded", "endMinuteExpanded",
                "formationPositions", "playerIds"
            ) if k in node})
        for v in node.values():
            walk_formations(v, found)
    elif isinstance(node, list):
        for v in node:
            walk_formations(v, found)
    return found

def main():
    if len(URLS) != 3:
        print("ERROR: fournir exactement 3 URL WhoScored via WHOSCORED_MATCH_URLS; aucune requête lancée.")
        return 2
    for url in URLS:
        p = urlparse(url)
        if p.scheme != "https" or not (p.hostname or "").lower().endswith("whoscored.com"):
            print(f"ERROR: URL non autorisée: {url}")
            return 2

    OUT.mkdir(exist_ok=True)
    report = {"source":"WhoScored direct / Playwright (open-source adapter)",
              "requested_pages":3, "pages":[], "database_writes":False,
              "neon_writes":False, "training":False, "odds_used":False,
              "h2h_used":False}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        for index, url in enumerate(URLS, 1):
            entry = {"index":index, "url":url}
            try:
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(1800)
                html = page.content()
                data = clean(extract_args(html))
                mc = data.get("matchCentreData") or {}
                events = mc.get("events") or []
                formations = walk_formations(mc)
                home, away = mc.get("home") or {}, mc.get("away") or {}
                payload = {"matchId":data.get("matchId"),
                    "startDate":mc.get("startDate"),
                    "home":home, "away":away, "events":events,
                    "formations_detected":formations}
                name = f"match_{index}_{data.get('matchId','unknown')}.json"
                (OUT/name).write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
                event_types = {}
                for event in events:
                    label = (event.get("type") or {}).get("displayName", "unknown")
                    event_types[label] = event_types.get(label, 0) + 1
                entry.update({"http_status":response.status if response else None,
                    "match_id":data.get("matchId"), "date":mc.get("startDate"),
                    "home_team":home.get("name"), "away_team":away.get("name"),
                    "event_count":len(events), "event_types":event_types,
                    "formation_objects_found":len(formations),
                    "formations_with_positions":sum(bool(x.get("formationPositions")) for x in formations),
                    "saved_file":name})
            except Exception as exc:
                entry["error"] = f"{type(exc).__name__}: {exc}"
            report["pages"].append(entry)
            (OUT/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            time.sleep(4)
        browser.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all("error" not in p and p.get("event_count",0)>0 for p in report["pages"]) else 1

if __name__ == "__main__":
    sys.exit(main())
