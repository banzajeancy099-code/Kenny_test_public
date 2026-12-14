#!/usr/bin/env python3
"""Six logical, read-only Bzzoiro team-form lookups with one-key failover on HTTP 429."""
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
    keys = [
        ("BZZOIRO_API_KEY_5", os.environ.get("BZZOIRO_API_KEY_5")),
        ("BZZOIRO_API_KEY", os.environ.get("BZZOIRO_API_KEY")),
    ]
    keys = [(name, value) for name, value in keys if value]
    if not keys:
        raise SystemExit("No Bzzoiro API secret configured; no requests sent.")
    active_index = 0
    OUT.mkdir(parents=True, exist_ok=True)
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
                raise SystemExit(f"{label}: no row with kickoff/team IDs; no API calls made for this league.")
            candidates.sort(key=lambda x:x[0])
            kickoff, home_id, away_id, row = candidates[len(candidates)//2]
            cutoff = (kickoff.astimezone(timezone.utc)-timedelta(hours=3)).isoformat(timespec="seconds").replace("+00:00","Z")
            for side, team_id in (("home",home_id),("away",away_id)):
                params = {"date_to":cutoff,"league_id":league_id,"last":10}
                url = f"{BASE}/teams/{team_id}/form/"
                attempts = []
                final_response = None
                final_body = None
                # One logical lookup. If the active key receives 429, switch once
                # to the other configured key and retry this same lookup.
                for attempt_no in range(2):
                    key_name, token = keys[active_index]
                    headers = {"Authorization": f"Token {token}", "Accept": "application/json"}
                    try:
                        response = requests.get(url, params=params, headers=headers, timeout=30)
                        try:
                            body = response.json()
                        except ValueError:
                            body = {"body_preview":response.text[:1000]}
                        attempts.append({
                            "key_secret_name":key_name,
                            "http_status":response.status_code,
                            "response_headers":{"date":response.headers.get("Date"),
                              "last_modified":response.headers.get("Last-Modified"),
                              "etag":response.headers.get("ETag")},
                            "response_body":body,
                        })
                        final_response, final_body = response, body
                        if response.status_code == 429 and attempt_no == 0 and len(keys) == 2:
                            active_index = 1 - active_index
                            continue
                        break
                    except requests.RequestException as exc:
                        attempts.append({"key_secret_name":key_name,"error_type":type(exc).__name__,
                          "error":str(exc)[:300]})
                        break
                status = final_response.status_code if final_response is not None else None
                classification = "RECONSTRUCTION_OK" if final_response is not None and final_response.ok else "NOT_CERTIFIED"
                results.append({
                    "league":label,"league_id":league_id,"event_id":row.get("event_id"),
                    "kickoff_utc":kickoff.astimezone(timezone.utc).isoformat(),
                    "cutoff_utc":cutoff,"side":side,"team_id":team_id,
                    "http_status":status,"attempts":attempts,
                    "failover_used":len(attempts) > 1,
                    "classification":classification
                })
    payload = {"scope":"six_logical_team_form_lookups","read_only":True,
      "training":False,"neon_writes":False,"deployment":False,
      "key_policy":"Start with BZZOIRO_API_KEY_5; on HTTP 429 switch to the other configured key and retry that lookup. Continue with the active key.",
      "note":"A successful date_to reconstruction does not prove original historical publication time or absence of later corrections. Each lookup may cause one extra HTTP attempt if a 429 triggers failover.",
      "logical_lookup_count":len(results),"http_attempt_count":sum(len(x["attempts"]) for x in results),
      "results":results}
    raw=json.dumps(payload,ensure_ascii=False,indent=2).encode()
    (OUT/"six_form_probe.json").write_bytes(raw)
    (OUT/"six_form_probe.sha256").write_text(hashlib.sha256(raw).hexdigest()+"  six_form_probe.json\n")
    print(json.dumps({"logical_lookup_count":len(results),
      "http_attempt_count":payload["http_attempt_count"],
      "statuses":[x.get("http_status") for x in results],
      "failovers":[x["failover_used"] for x in results],
      "classifications":[x["classification"] for x in results],
      "artifact":"six_form_probe.json"},ensure_ascii=False))

if __name__=="__main__":
    main()
