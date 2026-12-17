#!/usr/bin/env python3
"""Build a provenance-preserving H-3 evidence queue from public/private Actions artifacts.

This is an inventory builder only: it does not certify availability, train models,
write to Neon, or call any football data provider.
"""
import csv
import gzip
import hashlib
import io
import json
import os
import re
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone

PUBLIC_REPO = "banzajeancy099-code/Kenny_test_public"
PRIVATE_REPO = "banzajeancy099-code/Kenny_football_v4"
PUBLIC_ARTIFACT_IDS = {
    17084998349, 17029916498, 17045287054, 17043851384, 17086666010,
    17051040990, 17049683635, 17049769296, 17046341561, 17045228366,
    17039559991, 16665665017, 16784802194,
}
PRIVATE_ARTIFACT_IDS = {
    16537656504, 16564932542, 16588760497, 16591075268, 16603906332,
    16600772111, 16603426733, 16506505694, 16505049568, 16505074698,
    16505505500, 16294049697,
}
API = "https://api.github.com"
OUT = "kte_h3_pending_data_queue.jsonl.gz"
MAX_NESTED_ZIP_DEPTH = 8
MAX_MEMBER_BYTES = 128 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED = 2 * 1024 * 1024 * 1024

FORBIDDEN_KEY = re.compile(
    r"(odds?|cotes?|bookmaker|head.?to.?head|h2h|transfer.?fee|market.?value|market.?price|spending|income|balance|expenditure|wage|salary|valuation)", re.I
)
POST_MATCH_PATH = re.compile(
    r"(stats?|player.?match|match.?log|shotmap|lineup|incident|momentum|heatmap|average.?position)", re.I
)
RETROSPECTIVE_PATH = re.compile(r"(season.?aggregate|team.?season|player.?season)", re.I)
DERIVED_PATH = re.compile(r"(audit|report|coverage|typed|prepared|matrix|imput)", re.I)
SEASON_RE = re.compile(r"(2023[_/-]24|2024[_/-]25|2025[_/-]26)")

class QueueError(RuntimeError):
    pass

def api_get(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "KTE-H3-pending-queue-builder",
    })
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read()

class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep GitHub credentials on api.github.com; never forward them to blob storage."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def download_artifact(repo, artifact_id, token):
    url = f"{API}/repos/{repo}/actions/artifacts/{artifact_id}/zip"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "KTE-H3-pending-queue-builder",
    })
    opener = urllib.request.build_opener(NoRedirect)
    try:
        response = opener.open(req, timeout=90)
    except urllib.error.HTTPError as redirect:
        if redirect.code not in (301, 302, 303, 307, 308):
            raise
        location = redirect.headers.get("Location")
        if not location:
            raise QueueError(
                f"GitHub artifact {artifact_id} redirect has no download location"
            ) from redirect
        # The signed URL is a separate storage host: do not forward GitHub auth.
        response = urllib.request.urlopen(location, timeout=90)
    with response:
        blob = response.read()
    if blob[:2] != b"PK":
        raise QueueError(f"artifact {artifact_id} download is not a ZIP stream")
    return blob

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def clean(value):
    """Recursively remove prohibited fields; never infer values or timestamps."""
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()
                if not FORBIDDEN_KEY.search(str(k))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value

def season_from_path(path):
    match = SEASON_RE.search(path)
    if not match:
        return None
    return match.group(0).replace("_", "/").replace("-", "/")

def classify(path, payload, source_repo):
    p = path.lower()
    if DERIVED_PATH.search(p):
        return "DERIVED_AUDIT_RECORD", "DERIVED_AUDIT_ONLY"
    if RETROSPECTIVE_PATH.search(p):
        return "RETROSPECTIVE_AGGREGATE", "EXCLUDED_RETROSPECTIVE"
    if POST_MATCH_PATH.search(p):
        return "POST_MATCH_OBSERVATION", "POST_MATCH_ONLY"
    if "transfer" in p:
        return "TRANSFER_OBSERVATION", "REVIEW_REQUIRED"
    if "openfootball" in p or "football-charts" in p or "fixture" in p:
        return "FIXTURE_CANDIDATE", "PENDING_EVIDENCE"
    if "event" in p or "match" in p:
        return "MATCH_SOURCE_RECORD", "PENDING_EVIDENCE"
    if "squad" in p or "roster" in p:
        return "SQUAD_SNAPSHOT", "REVIEW_REQUIRED"
    return "SOURCE_ARCHIVE_RECORD", "PENDING_EVIDENCE"

