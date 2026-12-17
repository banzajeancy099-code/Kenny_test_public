#!/usr/bin/env python3
"""Recover Italian mercato records from existing GitHub Actions artifacts only."""
from __future__ import annotations
import csv, gzip, hashlib, io, json, os, re, subprocess, sys, zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import requests

OWNER="banzajeancy099-code"
REPOS=[
"Kenny-backend-","kenny-frontend","test-app-kenny","Kenny-recherche-","test-app-5","test-app-7",
"kenny-jeancy-mvdywgec","kenny-mar-mve1slz5","kenny-gemini-mve39i53","kenny-clo-mve6brg6",
"kenny-kenny-calculatrice-mvfdy94v","kenny-calculatrice-mvfe3b66","kenny-papa-mvfirt5x",
"kenny-teste-mvfliznn","kenny-teste-kenny-mvfpql93","kenny-projet-football-mvn7jmno",
"Kenny-football","Kenny-cloudflare-worker","Kenny-cloudflare","Kenny-cloudflare-worker-1",
"Kenny-web-","Kenny_football_v4","Kenny_test_public"
]
OUT=Path("data/italie/mercato_global")
NAME_RE=re.compile(r"(ital|serie.?a|transfer|mercato|arrival|affiliat|club.archive|season.club.player|bzzoiro.player.stats)",re.I)
FIN_RE=re.compile(r"(fee|transfer.?fee|market.?value|value.?eur|price|amount|currency|wage|salary|compensation|budget|revenue|expense)",re.I)
FIN_TEXT_RE=re.compile(r"(?:€|£|\\$)\\s*\\d|\\b\\d+(?:[.,]\\d+)?\\s*(?:EUR|USD|GBP|million|millions|M|K)\\b|ablöse|transfer\\s*fee|market\\s*value|salary|wage",re.I)
TRANSFER_KEYS={"transfer_date","transferdate","date","joined","left","player_id","player_name","from_team_id","to_team_id","from_team_name","to_team_name","transfer_type","transfer_id","player"}
def api_get(url,token):
    r=requests.get(url,headers={"Authorization":f"Bearer {token}","Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"},timeout=120)
    r.raise_for_status()
    return r
def list_artifacts(repo,token):
    rows=[]
    for page in range(1,11):
        d=api_get(f"https://api.github.com/repos/{OWNER}/{repo}/actions/artifacts?per_page=100&page={page}",token).json()
        batch=d.get("artifacts",[])
        rows.extend(batch)
        if len(batch)<100: break
    return rows
def clean(obj):
    """Remove financial fields and redact financial amounts embedded in free-text values."""
    if isinstance(obj,dict):
        return {str(k):clean(v) for k,v in obj.items() if not FIN_RE.search(str(k))}
    if isinstance(obj,list): return [clean(x) for x in obj]
    if isinstance(obj,str) and FIN_TEXT_RE.search(obj):
        return "[REDACTED_FINANCIAL_TEXT]"
    return obj
def norm(v):
    return re.sub(r"[^a-z0-9]+","",str(v or "").lower())
def is_italy(path,ctx):
    blob=(path+" "+json.dumps(ctx,ensure_ascii=False,default=str)[:6000]).lower()
    return any(x in blob for x in ("italy","italia","italian","serie a","serie_a","calcio","it1","italie"))
def transferish(d):
    if not isinstance(d,dict): return False
    keys={str(k).lower() for k in d}
    has_player=bool(keys & {"player_id","player_name","player","name"})
    has_move=bool(keys & {"transfer_date","transferdate","transfer_type","from_team_id","to_team_id","from_team_name","to_team_name","transfer_id","joined","left"})
    return has_player and has_move
def rows_from(obj,path,ctx=None,direction=None):
    ctx=dict(ctx or {})
    out=[]
    if isinstance(obj,dict):
        here=dict(ctx)
        for k in ("season","season_label","competition","competition_name","league","league_name","country","club","club_name","club_id","team","team_name"):
            if k in obj and isinstance(obj[k],(str,int,float)): here[k]=obj[k]
        for k,v in obj.items():
            low=str(k).lower()
            if low in ("arrivals","arrival"): out.extend(rows_from(v,path,here,"arrival")); continue
            if low in ("departures","departure"): out.extend(rows_from(v,path,here,"departure")); continue
            if isinstance(v,(dict,list)): out.extend(rows_from(v,path,here,direction))
        if transferish(obj) and is_italy(path,here):
            out.append({"path":path,"context":here,"direction":direction,"record":clean(obj)})
    elif isinstance(obj,list):
        for x in obj: out.extend(rows_from(x,path,ctx,direction))
    return out
