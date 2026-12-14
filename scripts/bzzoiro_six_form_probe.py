#!/usr/bin/env python3
"""Six-call, read-only Bzzoiro team-form proof of concept for 2023/24."""
import csv, io, json, os, zipfile, hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests

ARCHIVE = Path("data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip")
OUT = Path("artifacts/bzzoiro_six_form_probe")
LEAGUES = [
    ("greece", 24, "Greece Super League 1"),
    ("italy", 4, "Italy Serie A"),
    ("turkey", 107, "Turkey 1. Lig"),
]
BASE = "https://sports.bzzoiro.com/api/v2"

def first(row, names):
    for n in names:
        if n in row and row[n] not in ("", None):
            return row[n]
    raise KeyError("Missing expected column; tried " + ", ".join(names))

def main():
    token = os.environ.get("BZZOIRO_API_KEY_5") or os.environ.get("BZZOIRO_API_KEY")
    if not token:
        raise SystemExit("No Bzzoiro API secret configured; no requests sent.")
    OUT.mkdir(parents=True, exist_ok=True)
    sess = requests.Session()
    # Bzzoiro requires Authorization: Token <key>; a bare Token header returns 401.
    sess.headers.update({"Authorization": f"Token {token}", "Accept": "application/json"})
    results = []
    with zipfile.ZipFile(ARCHIVE) as zf:
        for key, league_id, label in LEAGUES:
            member = key + "/training_dataset_model.csv"
            rows = list(csv.DictReader(io.TextIOWrapper(zf.open(member), encoding="utf-8-sig")))
            candidates = []
            for row in rows:
                try:
                    kickoff = datetime.fromisoformat(first(row, ["kickoff_utc","match_date_utc","date_utc"]).replace("Z","+00:00"))
                    home_id = int(first(row, ["home_team_id","home_id","team_home_id"]))
                    away_id = int(first(row, ["away_team_id","away_id","team_away_id"]))
                    candidates.append((kickoff, home_id, away_id, row))
                except (KeyError, ValueError):
                    continue
            if not candidates:
                raise SystemExit(f"{label}: no row with kickoff/team IDs; zero API calls made for this league.")
            candidates.sort(key=lambda x:x[0])
            kickoff, home_id, away_id, row = candidates[len(candidates)//2]
            cutoff = (kickoff.astimezone(timezone.utc)-timedelta(hours=3)).isoformat(timespec="seconds").replace("+00:00","Z")
            for side, team_id in (("home",home_id),("away",away_id)):
                params = {"date_to":cutoff,"league_id":league_id,"last":10}
                url = f"{BASE}/teams/{team_id}/form/"
                try:
                    response = sess.get(url, params=params, timeout=30)
                    try: body = response.json()
                    except ValueError: body = {"body_preview":response.text[:1000]}
                    results.append({
                        "league":label,"league_id":league_id,"event_id":row.get("event_id"),
                        "kickoff_utc":kickoff.astimezone(timezone.utc).isoformat(),
                        "cutoff_utc":cutoff,"side":side,"team_id":team_id,
                        "http_status":response.status_code,
                        "response_headers":{"date":response.headers.get("Date"),
                          "last_modified":response.headers.get("Last-Modified"),
                          "etag":response.headers.get("ETag")},
                        "response_body":body,
                        "classification":"RECONSTRUCTION_OK" if response.ok else "NOT_CERTIFIED"
                    })
                except requests.RequestException as exc:
                    results.append({"league":label,"event_id":row.get("event_id"),
                      "cutoff_utc":cutoff,"side":side,"team_id":team_id,
                      "error_type":type(exc).__name__,"error":str(exc)[:300],
                      "classification":"NOT_CERTIFIED"})
    payload = {"scope":"exactly_six_team_form_requests","read_only":True,
      "training":False,"neon_writes":False,"deployment":False,
      "note":"Successful date_to reconstruction does not prove original historical publication time or absence of later corrections.",
      "request_count":len(results),"results":results}
    raw=json.dumps(payload,ensure_ascii=False,indent=2).encode()
    (OUT/"six_form_probe.json").write_bytes(raw)
    (OUT/"six_form_probe.sha256").write_text(hashlib.sha256(raw).hexdigest()+"  six_form_probe.json\n")
    print(json.dumps({"request_count":len(results),"statuses":[x.get("http_status",x.get("error_type")) for x in results],
      "classifications":[x["classification"] for x in results],"artifact":"six_form_probe.json"},ensure_ascii=False))

if __name__=="__main__": main()

# Corrected authentication header; probe scope remains exactly six requests.
