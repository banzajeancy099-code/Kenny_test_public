#!/usr/bin/env python3
"""Evidence-based classification of Italy queue rows with null top-level season."""
import argparse, collections, csv, gzip, json, os

VALID={"2023_24":"2023/24","2024_25":"2024/25","2025_26":"2025/26"}
LABELS={"23/24":"2023/24","2023/24":"2023/24","24/25":"2024/25","2024/25":"2024/25","25/26":"2025/26","2025/26":"2025/26"}

def check_collective(root):
    p=os.path.join(root,"audit_report.json")
    d=json.load(open(p,encoding="utf-8"))
    it=d.get("leagues",{}).get("italy",{})
    if d.get("season")!="2023/24" or it.get("league")!="Italy Serie A" or it.get("matches")!=380:
        raise SystemExit("Collective source artifact does not prove Italy Serie A 2023/24")

def has_dirs(root, paths):
    for p in paths:
        if not os.path.isdir(os.path.join(root,p)):
            raise SystemExit("Missing source-scope evidence directory: "+p)

def classify(r, ev):
    typ=r.get("record_type","")
    full=r.get("source_archive_path") or ""
    path=full.split("!",1)[-1]
    p=r.get("payload") or {}
    if typ in ("SQUAD_SNAPSHOT","TRANSFER_OBSERVATION") or (typ=="SOURCE_ARCHIVE_RECORD" and path.endswith("/record.json")):
        label=LABELS.get(str(p.get("season_label") or ""))
        year=str(p.get("season") or "")
        expected={"2023":"2023/24","2024":"2024/25","2025":"2025/26"}.get(year)
        if label and label==expected and ("/"+year+"/") in full:
            return label,"ASSIGNED_SINGLE_SEASON","payload.season + payload.season_label + source archive season directory","Season of archived squad/transfer dataset only; not effective transfer date or H-3 proof."
        raise SystemExit("Conflicting explicit season metadata: "+str(r.get("record_id")))
    if typ=="SOURCE_ARCHIVE_RECORD" and path.startswith("competitions/lot7_italy_serie_a_"):
        year=str(p.get("season") or "")
        season={"2023":"2023/24","2024":"2024/25","2025":"2025/26"}.get(year)
        if season and p.get("name")=="Serie A" and ("serie_a_"+year+".json") in path:
            return season,"ASSIGNED_SINGLE_SEASON","payload.season + year-specific Serie A competition archive path","Competition season metadata only; not a match-level observation."
        raise SystemExit("Conflicting competition metadata: "+str(r.get("record_id")))
    if typ=="SOURCE_ARCHIVE_RECORD" and path in ("italy_collective_by_phase.csv","italy_collective_by_club.csv"):
        check_collective(ev["collective"])
        return "2023/24","ASSIGNED_SINGLE_SEASON","run 49342066826 / artifact 16784802194 / audit_report.json season 2023/24 / Italy Serie A 380 matches","Retrospective descriptive aggregates, not certified predictors."
    if path=="italy_historical_collection.log":
        has_dirs(ev["collection"],["data/raw/bzzoiro_historical/italy_serie_a/2023_24","data/raw/bzzoiro_historical/italy_serie_a/2024_25","data/raw/bzzoiro_historical/italy_serie_a/2025_26"])
        return "MULTI:2023/24|2024/25|2025/26","MULTI_SEASON_METADATA","run 49833693697 / artifact 17029916498 / source archive contains all three Italy season folders","Operational log; not a sports observation."
    if path=="italy_team_player_stats_recovery.log":
        has_dirs(ev["recovery"],["data/raw/bzzoiro_historical/italy_serie_a/2024_25","data/raw/bzzoiro_historical/italy_serie_a/2025_26"])
        return "MULTI:2024/25|2025/26","MULTI_SEASON_METADATA","run 49889088657 / artifact 17039559991 / recovery archive contains both season folders","Operational log; not a player or match observation."
    if path=="artifacts/italy_club_stat_typed_audit/typed_audit_report.json":
        if set((p.get("seasons") or {}).keys())==set(VALID):
            return "MULTI:2023/24|2024/25|2025/26","MULTI_SEASON_METADATA","payload.seasons + artifact 17045287054","Cross-season audit metadata."
        raise SystemExit("Unexpected typed audit season scope")
    if path=="artifacts/football_charts_italy/audit.json":
        if set((p.get("season_counts") or {}).keys())=={"2023-24","2024-25","2025-26"}:
            return "MULTI:2023/24|2024/25|2025/26","MULTI_SEASON_METADATA","payload.season_counts + artifact 17049769296","Cross-season audit metadata, not a match row."
        raise SystemExit("Unexpected Football Charts season scope")
    if path=="football_charts_italy_audit.log":
        return "MULTI:2023/24|2024/25|2025/26","MULTI_SEASON_METADATA","same artifact 17049769296 as three-season Football Charts audit","Operational log; not a sports observation."
    if path.startswith("artifacts/datafc_italy_pilot/"):
        return "NON_SEASON_SPECIFIC","NON_SEASON_SPECIFIC_METADATA","DataFC pilot scope: Italy / Serie A tournament discovery and season listing only; run 49897710313","Discovery/signature/error records only; HTTP 403, no season dataset recovered."
    raise SystemExit("Unclassified row: "+str(r.get("record_id"))+" / "+path)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",required=True); ap.add_argument("--evidence-collective",required=True)
    ap.add_argument("--evidence-collection",required=True); ap.add_argument("--evidence-recovery",required=True)
    ap.add_argument("--out",required=True); a=ap.parse_args()
    ev={"collective":a.evidence_collective,"collection":a.evidence_collection,"recovery":a.evidence_recovery}
    candidates=[]
    for root,_,files in os.walk(a.source):
        candidates += [os.path.join(root,n) for n in files if n.endswith("kte_h3_pending_data_queue.jsonl.gz")]
    if len(candidates)!=1: raise SystemExit("Expected exactly one source queue gzip")
    rows=[]
    with gzip.open(candidates[0],"rt",encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r.get("league")!="Italy" or r.get("season") is not None: continue
            p=r.get("payload") or {}
            if r.get("record_type")=="DERIVED_AUDIT_RECORD" and p.get("season") in VALID: continue
            season,status,basis,limits=classify(r,ev)
            rows.append({"record_id":r.get("record_id"),"record_type":r.get("record_type"),
                "source_artifact_id":r.get("source_artifact_id"),"source_workflow_run_id":r.get("source_workflow_run_id"),
                "source_archive_path":r.get("source_archive_path"),"source_format":r.get("source_format"),
                "source_match_id":r.get("source_match_id"),"source_player_id":r.get("source_player_id"),"source_team_id":r.get("source_team_id"),
                "payload_season":p.get("season"),"payload_season_label":p.get("season_label"),
                "season_classification":season,"classification_status":status,"evidence_basis":basis,"limitations":limits})
    statuses=collections.Counter(x["classification_status"] for x in rows)
    seasons=collections.Counter(x["season_classification"] for x in rows if x["classification_status"]=="ASSIGNED_SINGLE_SEASON")
    if len(rows)!=334 or dict(statuses)!={"ASSIGNED_SINGLE_SEASON":323,"MULTI_SEASON_METADATA":5,"NON_SEASON_SPECIFIC_METADATA":6}:
        raise SystemExit("Unexpected row/status totals: "+str(len(rows))+" "+str(dict(statuses)))
    if dict(seasons)!={"2023/24":201,"2024/25":61,"2025/26":61}: raise SystemExit("Unexpected season totals: "+str(dict(seasons)))
    os.makedirs(a.out,exist_ok=True)
    with open(os.path.join(a.out,"REGISTRE_CLASSEMENT_334_SAISONS_ITALIE.csv"),"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summary={"status":"PASS","source_queue_run_id":50011002561,"source_queue_artifact_id":17094639327,
        "source_queue_zip_sha256":"934345fd8f4c0ef054156e10ffcf4debff5d50515b0d2ba90745933bb07aa50",
        "source_rows_reviewed":334,"single_season_assigned":323,"single_season_counts":dict(seasons),
        "multi_season_metadata":5,"non_season_specific_metadata":6,"unclassified":0,
        "training":False,"neon_writes":False,"bzzoiro_calls":0,"deployment":False,"raw_source_modified":False}
    with open(os.path.join(a.out,"REGISTRE_CLASSEMENT_334_SAISONS_ITALIE_SUMMARY.json"),"w",encoding="utf-8") as f:
        json.dump(summary,f,ensure_ascii=False,indent=2); f.write("\n")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
