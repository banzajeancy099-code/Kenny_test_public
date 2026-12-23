#!/usr/bin/env python3
"""Read-only multi-source Genoa 2023/24 evidence collector.

Downloads public source material for research only. It does not train models,
write to Neon, merge source records, use odds, or call API-Football.
Robots.txt is checked before page scraping; no bypasses are attempted.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import time
import urllib.parse
import urllib.robotparser
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("artifacts/genoa_multi_source_2023_24")
MAX_FILE_BYTES = 40 * 1024 * 1024
UA = "KennyResearchBot/1.0 (+read-only historical football research)"
TIMEOUT = 45
GENOA_TERMS = ("genoa", "genoa cfc", "genoa cricket")
SEASON = "2023-24"

def request(url: str, *, accept: str = "*/*"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        data = response.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError(f"Response exceeds {MAX_FILE_BYTES} bytes")
        return data, response.headers.get("Content-Type", ""), response.geturl()

def robots_allowed(url: str) -> bool:
    parts = urllib.parse.urlsplit(url)
    robots_url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", ""))
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
        return parser.can_fetch(UA, url)
    except Exception:
        # Fail closed if robots policy cannot be checked.
        return False

def save(name: str, data: bytes, content_type: str, final_url: str):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {
        "file": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "content_type": content_type,
        "requested_or_final_url": final_url,
    }

def fetch_page(source: str, url: str, filename: str, *, robots=True):
    if robots and not robots_allowed(url):
        return {"status": "SKIPPED_ROBOTS_OR_POLICY_UNAVAILABLE", "url": url}
    try:
        raw, ctype, final = request(url, accept="text/html,text/plain,*/*")
        return {"status": "DOWNLOADED", **save(filename, raw, ctype, final)}
    except Exception as exc:
        return {"status": "ERROR", "url": url, "error": f"{type(exc).__name__}: {exc}"}

def fetch_zenodo(report):
    # Public Zenodo search API; keep only metadata and modest CSV/JSON files
    # from records whose metadata explicitly mentions Genoa or Football Charts.
    query = urllib.parse.urlencode({
        "q": '"Football Charts" OR "World Football Database" AND Genoa',
        "size": "25",
        "sort": "bestmatch",
    })
    url = "https://zenodo.org/api/records/?" + query
    try:
        raw, ctype, final = request(url, accept="application/json")
        meta = json.loads(raw.decode("utf-8"))
        saved = save("zenodo/search_results.json", raw, ctype, final)
        results = []
        for hit in meta.get("hits", {}).get("hits", []):
            metadata = hit.get("metadata", {})
            title = str(metadata.get("title", ""))
            desc = str(metadata.get("description", ""))
            text = (title + " " + desc).lower()
            if not any(term in text for term in GENOA_TERMS) and not any(
                term in text for term in ("football charts", "world football database")
            ):
                continue
            record = {
                "id": hit.get("id"),
                "title": title,
                "doi": hit.get("doi"),
                "landing_page": hit.get("links", {}).get("html"),
                "files": [],
            }
            for f in hit.get("files", []):
                key = str(f.get("key", ""))
                size = int(f.get("size") or 0)
                if not key.lower().endswith((".csv", ".json", ".zip", ".txt")) or size > MAX_FILE_BYTES:
                    continue
                href = f.get("links", {}).get("self")
                if not href:
                    continue
                try:
                    blob, ft, final_url = request(href)
                    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", key)
                    record["files"].append(save(
                        f"zenodo/record_{hit.get('id')}/{safe_name}", blob, ft, final_url
                    ))
                except Exception as exc:
                    record["files"].append({"key": key, "status": "ERROR", "error": str(exc)})
            results.append(record)
        (OUT / "zenodo/matched_records.json").write_text(
            json.dumps({"search": url, "search_result": saved, "records": results},
                       indent=2, ensure_ascii=False), encoding="utf-8")
        return {"status": "SEARCHED", "records_matched": len(results), "metadata_file": "zenodo/matched_records.json"}
    except Exception as exc:
        return {"status": "ERROR", "url": url, "error": f"{type(exc).__name__}: {exc}"}

def fetch_football_data():
    # Italy Serie A 2023/24 CSV. Filter Genoa rows only; keep source headers.
    url = "https://www.football-data.co.uk/mmz4281/2324/I1.csv"
    try:
        raw, ctype, final = request(url, accept="text/csv,*/*")
        decoded = raw.decode("cp1252", errors="replace")
        reader = csv.DictReader(io.StringIO(decoded))
        rows = []
        for row in reader:
            teams = " ".join(str(row.get(k, "")) for k in ("HomeTeam", "AwayTeam")).lower()
            if any(term in teams for term in GENOA_TERMS):
                rows.append(row)
        out = OUT / "football_data/genoa_serie_a_2023_24.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        if rows:
            with out.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
        return {
            "status": "DOWNLOADED_AND_FILTERED",
            "source": save("football_data/source_I1.csv", raw, ctype, final),
            "genoa_rows": len(rows),
            "filtered_file": str(out) if rows else None,
            "columns": list(reader.fieldnames or []),
        }
    except Exception as exc:
        return {"status": "ERROR", "url": url, "error": f"{type(exc).__name__}: {exc}"}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {
        "target": "Genoa CFC",
        "competition": "Italy Serie A",
        "season": SEASON,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "exploratory_source_collection_only",
        "training_started": False,
        "neon_writes": False,
        "database_writes": False,
        "source_merging": False,
        "odds_used": False,
        "api_football_calls": 0,
        "sources": {},
        "certification": "NOT_CERTIFIED",
    }

    report["sources"]["zenodo_football_charts_world_football_database"] = fetch_zenodo(report)

    # FBref: public Genoa squad season page + Serie A match log. Respect robots
    # and keep a 7-second delay between requests.
    fbref_urls = [
        ("fbref_genoa_squad.html", "https://fbref.com/en/squads/658bf2de/2023-2024/Genoa-Stats"),
        ("fbref_genoa_fixtures.html", "https://fbref.com/en/squads/658bf2de/2023-2024/matchlogs/c11/schedule/Genoa-Scores-and-Fixtures-Serie-A"),
    ]
    fbref_results = []
    for filename, url in fbref_urls:
        fbref_results.append(fetch_page("FBref", url, f"fbref/{filename}"))
        time.sleep(7)
    report["sources"]["fbref"] = {"pages": fbref_results, "note": "Public HTML only; no login, no anti-bot bypass."}

    report["sources"]["football_data_co_uk"] = fetch_football_data()

    # RSSSF provides historical season summaries, not a guaranteed player-match
    # event feed. Archive the Italy 2023/24 season page as contextual evidence.
    rsssf_url = "https://www.rsssf.org/tablesi/ital2024.html"
    report["sources"]["rsssf"] = fetch_page("RSSSF", rsssf_url, "rsssf/italy_2023_24.html")

    # Transfermarkt public club-season page. Do not circumvent robots, login,
    # CAPTCHAs, rate limits, or access restrictions.
    tm_url = "https://www.transfermarkt.com/genoa-cfc/startseite/verein/252/saison_id/2023"
    report["sources"]["transfermarkt"] = fetch_page(
        "Transfermarkt", tm_url, "transfermarkt/genoa_squad_2023_24.html"
    )

    report["status"] = "COLLECTION_FINISHED_REVIEW_REQUIRED"
    (OUT / "manifest.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    # Collection errors do not turn exploratory evidence into certification.
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
