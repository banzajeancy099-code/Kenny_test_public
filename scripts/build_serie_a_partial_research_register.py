#!/usr/bin/env python3
import csv, io, json, zipfile
from pathlib import Path

archive = Path("input-artifact/bzzoiro-serie-a-2023-24-readonly-audit.zip")
sources = json.loads(Path("data/research/serie_a_2023_24_partial_sources.json").read_text(encoding="utf-8"))
with zipfile.ZipFile(archive) as z:
    with z.open("bzzoiro_serie_a_2023_24_859_rows.csv") as f:
        rows = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))
partial = [r for r in rows if r.get("bzzoiro_audit_status") == "PARTIAL"]
if len(partial) != 137:
    raise SystemExit(f"Expected 137 PARTIAL rows, found {len(partial)}")
out = []
for r in partial:
    key = "|".join([r["transfermarkt_player_name"], r["movement_direction"], r["transfermarkt_club"], r["other_club"]])
    ev = sources.get(key)
    item = dict(r)
    item["external_research_status"] = "SOURCE_FOUND_REVIEW_REQUIRED" if ev else "PENDING_RESEARCH"
    item["external_source_date"] = ev[0] if ev else ""
    item["external_source_name"] = ev[1] if ev else ""
    item["external_source_url"] = ev[2] if ev else ""
    item["external_source_note"] = ev[3] if ev else ""
    # External evidence is not yet sufficient to certify dates or ID crosswalks.
    item["date_validation"] = "NOT_CERTIFIED"
    item["identity_crosswalk_validation"] = "NOT_CERTIFIED"
    out.append(item)
Path("reports").mkdir(exist_ok=True)
target = Path("reports/bzzoiro_serie_a_2023_24_partial_137_research_register.csv")
with target.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
summary = {
    "input_partial_rows": len(partial),
    "rows_with_external_sources_for_manual_review": sum(x["external_research_status"] != "PENDING_RESEARCH" for x in out),
    "rows_still_pending_research": sum(x["external_research_status"] == "PENDING_RESEARCH" for x in out),
    "dates_certified": 0,
    "identity_crosswalks_certified": 0,
    "training": False,
    "neon_writes": False,
    "odds": False,
    "status": "EXTERNAL_RESEARCH_REGISTER_PREPARED_NOT_CERTIFIED"
}
Path("reports/bzzoiro_serie_a_2023_24_partial_137_research_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
