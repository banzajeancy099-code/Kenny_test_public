#!/usr/bin/env python3
"""Build a loss-preserving JSONL queue from GitHub Actions ZIP artifacts."""
import csv, gzip, io, json, os, re, sys, urllib.request, zipfile
from datetime import datetime, timezone

REPO = "banzajeancy099-code/Kenny_test_public"
ARTIFACT_IDS = [17084998349, 17029916498, 17045287054, 17043851384, 17086666010]
TOKEN = os.environ["GITHUB_TOKEN"]
API = "https://api.github.com"
OUT = "kte_italy_h3_pending_queue.jsonl.gz"
FORBIDDEN = re.compile(r"(odds?|cotes?|bookmaker|head.?to.?head|\\bh2h\\b)", re.I)

def api_get(url):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    return urllib.request.urlopen(req, timeout=90)

def download_artifact(artifact_id):
    with api_get(f"{API}/repos/{REPO}/actions/artifacts/{artifact_id}/zip") as r:
        return r.read()

def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if not FORBIDDEN.search(str(k))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value

def classify(path, artifact_id):
    p = path.lower()
    if "/events/" in p or p.endswith("/events.json"): return "MATCH_EVENT_CAPTURE", "PENDING_EVIDENCE"
    if "player" in p and ("match" in p or "log" in p): return "PLAYER_MATCH_LOG", "PENDING_EVIDENCE"
    if "transfer" in p: return "TRANSFER_OBSERVATION", "REVIEW_REQUIRED"
    if "season" in p and ("stat" in p or "player" in p): return "SEASON_AGGREGATE", "EXCLUDED_RETROSPECTIVE"
    if p.endswith(".csv") or "typed" in p: return "DERIVED_AUDIT_ROW", "DERIVED_AUDIT_ONLY"
    if artifact_id == 17086666010: return "TARGETED_MATCHDAY_AUDIT", "DERIVED_AUDIT_ONLY"
    return "SOURCE_ARCHIVE_RECORD", "PENDING_EVIDENCE"

def emit_record(out, artifact_id, path, fmt, payload, ordinal):
    kind, status = classify(path, artifact_id)
    rec = {
        "record_id": f"{artifact_id}:{path}:{ordinal}",
        "record_type": kind,
        "league": "Italy Serie A",
        "league_id": 4,
        "season": next((s for s in ("2023_24","2024_25","2025_26") if s in path), None),
        "source_artifact_id": artifact_id,
        "source_archive_path": path,
        "source_format": fmt,
        "source_published_at_utc": None,
        "source_available_at_utc": None,
        "source_collected_at_utc": None,
        "source_record_time_utc": None,
        "target_fixture_event_id": None,
        "target_fixture_kickoff_utc": None,
        "h3_cutoff_utc": None,
        "h3_evidence_reference": None,
        "h3_validation_status": status,
        "temporal_eligibility": "NOT_CERTIFIED",
        "payload": clean(payload),
    }
    out.write((json.dumps(rec, ensure_ascii=False, separators=(",",":"))+"\n").encode())

def main():
    total = 0
    seen_archives = set()
    with gzip.open(OUT, "wb", compresslevel=6) as out:
        header = {"record_type":"QUEUE_MANIFEST","schema_version":"1.0","league":"Italy Serie A","seasons":["2023/24","2024/25","2025/26"],"h3_rule":"source_available_at_utc <= target_kickoff_utc - 3 hours","default_status":"PENDING_EVIDENCE","raw_rows_preserved":True,"automatic_deduplication":False,"training_performed":False}
        out.write((json.dumps(header,separators=(",",":"))+"\n").encode())
        for aid in ARTIFACT_IDS:
            blob = download_artifact(aid)
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for info in z.infolist():
                    if info.is_dir(): continue
                    path = info.filename
                    if path in seen_archives and aid != 17084998349:
                        # Keep the same path from each artifact; source_artifact_id keeps provenance distinct.
                        pass
                    raw = z.read(info)
                    suffix = path.lower().rsplit(".",1)[-1] if "." in path else ""
                    if suffix == "json":
                        try: payload = json.loads(raw.decode("utf-8-sig"))
                        except Exception:
                            payload = {"raw_text":raw.decode("utf-8",errors="replace")}
                        emit_record(out, aid, path, "json", payload, 0); total += 1
                    elif suffix == "csv":
                        try:
                            text = raw.decode("utf-8-sig")
                            for i,row in enumerate(csv.DictReader(io.StringIO(text)),1):
                                emit_record(out, aid, path, "csv", row, i); total += 1
                        except Exception as e:
                            emit_record(out, aid, path, "csv_unparsed", {"error":str(e),"raw_text":raw.decode("utf-8",errors="replace")},0); total += 1
                    else:
                        emit_record(out, aid, path, suffix or "binary_metadata", {"byte_length":len(raw),"sha256_unavailable_in_queue":True},0); total += 1
                    seen_archives.add(path)
    print(f"records={total}")
    print(f"output={OUT}")
    print(f"bytes={os.path.getsize(OUT)}")

if __name__ == "__main__":
    main()
