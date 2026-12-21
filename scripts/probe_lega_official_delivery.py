#!/usr/bin/env python3
"""Connectivity-only probe for the current official Lega match-report delivery host.

The sample is a 2025-26 official report, not training data. It is never added to
the 2023-24 archive. The probe only establishes whether the GitHub runner can
resolve and fetch the current images.legaseriea.it delivery route.
"""
from __future__ import annotations

import hashlib
import json
import socket
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = (
    "https://images.legaseriea.it/raw/private/fl_attachment/prd/"
    "jywwmhptxkzjnbrkbjpu.pdf"
)
HOST = "images.legaseriea.it"
MAX_BYTES = 20 * 1024 * 1024


def main() -> int:
    result: dict[str, object] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "connectivity_probe_only_not_training_data",
        "host": HOST,
        "url": URL,
        "dns": "NOT_TESTED",
        "http": "NOT_TESTED",
        "pdf_signature_valid": False,
        "bytes": 0,
        "sha256": None,
        "error": None,
    }
    try:
        infos = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        result["dns"] = "OK"
        result["resolved_addresses"] = sorted({item[4][0] for item in infos})
        req = urllib.request.Request(
            URL,
            headers={"User-Agent": "Kenny-Official-Lega-Delivery-Probe/1.0"},
        )
        with urllib.request.urlopen(req, timeout=35) as response:
            data = response.read(MAX_BYTES + 1)
            result["http_status"] = getattr(response, "status", None)
            result["content_type"] = response.headers.get("Content-Type", "")
        if len(data) > MAX_BYTES:
            raise ValueError("Probe PDF exceeds 20 MiB safety limit")
        result["bytes"] = len(data)
        result["sha256"] = hashlib.sha256(data).hexdigest()
        result["pdf_signature_valid"] = data.startswith(b"%PDF-")
        if not result["pdf_signature_valid"]:
            raise ValueError("Official delivery URL did not return a PDF signature")
        result["http"] = "OK"
    except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["http"] = "FAILED"
    out = Path("artifacts/hellas_verona_2023_24")
    out.mkdir(parents=True, exist_ok=True)
    (out / "official_delivery_host_probe.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["http"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