def find_identifier(value, names):
    """Read an identifier only when an explicit source field exists."""
    wanted = {name.lower() for name in names}
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in wanted and item not in (None, ""):
                return str(item)
        for item in value.values():
            found = find_identifier(item, names)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = find_identifier(item, names)
            if found is not None:
                return found
    return None

def league_from_path(path):
    p = path.lower()
    for token, label in (("greece", "Greece"), ("greek", "Greece"), ("stoiximan", "Greece"), ("italy", "Italy"), ("serie_a", "Italy"), ("serie-a", "Italy"), ("japan", "Japan"), ("j1", "Japan"), ("turkey", "Turkey"), ("turkish", "Turkey"), ("1_lig", "Turkey")):
        if token in p:
            return label
    return None

def emit(out, *, repo, artifact_id, artifact_name, run_id, path, fmt,
         payload, ordinal, archive_chain, member_sha):
    kind, status = classify(path, payload, repo)
    record = {
        "record_id": f"{repo}:{artifact_id}:{path}:{ordinal}",
        "record_type": kind,
        "source_repository": repo,
        "source_artifact_id": artifact_id,
        "source_artifact_name": artifact_name,
        "source_workflow_run_id": run_id,
        "source_archive_path": path,
        "source_archive_chain": archive_chain,
        "source_member_sha256": member_sha,
        "source_format": fmt,
        "league": league_from_path(path),
        "league_id": find_identifier(payload, ("league_id", "competition_id", "tournament_id")),
        "season": season_from_path(path),
        "source_match_id": find_identifier(payload, ("match_id", "fixture_id", "event_id", "eventId")),
        "source_player_id": find_identifier(payload, ("player_id", "playerId")),
        "source_team_id": find_identifier(payload, ("team_id", "teamId", "club_id")),
        "source_published_at_utc": None,
        "source_available_at_utc": None,
        "source_observed_at_utc": None,
        "source_collected_at_utc": None,
        "target_fixture_event_id": None,
        "target_fixture_kickoff_utc": None,
        "h3_cutoff_utc": None,
        "h3_evidence_reference": None,
        "h3_validation_status": status,
        "temporal_eligibility": "NOT_CERTIFIED",
        "payload": clean(payload),
    }
    out.write((json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode())

def emit_json(out, repo, aid, aname, runid, path, raw, chain, member_sha):
    try:
        value = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        emit(out, repo=repo, artifact_id=aid, artifact_name=aname, run_id=runid,
             path=path, fmt="json_unparsed", payload={"parse_error": "invalid_or_unreadable_json", "byte_length": len(raw), "content_sha256": member_sha},
             ordinal=0, archive_chain=chain, member_sha=member_sha)
        return 1
    # Expand arrays into individual records; do not merge records or objects.
    records = value if isinstance(value, list) else [value]
    for i, item in enumerate(records, 1):
        emit(out, repo=repo, artifact_id=aid, artifact_name=aname, run_id=runid,
             path=path, fmt="json", payload=item, ordinal=i,
             archive_chain=chain, member_sha=member_sha)
    return len(records)

def process_zip(out, blob, *, repo, aid, aname, runid, archive_label,
                chain=(), depth=0, budget=None):
    if depth > MAX_NESTED_ZIP_DEPTH:
        raise QueueError(f"nested ZIP depth exceeded at {archive_label}")
    budget = budget if budget is not None else {"uncompressed": 0}
    count = 0
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            if info.file_size > MAX_MEMBER_BYTES:
                raise QueueError(f"oversized archive member: {archive_label}!{info.filename}")
            budget["uncompressed"] += info.file_size
            if budget["uncompressed"] > MAX_TOTAL_UNCOMPRESSED:
                raise QueueError("total uncompressed artifact size limit exceeded")
            raw = archive.read(info)
            path = f"{archive_label}!{info.filename}"
            digest = sha256(raw)
            suffix = info.filename.lower().rsplit(".", 1)[-1] if "." in info.filename else ""
            if suffix == "zip" or raw[:4] == b"PK\x03\x04":
                count += process_zip(out, raw, repo=repo, aid=aid, aname=aname,
                                     runid=runid, archive_label=path,
                                     chain=chain + (archive_label,), depth=depth+1, budget=budget)
            elif suffix == "json":
                count += emit_json(out, repo, aid, aname, runid, path, raw,
                                   chain + (archive_label,), digest)
            elif suffix == "csv":
                try:
                    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
                    for i, row in enumerate(rows, 1):
                        emit(out, repo=repo, artifact_id=aid, artifact_name=aname,
                             run_id=runid, path=path, fmt="csv", payload=row,
                             ordinal=i, archive_chain=chain + (archive_label,),
                             member_sha=digest)
                        count += 1
                except (UnicodeDecodeError, csv.Error) as exc:
                    emit(out, repo=repo, artifact_id=aid, artifact_name=aname,
                         run_id=runid, path=path, fmt="csv_unparsed",
                         payload={"parse_error": str(exc), "byte_length": len(raw)},
                         ordinal=0, archive_chain=chain + (archive_label,),
                         member_sha=digest)
                    count += 1
            else:
                emit(out, repo=repo, artifact_id=aid, artifact_name=aname,
                     run_id=runid, path=path, fmt=suffix or "binary_metadata",
                     payload={"byte_length": len(raw), "content_sha256": digest},
                     ordinal=0, archive_chain=chain + (archive_label,),
                     member_sha=digest)
                count += 1
    return count

def artifact_metadata(repo, artifact_id, token):
    return json.loads(api_get(
        f"{API}/repos/{repo}/actions/artifacts/{artifact_id}", token
    ).decode())

def main():
    public_token = os.environ.get("GITHUB_TOKEN")
    private_token = os.environ.get("KENNY_SOURCE_REPO_TOKEN")
    if not public_token:
        raise QueueError("GITHUB_TOKEN is required")
    if not private_token:
        raise QueueError("KENNY_SOURCE_REPO_TOKEN is required for private source artifacts")
    total = 0
    artifact_count = 0
    with gzip.open(OUT, "wb", compresslevel=6) as out:
        manifest = {
            "record_type": "QUEUE_MANIFEST", "schema_version": "2.0",
            "scope": ["Greece", "Italy", "Japan", "Turkey"],
            "historical_seasons": ["2023/24", "2024/25", "2025/26"],
            "live_tracking_season": "2026/27",
            "h3_rule": "source_available_at_utc <= target_fixture_kickoff_utc - 3 hours",
            "missing_evidence": "null", "default_temporal_eligibility": "NOT_CERTIFIED",
            "source_records_preserved_without_merging": True, "prohibited_fields_redacted": True, "automatic_deduplication": False,
            "json_arrays_expanded": True, "nested_zip_recursion": True,
            "forbidden_fields_removed": ["odds", "cotes", "bookmaker", "H2H",
                "transfer fees", "market values", "spending", "income", "balances"],
            "training_performed": False, "neon_writes_performed": False,
            "workflow_run_started_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        out.write((json.dumps(manifest, separators=(",", ":")) + "\n").encode())
        for repo, ids, token in (
            (PUBLIC_REPO, sorted(PUBLIC_ARTIFACT_IDS), public_token),
            (PRIVATE_REPO, sorted(PRIVATE_ARTIFACT_IDS), private_token),
        ):
            for aid in ids:
                metadata = artifact_metadata(repo, aid, token)
                if metadata.get("expired"):
                    raise QueueError(f"artifact {aid} in {repo} is expired")
                blob = download_artifact(repo, aid, token)
                total += process_zip(out, blob, repo=repo, aid=aid,
                    aname=metadata.get("name"), runid=metadata.get("workflow_run", {}).get("id"),
                    archive_label=f"artifact-{aid}.zip")
                artifact_count += 1
    print(f"artifacts_processed={artifact_count}")
    print(f"records_written={total}")
    print(f"output={OUT}")
    print(f"bytes={os.path.getsize(OUT)}")

if __name__ == "__main__":
    main()