def parse_member(name,raw):
    try:
        if name.lower().endswith((".json",".jsonl",".ndjson")):
            if name.lower().endswith((".jsonl",".ndjson")):
                vals=[json.loads(x) for x in raw.decode("utf-8-sig").splitlines() if x.strip()]
                return vals
            return [json.loads(raw.decode("utf-8-sig"))]
        if name.lower().endswith(".csv"):
            return [dict(x) for x in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))]
    except Exception:
        return []
    return []
def flat(row):
    rec=row["record"]; ctx=row["context"]
    def pick(*keys):
        for k in keys:
            if rec.get(k) not in (None,""): return rec.get(k)
        return None
    season=ctx.get("season_label") or ctx.get("season")
    comp=ctx.get("competition_name") or ctx.get("competition") or ctx.get("league_name") or ctx.get("league") or "Italy Serie A (path classified)"
    return {
      "season":season,"competition":comp,"direction":row.get("direction"),
      "player_id":pick("player_id","id"),"player_name":pick("player_name","name"),
      "from_team_id":pick("from_team_id","old_team_id","team_from_id"),
      "from_team_name":pick("from_team_name","old_team_name","team_from","from_team"),
      "to_team_id":pick("to_team_id","new_team_id","team_to_id"),
      "to_team_name":pick("to_team_name","new_team_name","team_to","to_team"),
      "transfer_date_declared":pick("transfer_date","transferDate","date","joined","left"),
      "transfer_type":pick("transfer_type","type","status"),
      "date_semantics":"PROVIDER_DECLARED_UNKNOWN",
      "source_repo":row["repo"],"artifact_id":row["artifact_id"],
      "artifact_name":row["artifact_name"],"source_path":row["path"],
      "source_sha256":row["source_sha256"],
      "record_json":json.dumps(rec,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    }
def write_csv(path,rows,fields):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
def main():
    token=os.getenv("KENNY_SOURCE_REPO_TOKEN","").strip()
    if not token:
        print("ERROR: secret KENNY_SOURCE_REPO_TOKEN is required for cross-repository artifact reads.",file=sys.stderr); return 2
    OUT.mkdir(parents=True,exist_ok=True)
    manifest=[]; occurrences=[]; evidence=[]; errors=[]
    sess=requests.Session()
    for repo in REPOS:
        try: artifacts=list_artifacts(repo,token)
        except Exception as e:
            errors.append({"repo":repo,"stage":"list_artifacts","error":str(e)[:500]}); continue
        for a in artifacts:
            name=a.get("name","")
            if a.get("expired") or not NAME_RE.search(name): continue
            aid=a["id"]
            try:
                url=f"https://api.github.com/repos/{OWNER}/{repo}/actions/artifacts/{aid}/zip"
                response=api_get(url,token)
                zbytes=response.content
                digest=hashlib.sha256(zbytes).hexdigest()
                manifest.append({"repo":repo,"artifact_id":aid,"artifact_name":name,"size_bytes":len(zbytes),"sha256":digest,"expired":False,"created_at":a.get("created_at"),"workflow_run_id":(a.get("workflow_run") or {}).get("id")})
                with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
                    for member in z.infolist():
                        if member.is_dir(): continue
                        mname=member.filename
                        if member.file_size>50_000_000: continue
                        raw=z.read(member)
                        values=parse_member(mname,raw)
                        if not values: continue
                        filehash=hashlib.sha256(raw).hexdigest()
                        is_italy_file=is_italy(mname,{})
                        # Keep source evidence documents from Italy-named files; event extraction is separate.
                        if is_italy_file and (re.search(r"(transfer|mercato|arrival|affiliat|roster|squad|player)",mname,re.I)):
                            evidence.append({"repo":repo,"artifact_id":aid,"artifact_name":name,"source_path":mname,"source_sha256":filehash,"content_json":json.dumps(clean(values),ensure_ascii=False,separators=(",",":"))})
                        for val in values:
                            for item in rows_from(val,mname):
                                item.update({"repo":repo,"artifact_id":aid,"artifact_name":name,"source_sha256":filehash})
                                occurrences.append(flat(item))
            except Exception as e:
                errors.append({"repo":repo,"artifact_id":aid,"artifact_name":name,"stage":"download_or_parse","error":str(e)[:500]})
    # Stable duplicate identity: use all declared identifiers and movement fields; retain ambiguous rows separately.
    seen={}; unique=[]; no_key=[]
    for r in occurrences:
        keyparts=[r.get("season"),r.get("player_id"),r.get("from_team_id"),r.get("to_team_id"),r.get("transfer_date_declared"),r.get("transfer_type"),r.get("direction")]
        if not r.get("player_id") and not r.get("player_name"): keyparts=[]
        if keyparts:
            key=hashlib.sha256("|".join(norm(x) for x in keyparts).encode()).hexdigest()
            r["dedup_key"]=key
            if key not in seen:
                seen[key]=r; unique.append(r)
        else:
            r["dedup_key"]=""; no_key.append(r); unique.append(r)
    fields=["season","competition","direction","player_id","player_name","from_team_id","from_team_name","to_team_id","to_team_name","transfer_date_declared","date_semantics","transfer_type","source_repo","artifact_id","artifact_name","source_path","source_sha256","dedup_key","record_json"]
    write_csv(OUT/"transfer_occurrences.csv",occurrences,fields)
    write_csv(OUT/"transfers_unique.csv",unique,fields)
    write_csv(OUT/"source_manifest.csv",manifest,list(manifest[0]) if manifest else ["repo","artifact_id","artifact_name","size_bytes","sha256","expired","created_at","workflow_run_id"])
    write_csv(OUT/"recovery_errors.csv",errors,["repo","artifact_id","artifact_name","stage","error"])
    evidence_path=OUT/"italy_mercato_evidence.jsonl.gz"
    with gzip.open(evidence_path,"wt",encoding="utf-8",compresslevel=9) as f:
        for x in evidence: f.write(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\\n")
    (OUT/"italy_mercato_evidence.jsonl").unlink(missing_ok=True)
    byrepo=Counter(x["source_repo"] for x in occurrences); byseason=Counter(str(x.get("season") or "SEASON_UNKNOWN") for x in occurrences)
    summary={
      "generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "scope":"all 23 repositories listed in this workflow; non-expired GitHub Actions artifacts whose names indicate Italy, transfers, mercato, arrivals, affiliations, rosters, squads or player stats",
      "repositories_scanned":len(REPOS),"artifact_archives_downloaded":len(manifest),
      "archive_bytes":sum(x["size_bytes"] for x in manifest),
      "transfer_occurrences":len(occurrences),"transfer_unique_deduped":len(unique),
      "duplicate_occurrences_collapsed_in_unique_view":len(occurrences)-len(unique),
      "evidence_documents":len(evidence),"evidence_archive":"italy_mercato_evidence.jsonl.gz","evidence_archive_bytes":evidence_path.stat().st_size,"download_or_parse_errors":len(errors),
      "occurrences_by_repository":dict(byrepo),"occurrences_by_season":dict(byseason),
      "date_semantics":"All transfer dates remain provider-declared; no date is certified as effective without independent source evidence.",
      "financial_fields":"Excluded recursively from derived records.",
      "source_archives":"Original GitHub Actions artifacts remain immutable and are identified in source_manifest.csv.",
      "database_writes":False,"training":False,"deployment":False,"odds":False,"h2h":False
    }
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    # GitHub Actions commits only the recovered audit files on the working branch.
    subprocess.run(["git","config","user.name","github-actions[bot]"],check=True)
    subprocess.run(["git","config","user.email","41898282+github-actions[bot]@users.noreply.github.com"],check=True)
    subprocess.run(["git","add",str(OUT)],check=True)
    changed=subprocess.run(["git","diff","--cached","--quiet"])
    if changed.returncode==1:
        subprocess.run(["git","commit","-m","Recover and index Italian mercato records from GitHub artifacts"],check=True)
        subprocess.run(["git","push"],check=True)
    elif changed.returncode!=0:
        raise RuntimeError("git diff failed")
    return 0 if not errors else 1
if __name__=="__main__": raise SystemExit(main())
