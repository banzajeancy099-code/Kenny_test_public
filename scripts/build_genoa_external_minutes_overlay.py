#!/usr/bin/env python3
"""Create an immutable, provenance-preserving external-minute overlay for Genoa 2023/24.

The Bzzoiro/KPE archive is never edited in place. A derived ZIP is created with
raw minutes and raw participation status retained in explicit columns. Only
numeric values from the 44-row KVE certificate are eligible for bridge use;
the one certified interval (2-3) is recorded but deliberately not coerced.
"""
import argparse, csv, hashlib, io, json, math, zipfile
from pathlib import Path
from datetime import datetime, timezone

MEMBER = "normalized/player_match_metrics_corrected.csv"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_csv_bytes(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))

def csv_bytes(rows, fields):
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode("utf-8")

def key(r):
    return "|".join([str(r.get("date",""))[:10], str(r.get("player_id","")), str(r.get("event_id", r.get("match_id","")))])

def numeric(v):
    try:
        x=float(str(v).strip())
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--certificate", required=True)
    ap.add_argument("--register", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--raw-capture-archive", required=True)
    ap.add_argument("--kte", required=True)
    ap.add_argument("--out-events", required=True)
    ap.add_argument("--out-archive", required=True)
    ap.add_argument("--out-overlay", required=True)
    ap.add_argument("--out-audit", required=True)
    a=ap.parse_args()

    archive_path=Path(a.archive)
    if archive_path.is_dir():
        other={p.relative_to(archive_path).as_posix():p.read_bytes()
               for p in archive_path.rglob("*") if p.is_file()}
        if MEMBER not in other:
            raise SystemExit("BLOCKED: normalized KPE CSV missing from downloaded artifact directory")
        source_bytes=other[MEMBER]
        source=read_csv_bytes(source_bytes)
        source_archive_io=io.BytesIO()
        with zipfile.ZipFile(source_archive_io,"w",zipfile.ZIP_DEFLATED) as sz:
            for n,b in other.items(): sz.writestr(n,b)
        archive=source_archive_io.getvalue()
    else:
        archive=archive_path.read_bytes()
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            if MEMBER not in z.namelist():
                raise SystemExit("BLOCKED: normalized KPE CSV missing from source archive")
            source_bytes=z.read(MEMBER)
            source=read_csv_bytes(source_bytes)
            other={n:z.read(n) for n in z.namelist() if n != MEMBER}

    cert=load_csv(a.certificate)
    register=load_csv(a.register)
    ledger=load_csv(a.ledger)
    if len(source)!=858:
        raise SystemExit(f"BLOCKED: expected 858 normalized source rows, got {len(source)}")
    source_keys=[key(r) for r in source]
    if len(set(source_keys))!=858:
        raise SystemExit("BLOCKED: duplicate player-match keys in normalized source")
    if len(cert)!=44 or len({r["player_match_key"] for r in cert})!=44:
        raise SystemExit("BLOCKED: certificate must contain exactly 44 unique cases")
    if len(ledger)!=44 or len({r["player_match_key"] for r in ledger})!=44:
        raise SystemExit("BLOCKED: external review ledger must contain exactly 44 unique cases")
    if len(register)!=68 or len({r["player_match_key"] for r in register})!=68:
        raise SystemExit("BLOCKED: reconciliation register must contain exactly 68 unique cases")

    cert_by_key={r["player_match_key"]:r for r in cert}
    ledger_by_key={r["player_match_key"]:r for r in ledger}
    register_by_key={r["player_match_key"]:r for r in register}
    source_by_key={key(r):r for r in source}
    if set(cert_by_key) != set(ledger_by_key):
        raise SystemExit("BLOCKED: certificate and external ledger key sets differ")

    derived=[]
    overlay=[]
    numeric_applied=0
    interval_count=0
    unmatched=[]
    for original in source:
        k=key(original)
        r=dict(original)
        raw_minutes=str(original.get("minutes",""))
        raw_status=str(original.get("participation_status",""))
        c=cert_by_key.get(k)
        external=""
        basis="BZZOIRO_RAW_UNCERTIFIED"
        cert_status=""
        sources=""
        confidence=""
        effective=raw_minutes
        status=raw_status
        if c:
            if k not in register_by_key or k not in ledger_by_key:
                unmatched.append(k)
            if str(c.get("training_eligible","")).strip().lower() not in ("false","0","no"):
                raise SystemExit(f"BLOCKED: certified minutes case unexpectedly training eligible: {k}")
            if c.get("certification_status") != "CERTIFIED_EXTERNAL_RECONCILIATION":
                raise SystemExit(f"BLOCKED: unexpected certification status for {k}")
            external=str(c.get("external_minutes_certified_reference","")).strip()
            cert_status=c.get("certification_status","")
            sources=c.get("external_sources_recorded","")
            confidence=c.get("confidence_at_review","")
            ext_num=numeric(external)
            if ext_num is not None:
                if ext_num < 0 or ext_num > 130:
                    raise SystemExit(f"BLOCKED: implausible certified minutes {external} for {k}")
                effective=str(int(ext_num) if ext_num.is_integer() else ext_num)
                basis="EXTERNAL_CERTIFIED_NUMERIC"
                numeric_applied += 1
                status="played" if ext_num > 0 else "unused_substitute"
            else:
                interval_count += 1
                basis="EXTERNAL_CERTIFIED_INTERVAL_NOT_APPLIED"
        r["minutes_raw_bzzoiro"]=raw_minutes
        r["participation_status_raw"]=raw_status
        r["minutes_external_certified"]=external
        r["minutes_basis"]=basis
        r["external_certification_status"]=cert_status
        r["external_sources_recorded"]=sources
        r["external_confidence"]=confidence
        r["minutes"]=effective
        r["participation_status"]=status
        derived.append(r)
        overlay.append({
            "player_match_key":k,"date":str(r.get("date",""))[:10],
            "event_id":r.get("event_id",""),"player_id":r.get("player_id",""),
            "player_name":r.get("player_name",""),"minutes_raw_bzzoiro":raw_minutes,
            "participation_status_raw":raw_status,"minutes_external_certified":external,
            "minutes_effective_for_bridge":effective,"minutes_basis":basis,
            "external_certification_status":cert_status,"external_sources_recorded":sources,
            "external_confidence":confidence,"training_eligible":"false"
        })
    if unmatched:
        raise SystemExit("BLOCKED: certificate references missing from register/ledger: "+", ".join(unmatched))
    if len(derived)!=858 or numeric_applied+interval_count!=44:
        raise SystemExit("BLOCKED: overlay row/certificate count mismatch")
    fields=list(derived[0].keys())
    out_csv=csv_bytes(derived,fields)
    overlay_fields=list(overlay[0].keys())
    overlay_csv=csv_bytes(overlay,overlay_fields)
    out_zip=io.BytesIO()
    with zipfile.ZipFile(out_zip,"w",zipfile.ZIP_DEFLATED) as z:
        for n,b in other.items(): z.writestr(n,b)
        z.writestr(MEMBER,out_csv)
        z.writestr("external_minutes_overlay_audit.json",json.dumps({
            "source_archive_sha256":sha(archive),
            "source_normalized_csv_sha256":sha(source_bytes),
            "derived_normalized_csv_sha256":sha(out_csv),
            "certificate_sha256":sha(Path(a.certificate).read_bytes()),
            "created_at_utc":datetime.now(timezone.utc).isoformat(),
            "source_rows":858,"overlay_rows":858,"certificate_rows":44,
            "numeric_certified_minutes_applied":numeric_applied,
            "certified_interval_rows_not_applied":interval_count,
            "raw_minutes_preserved_in_minutes_raw_bzzoiro":True,
            "source_archive_modified":False,"training_eligible":False,
            "neon_writes":False,"odds_used":False,"h2h_used":False
        },indent=2).encode())
    Path(a.out_archive).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out_archive).write_bytes(out_zip.getvalue())
    Path(a.out_overlay).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out_overlay).write_bytes(overlay_csv)
    # Compare shotmap goal markers with the independent final-score ledger.
    # A mismatch is a coverage warning, never an automatic score correction.
    raw_path=Path(a.raw_capture_archive)
    raw_member="bzzoiro_match_stats_shotmap_raw.json"
    if raw_path.is_dir():
        raw_file=raw_path/raw_member
        if not raw_file.exists():
            raise SystemExit("BLOCKED: raw Bzzoiro shotmap missing from downloaded artifact directory")
        shotmap_matches=json.loads(raw_file.read_text(encoding="utf-8-sig"))
    else:
        with zipfile.ZipFile(raw_path) as rz:
            if raw_member not in rz.namelist():
                raise SystemExit("BLOCKED: raw Bzzoiro shotmap archive/member missing")
            shotmap_matches=json.loads(rz.read(raw_member).decode("utf-8-sig"))
    shotmap_by_event={str(m.get("event_id")):m for m in shotmap_matches}
    kte_rows=load_csv(a.kte)
    geno_kte=[r for r in kte_rows if r.get("home_team_name")=="Genoa" or r.get("away_team_name")=="Genoa"]
    if len(geno_kte)!=38 or len(shotmap_by_event)!=38:
        raise SystemExit(f"BLOCKED: expected 38 KTE and shotmap fixtures, got {len(geno_kte)} and {len(shotmap_by_event)}")
    event_rows=[]
    score_goals_total=0
    shotmap_goals_total=0
    for m in geno_kte:
        eid=str(m.get("event_id"))
        raw=shotmap_by_event.get(eid)
        if raw is None:
            raise SystemExit(f"BLOCKED: shotmap missing event {eid}")
        hg=numeric(m.get("target_home_goals"))
        ag=numeric(m.get("target_away_goals"))
        if hg is None or ag is None:
            raise SystemExit(f"BLOCKED: final score missing for event {eid}")
        goals=[x for x in (raw.get("payload",{}).get("shotmap") or []) if str(x.get("type","")).lower()=="goal"]
        total=int(hg+ag)
        shot_count=len(goals)
        score_goals_total+=total
        shotmap_goals_total+=shot_count
        event_rows.append({
            "event_id":eid,"date":m.get("kickoff_utc","")[:10],
            "home_team":m.get("home_team_name",""),"away_team":m.get("away_team_name",""),
            "final_score":f"{int(hg)}-{int(ag)}","score_goal_total":total,
            "shotmap_goal_events":shot_count,"score_minus_shotmap_goals":total-shot_count,
            "shotmap_goal_player_ids":";".join(str(x.get("player_id","")) for x in goals),
            "status":"SHOTMAP_COUNT_MATCH" if total==shot_count else "GAP_REQUIRES_OFFICIAL_EVENT_RECONCILIATION"
        })
    event_fields=list(event_rows[0].keys())
    event_csv=csv_bytes(event_rows,event_fields)
    Path(a.out_events).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out_events).write_bytes(event_csv)
    audit={
        "status":"EXTERNAL_MINUTES_OVERLAY_BUILT_READ_ONLY",
        "team":"Genoa","competition":"Serie A","season":"2023/24",
        "source_rows":858,"overlay_rows":len(overlay),"distinct_player_match_keys":len(set(source_keys)),
        "certificate_rows":len(cert),"external_ledger_rows":len(ledger),
        "register_rows":len(register),"certificate_ledger_key_match":True,
        "numeric_certified_minutes_applied":numeric_applied,
        "certified_interval_rows_not_applied":interval_count,
        "uncertified_rows_using_original_bzzoiro_minutes":858-44,
        "raw_minutes_preserved":True,"raw_participation_status_preserved":True,
        "source_archive_modified":False,"same_match_keys_changed":False,
        "training_eligible":False,"model_training":False,"neon_writes":False,
        "odds_used":False,"h2h_used":False,
        "source_archive_sha256":sha(archive),
        "source_normalized_csv_sha256":sha(source_bytes),
        "derived_normalized_csv_sha256":sha(out_csv),
        "certificate_sha256":sha(Path(a.certificate).read_bytes()),
        "register_sha256":sha(Path(a.register).read_bytes()),
        "ledger_sha256":sha(Path(a.ledger).read_bytes()),
        "overlay_csv_sha256":sha(overlay_csv),
        "derived_archive_sha256":sha(out_zip.getvalue()),
        "event_validation":{"fixtures":len(event_rows),"score_goals":score_goals_total,
            "shotmap_goal_events":shotmap_goals_total,
            "score_minus_shotmap_goal_events":score_goals_total-shotmap_goals_total,
            "interpretation":"Shotmap goal-marker coverage only; not a complete official event feed.",
            "event_csv_sha256":sha(event_csv)}
    }
    Path(a.out_audit).write_text(json.dumps(audit,indent=2),encoding="utf-8")
    print(json.dumps(audit,indent=2))

if __name__=="__main__":
    main()
