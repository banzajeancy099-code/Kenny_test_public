#!/usr/bin/env python3
"""Exploratory first-season KTE baseline; never certifies temporal availability."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, log_loss

LOTS = {
    "greece": {"season_id": "362", "expected_rows": 240, "league": "Stoiximan Super League"},
    "italy": {"season_id": "356", "expected_rows": 380, "league": "Serie A"},
    "turkey": {"season_id": "2204", "expected_rows": 311, "league": "Trendyol 1. Lig"},
}
META = {
    "league","season_id","split","event_id","kickoff_utc","home_team_id","away_team_id",
    "home_team_name","away_team_name","stage","stage_name","round_number",
    "source_h2h_used","temporal_cutoff","phase_fraction",
}
def run(lot: str, input_csv: Path, summary_json: Path, output_dir: Path) -> dict:
    cfg=LOTS[lot]
    if not input_csv.is_file() or not summary_json.is_file():
        raise FileNotFoundError(f"{lot}: dataset files absent. Expected CSV and summary in the public repository data folder.")
    summary=json.loads(summary_json.read_text(encoding="utf-8"))
    if summary.get("preliminary_training_ready") is not True:
        raise ValueError(f"{lot}: source_artifact_not_preliminarily_ready")
    if summary.get("odds_used") is not False or summary.get("database_written") is not False:
        raise ValueError(f"{lot}: source_safety_flags_invalid")
    frame=pd.read_csv(input_csv,dtype={"season_id":str})
    required={"season_id","event_id","phase_6","target_result"}
    missing=required-set(frame.columns)
    if missing: raise ValueError(f"{lot}: missing_required_columns:{sorted(missing)}")
    frame=frame.loc[frame["season_id"]==cfg["season_id"]].copy()
    if len(frame)!=cfg["expected_rows"]:
        raise ValueError(f"{lot}: expected_{cfg['expected_rows']}_first_season_rows_got_{len(frame)}")
    if frame["event_id"].duplicated().any(): raise ValueError(f"{lot}: duplicate_event_ids")
    if frame["phase_6"].isna().any() or set(frame["phase_6"].astype(int))!={1,2,3,4,5,6}:
        raise ValueError(f"{lot}: six_phase_coverage_invalid")
    y=frame["target_result"].astype(str)
    if set(y.unique())!={"H","D","A"}: raise ValueError(f"{lot}: target_classes_incomplete")
    # Drop all targets, IDs, H2H variables and metadata to prevent leakage.
    excluded={c for c in frame.columns if c in META or c.lower().startswith("target_") or "h2h" in c.lower()}
    feature_cols=[c for c in frame.columns if c not in excluded]
    X=frame[feature_cols].apply(pd.to_numeric,errors="coerce").replace([np.inf,-np.inf],np.nan)
    if X.isna().any().any():
        nulls=X.columns[X.isna().any()].tolist()
        raise ValueError(f"{lot}: null_model_features_after_existing_imputation:{nulls}")
    if not feature_cols: raise ValueError(f"{lot}: no_eligible_features")
    model=RandomForestClassifier(n_estimators=500,min_samples_leaf=5,max_features="sqrt",
        class_weight="balanced_subsample",random_state=42,n_jobs=-1)
    model.fit(X,y); pred=model.predict(X); proba=model.predict_proba(X)
    output_dir.mkdir(parents=True,exist_ok=True)
    joblib.dump({"model":model,"feature_columns":feature_cols,"classes":list(model.classes_)},
        output_dir/f"{lot}_2023_24_exploratory.joblib")
    report={
      "status":"EXPLORATORY_NOT_CERTIFIED","league":cfg["league"],"season_id":cfg["season_id"],
      "rows":len(frame),"phase_counts":{str(int(k)):int(v) for k,v in frame["phase_6"].value_counts().sort_index().items()},
      "target_counts":{str(k):int(v) for k,v in y.value_counts().items()},
      "features_used":feature_cols,"h2h_features_excluded":[c for c in frame.columns if "h2h" in c.lower()],
      "odds_used":False,"player_transfer_features_used":False,"neon_written":False,
      "temporal_availability":"NOT_CERTIFIED: historical source publication/availability timestamps have not been verified; a 3-hour proxy is not proof.",
      "evaluation":{"type":"IN_SAMPLE_FIT_DIAGNOSTIC_ONLY",
        "warning":"Not validation, test, out-of-sample, or production performance.",
        "accuracy":round(float(accuracy_score(y,pred)),6),
        "macro_f1":round(float(f1_score(y,pred,average="macro")),6),
        "log_loss":round(float(log_loss(y,proba,labels=list(model.classes_))),6)}}
    (output_dir/f"{lot}_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--lot",choices=LOTS,required=True)
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--summary",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    a=ap.parse_args()
    print(json.dumps(run(a.lot,a.input,a.summary,a.output_dir),ensure_ascii=False),flush=True)
if __name__=="__main__": main()
