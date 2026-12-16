#!/usr/bin/env python3
"""Collect OpenFootball Git-history evidence for a conservative T-1h audit.

A Git commit proves that a repository snapshot existed by its committer timestamp.
It does NOT prove when the upstream provider first knew or published a fact.
This script therefore never certifies a field solely from Git history.
"""
from __future__ import annotations
import hashlib, json, os, re, sys, time
from datetime import datetime, timezone, timedelta
from urllib.error import HTTPError
from urllib.request import Request, urlopen

OWNER = "openfootball"
REPO = "italy"
API = f"https://api.github.com/repos/{OWNER}/{REPO}"
RAW = f"https://raw.githubusercontent.com/{OWNER}/{REPO}"
FILES = {
    "2023-24": ["2023-24/1-seriea.txt"],
    "2024-25": ["2024-25/1-seriea.txt"],
    "2025-26": ["2025-26/1-seriea-full.txt", "2025-26/1-seriea.txt"],
}
UA = "Kenny-OpenFootball-T1h-Audit/1.0"

def get(url):
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=45) as r:
        return r.read(), dict(r.headers)

def iso(s):
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)

def main():
    report = {
        "source": f"{OWNER}/{REPO}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "policy": "T-1h",
        "rule": "repository_snapshot_committer_time <= kickoff_utc - 1 hour",
        "seasons": {},
        "limitations": [
            "Git commit time proves repository presence, not upstream first-publication time.",
            "Per-match field certification requires an unambiguous UTC kickoff and a reliable match-to-historical-line mapping.",
            "A commit may contain post-match edits to other rows; file-level timestamps cannot certify every field.",
            "Missing or ambiguous evidence remains NOT_PROVEN; no imputation is performed."
        ],
        "training_writes": False,
        "database_writes": False,
        "certification": "NOT_CERTIFIED_BY_THIS_EVIDENCE_COLLECTION",
    }
    for season, paths in FILES.items():
        season_result = {"files": {}, "status": "EVIDENCE_COLLECTED_FIELD_LEVEL_REVIEW_REQUIRED"}
        for path in paths:
            url = f"{API}/commits?path={path}&per_page=100"
            try:
                body, _ = get(url)
                commits = json.loads(body)
                items = []
                for c in commits:
                    commit = c.get("commit", {})
                    committer = (commit.get("committer") or {}).get("date")
                    author = (commit.get("author") or {}).get("date")
                    items.append({
                        "sha": c.get("sha"),
                        "committer_at": committer,
                        "author_at": author,
                        "message": (commit.get("message") or "").splitlines()[0][:200],
                        "html_url": c.get("html_url"),
                    })
                # Current blob and hash are captured to anchor the examined revision.
                raw_url = f"{RAW}/master/{path}"
                raw, _ = get(raw_url)
                season_result["files"][path] = {
                    "history_entries_returned": len(items),
                    "history_limit": 100,
                    "history_may_be_truncated": len(items) == 100,
                    "commits": items,
                    "current_file_sha256": hashlib.sha256(raw).hexdigest(),
                    "current_file_bytes": len(raw),
                    "historical_content_snapshots_downloaded": False,
                    "match_level_T1h_certification": "NOT_PROVEN",
                    "reason": "Commit metadata alone cannot attribute each field to a pre-kickoff snapshot."
                }
            except Exception as e:
                season_result["files"][path] = {
                    "error": f"{type(e).__name__}: {e}",
                    "match_level_T1h_certification": "NOT_PROVEN"
                }
        report["seasons"][season] = season_result
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
