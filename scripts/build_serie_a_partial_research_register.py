#!/usr/bin/env python3
import csv, json
from collections import Counter
from pathlib import Path

source_csv = Path("input-artifact/bzzoiro_serie_a_2023_24_859_rows.csv")
sources = json.loads(Path("data/research/serie_a_2023_24_partial_sources.json").read_text(encoding="utf-8"))
print(f"external_source_map_entries={len(sources)}")

def classify_movement(note, source_name):
    n = (note or "").lower()
    s = (source_name or "").lower()
    # Explicit contradictions take precedence over generic transfer wording.
    if any(x in n for x in ("reverse direction", "reverse of the row", "row direction is inconsistent", "direction is inconsistent", "not support an arrival", "not a departure", "not a 2023/24 arrival", "not a 2023/24 departure", "not support a 2023/24")):
        return "DIRECTION_MISMATCH", "The source describes the opposite direction or explicitly contradicts the row."
    if any(x in n for x in ("stale counterparty", "counterparty is stale", "counterparty in input is stale", "earlier club", "earlier loan", "predates the serie a season", "predates 2023/24", "pre-date", "precedes the 2023/24", "not the 2023/24 move")):
        return "HISTORICAL_OR_STALE_COUNTERPARTY", "The source points to an earlier movement or a counterparty that does not match the 2023/24 row."
    if any(x in n for x in ("loan return", "returned to", "return from loan", "returned and signed", "renewed for", "contract renewal", "renewal through", "re-signing", "first professional contract", "first-team squad", "first team squad", "primavera", "u20", "youth-to-first-team", "academy progression", "squad inclusion", "youth-team status", "youth team status", "youth background", "not a club-to-club transfer", "not a formal transfer")):
        return "LOAN_RETURN_RENEWAL_OR_YOUTH_PROGRESSION", "The evidence indicates a loan return, renewal, academy progression, or squad listing rather than a new club-to-club transfer."
    if any(x in n for x in ("termination", "terminated", "early termination", "loan ended early", "resiliation", "résiliation")):
        return "LOAN_TERMINATION_OR_EARLY_RETURN", "The source describes termination or an early end to a loan; the underlying movement needs separate treatment."
    if any(x in n for x in ("counterparty", "does not establish", "not established", "not supported", "should be cross-checked", "needs separate corroboration", "still preferred", "pending primary", "secondary corroboration", "retrospective", "announcement date not verified", "exact release status needs")):
        return "PARTIAL_OR_SECONDARY_EVIDENCE", "The source is incomplete, retrospective, secondary, or leaves a material row field unverified."
    # Curated source notes use several explicit move formulations. Recognize
    # them as reported moves, while keeping date and identity checks separate.
    if any(x in n for x in (
        "confirms loan", "confirms permanent transfer", "confirms temporary transfer",
        "confirms temporary acquisition", "confirms acquisition", "confirms signing",
        "confirms transfer", "confirms arrival", "confirms temporary arrival",
        "confirms permanent arrival", "confirms joined", "confirms he joined",
        "confirms she joined", "confirms moved", "confirms a loan", "confirms the loan",
        "confirms the transfer", "confirms the move", "confirms one-year loan",
        "confirms season-long loan", "confirms loan signing", "loan signing from",
        "permanent arrival from", "temporary arrival from", "joined from",
        "arrived from", "acquired from", "signed from", "move from", "loan from",
        "arrival from", "permanently acquired", "presented as its latest signing",
        "new signing", "new arrival", "loan to", "loaned to", "was loaned to",
        "loaned him to", "loaned her to"
    )):
        return "MOVE_REPORTED_MATCHING_ROW_REVIEW_REQUIRED", "The note reports a move consistent with the row; primary-source and identity/date checks are still required."
    return "INSUFFICIENT_OR_UNCLEAR_EVIDENCE", "The source note does not support a reliable movement classification."

def classify_source(source_name):
    s = (source_name or "").lower()
    # Do not label a secondary outlet as primary just because it reports an official statement.
    if any(x in s for x in ("reproduced", "reproduction", "reported by", "reporting official", "citing", "secondary outlet")):
        return "SECONDARY_MEDIA_OR_REPRODUCTION"
    if "figc" in s or "association" in s or "federation" in s:
        return "FEDERATION_OR_ASSOCIATION"
    if "official" in s or ("club" in s and "announcement" in s):
        return "CLUB_OR_TEAM_PRIMARY"
    if "ansa" in s or "repubblica" in s:
        return "REPUTABLE_MEDIA"
    if "transfermarkt" in s or "datasport" in s or "profile" in s or "chronology" in s or "historical" in s:
        return "SECONDARY_DATABASE_OR_PROFILE"
    if s:
        return "SECONDARY_MEDIA_OR_REPRODUCTION"
    return "NO_SOURCE"

with source_csv.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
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
    assessment, basis = classify_movement(item["external_source_note"], item["external_source_name"])
    item["movement_assessment"] = assessment
    item["movement_assessment_basis"] = basis if ev else "No external reference is mapped to this row."
    item["source_quality"] = classify_source(item["external_source_name"])
    item["review_priority"] = "HIGH" if assessment in ("DIRECTION_MISMATCH", "HISTORICAL_OR_STALE_COUNTERPARTY", "INSUFFICIENT_OR_UNCLEAR_EVIDENCE") else ("MEDIUM" if assessment in ("PARTIAL_OR_SECONDARY_EVIDENCE", "LOAN_TERMINATION_OR_EARLY_RETURN") else "STANDARD")
    # Research labels are triage only: they never certify dates or player identity.
    item["date_validation"] = "NOT_CERTIFIED"
    item["identity_crosswalk_validation"] = "NOT_CERTIFIED"
    out.append(item)

Path("reports").mkdir(exist_ok=True)
target = Path("reports/bzzoiro_serie_a_2023_24_partial_137_research_register.csv")
with target.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)

assessment_counts = dict(sorted(Counter(x["movement_assessment"] for x in out).items()))
quality_counts = dict(sorted(Counter(x["source_quality"] for x in out).items()))
priority_counts = dict(sorted(Counter(x["review_priority"] for x in out).items()))
summary = {
    "input_partial_rows": len(partial),
    "rows_with_external_sources_for_manual_review": sum(x["external_research_status"] != "PENDING_RESEARCH" for x in out),
    "rows_still_pending_research": sum(x["external_research_status"] == "PENDING_RESEARCH" for x in out),
    "movement_assessment_counts": assessment_counts,
    "source_quality_counts": quality_counts,
    "review_priority_counts": priority_counts,
    "dates_certified": 0,
    "identity_crosswalks_certified": 0,
    "classification_is_triage_only": True,
    "training": False,
    "neon_writes": False,
    "odds": False,
    "status": "EXTERNAL_RESEARCH_REGISTER_CLASSIFIED_FOR_MANUAL_REVIEW_NOT_CERTIFIED"
}
Path("reports/bzzoiro_serie_a_2023_24_partial_137_research_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
