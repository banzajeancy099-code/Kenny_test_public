#!/usr/bin/env python3
"""Build a safe, first-season-only archive from approved private Actions artifacts."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

SOURCES = {
    "greece": {"artifact_id": 16506505694, "season_id": "362", "rows": 240},
    "italy": {"artifact_id": 16505049568, "season_id": "356", "rows": 380},
    "turkey": {"artifact_id": 16505505500, "season_id": "2204", "rows": 311},
}
H2H = {"h2h_prior_matches", "h2h_prior_home_wins", "h2h_prior_draws",
       "h2h_prior_away_wins", "h2h_last5_matches", "h2h_last5_home_goals",
       "h2h_last5_away_goals", "source_h2h_used"}

def read_artifact(path: Path, lot: str):
    with zipfile.ZipFile(path) as source:
        names=set(source.namelist())
        for required in ("training_dataset.csv", "training_dataset_summary.json"):
            if required not in names:
                raise ValueError(f"{lot}: artifact missing {required}")
        rows=list(csv.DictReader(io.StringIO(source.read("training_dataset.csv").decode("utf-8-sig"))))
        original=json.loads(source.read("training_dataset_summary.json"))
    cfg=SOURCES[lot]
    selected=[r for r in rows if r.get("season_id")==cfg["season_id"]]
    if len(selected)!=cfg["rows"]:
        raise ValueError(f"{lot}: expected {cfg['rows']} rows for season {cfg['season_id']}, got {len(selected)}")
    if not original.get("preliminary_training_ready") is True:
        raise ValueError(f"{lot}: source artifact is not preliminarily ready")
    if original.get("odds_used") is not False or original.get("database_written") is not False:
        raise ValueError(f"{lot}: unsafe source flags")
    if len({r.get("event_id") for r in selected}) != len(selected):
        raise ValueError(f"{lot}: duplicate event IDs")
    phases={int(r["phase_6"]) for r in selected if r.get("phase_6")}
    if phases != {1,2,3,4,5,6}:
        raise ValueError(f"{lot}: invalid six-phase coverage {sorted(phases)}")
    targets={r.get("target_result") for r in selected}
    if targets != {"H","D","A"}:
        raise ValueError(f"{lot}: incomplete 1X2 target classes")
    fields=list(rows[0].keys())
    kept=[c for c in fields if c.lower() not in H2H and "h2h" not in c.lower()]
    output=io.StringIO(newline="")
    writer=csv.DictWriter(output,fieldnames=kept,lineterminator="\n")
    writer.writeheader()
    writer.writerows({k:r.get(k,"") for k in kept} for r in selected)
    csv_bytes=output.getvalue().encode("utf-8")
    summary=dict(original)
    summary.update({
        "rows":len(selected),
        "season_id":cfg["season_id"],
        "preliminary_training_ready":True,
        "h2h_features_present":False,
        "h2h_columns_removed":True,
        "h2h_data_existed_in_source_but_all_h2h_columns_removed_before_modeling":True,
        "removed_h2h_columns":sorted(set(fields)-set(kept)),
        "odds_used":False,
        "database_written":False,
        "training_started":False,
        "status":"EXPLORATORY_NOT_CERTIFIED",
        "csv_sha256":hashlib.sha256(csv_bytes).hexdigest(),
        "imputation_applied":False,
        "model_matrix_used":False,
        "null_counts":{c:sum(1 for r in selected if r.get(c) is None or not str(r.get(c)).strip()) for c in kept},
        "source_artifact_id":cfg["artifact_id"],
        "temporal_availability_warning":"NOT_CERTIFIED: the historical 3-hour buffer is only a proxy and does not prove when source data became available before kickoff.",
        "source_dataset":"training_dataset.csv",
        "imputation_applied":False,
        "model_matrix_used":False,
        "null_counts":{c:sum(1 for r in selected if r.get(c) is None or not str(r.get(c)).strip()) for c in kept}
    })
    summary_bytes=(json.dumps(summary,ensure_ascii=False,indent=2)+"\n").encode()
    return csv_bytes, summary_bytes, {
        "rows":len(selected),
        "phase_counts":{str(p):sum(1 for r in selected if int(r["phase_6"])==p) for p in range(1,7)},
        "target_counts":{k:sum(1 for r in selected if r["target_result"]==k) for k in ("H","D","A")},
        "csv_sha256":hashlib.sha256(csv_bytes).hexdigest(),
        "h2h_columns_removed":True,
        "source_dataset":"training_dataset.csv",
        "imputation_applied":False,
        "model_matrix_used":False,
        "null_counts":{c:sum(1 for r in selected if r.get(c) is None or not str(r.get(c)).strip()) for c in kept}
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--greece",type=Path,required=True)
    ap.add_argument("--italy",type=Path,required=True)
    ap.add_argument("--turkey",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    paths={"greece":a.greece,"italy":a.italy,"turkey":a.turkey}
    contents={}
    details={}
    for lot,path in paths.items():
        csv_bytes,summary_bytes,meta=read_artifact(path,lot)
        contents[f"{lot}/training_dataset.csv"]=csv_bytes
        contents[f"{lot}/training_dataset_summary.json"]=summary_bytes
        details[lot]=meta
    manifest={
        "status":"EXPLORATORY_NOT_CERTIFIED",
        "season":"2023-24",
        "total_rows_expected":931,
        "training_started":False,
        "datasets":details,
        "h2h_columns_removed":True,
        "odds_used":False,
        "database_written":False,
        "source":"private GitHub Actions artifacts retrieved with a read-only Actions token",
        "temporal_availability":"NOT_CERTIFIED: historical source publication timestamps have not been verified.",
        "canonical_data":"unimputed training_dataset.csv with original nulls preserved",
        "imputation_applied":False,
        "model_matrix_included":False
    }
    contents["manifest.json"]=(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.output,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in contents.items():
            z.writestr(name,data)
    with zipfile.ZipFile(a.output) as z:
        assert set(z.namelist())==set(contents)
        assert json.loads(z.read("manifest.json"))["h2h_columns_removed"] is True
    print(json.dumps({"archive":str(a.output),"bytes":a.output.stat().st_size,"datasets":details},ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
