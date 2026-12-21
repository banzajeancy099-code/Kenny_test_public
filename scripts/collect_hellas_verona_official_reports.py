#!/usr/bin/env python3
"""Download only explicitly registered official match reports and preserve raw evidence.

This collector deliberately does not infer player appearances or minutes from text.
It produces a traceable evidence bundle for the subsequent reviewed extraction step.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

MANIFEST = Path(os.environ.get(
    "HELLAS_MANIFEST",
    "data/training/2023-24/hellas_verona_2023_24/official_report_source_manifest.csv",
))
OUT = Path(os.environ.get("HELLAS_OUT", "artifacts/hellas_verona_2023_24"))
ALLOWED_HOSTS = {"img.legaseriea.it", "www.hellasverona.it", "hellasverona.it"}
MAX_BYTES = 25 * 1024 * 1024


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_")


def download(url: str) -> tuple[bytes, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Unapproved source host or scheme: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Kenny-Hellas-Verona-Source-Audit/1.0"},
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        data = response.read(MAX_BYTES + 1)
        content_type = response.headers.get("Content-Type", "")
    if len(data) > MAX_BYTES:
        raise ValueError("Source exceeds 25 MiB safety limit")
    if not data:
        raise ValueError("Empty response")
    return data, content_type


def main() -> int:
    if not MANIFEST.exists():
        raise SystemExit(f"Manifest not found: {MANIFEST}")
    OUT.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    with MANIFEST.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    seen = set()
    for row in rows:
        md = row.get("matchday", "").strip()
        url = row.get("source_url", "").strip()
        status = row.get("extraction_status", "").strip()
        source_type = row.get("source_type", "").strip()
        record = {
            "matchday": md,
            "fixture": row.get("fixture"),
            "date": row.get("date"),
            "source_url": url,
            "manifest_status": status,
            "minutes_status": row.get("minutes_status"),
            "source_type": source_type,
            "download_status": "NOT_ATTEMPTED",
        }
        if not md or not md.isdigit() or not url:
            record["download_status"] = "INVALID_MANIFEST_ROW"
            record["error"] = "Missing/invalid matchday or source_url"
            records.append(record)
            continue
        if md in seen:
            record["download_status"] = "DUPLICATE_MATCHDAY"
            record["error"] = "Manifest contains more than one row for this matchday"
            records.append(record)
            continue
        seen.add(md)
        try:
            data, content_type = download(url)
            is_pdf = data.startswith(b"%PDF-")
            if source_type == "LEGA_FINAL_MATCH_REPORT" and not is_pdf:
                raise ValueError("Expected a PDF final Lega match report; response is not PDF")
            ext = ".pdf" if is_pdf else ".html"
            filename = f"MD{int(md):02d}_{safe_name(row.get('fixture','match'))}{ext}"
            path = OUT / "raw" / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            record.update({
                "download_status": "DOWNLOADED",
                "content_type": content_type,
                "is_pdf": is_pdf,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "artifact_path": str(path),
            })
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            record["download_status"] = "FAILED"
            record["error"] = str(exc)
        records.append(record)

    expected = set(range(1, 39))
    missing = sorted(expected - {int(x) for x in seen if x.isdigit()})
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_path": str(MANIFEST),
        "matchdays_in_manifest": len(seen),
        "matchdays_missing_from_manifest": missing,
        "downloads_ok": sum(r["download_status"] == "DOWNLOADED" for r in records),
        "downloads_failed": sum(r["download_status"] == "FAILED" for r in records),
        "manifest_rows_invalid_or_duplicate": sum(
            r["download_status"] in {"INVALID_MANIFEST_ROW", "DUPLICATE_MATCHDAY"}
            for r in records
        ),
        "certification": "NOT_CERTIFIED",
        "training_started": False,
        "neon_written": False,
        "records": records,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_download_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "records"}, indent=2))
    # Fail CI if a manifest row could not be fetched; missing matchdays remain a
    # documented coverage gap, not a fabricated successful extraction.
    return 1 if summary["downloads_failed"] or summary["manifest_rows_invalid_or_duplicate"] else 0


if __name__ == "__main__":
    sys.exit(main())
