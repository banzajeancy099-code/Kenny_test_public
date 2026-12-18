#!/usr/bin/env python3
"""Experimental Italy Serie A 2023/24 model.

This is explicitly exploratory. It treats the existing prior-match form columns
as usable by user instruction, but does NOT claim independent H-3 certification.
Only complete rows are used: no imputation, no same-match statistics, no odds,
no H2H. Target is target_over_2_5. Chronological date split prevents same-day
fixtures crossing partitions.
"""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime
from pathlib import Path
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, brier_score_loss, confusion_matrix, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
 "home_prior_matches","home_prior_points_avg","home_prior_goals_for_avg",
 "home_prior_goals_against_avg","home_prior_goal_diff_avg","home_prior_win_rate","home_prior_draw_rate",
 "away_prior_matches","away_prior_points_avg","away_prior_goals_for_avg",
 "away_prior_goals_against_avg","away_prior_goal_diff_avg","away_prior_win_rate","away_prior_draw_rate",
]
FORBIDDEN = ("h2h","odds","cote","bookmaker","market")

def parse_dt(v):
    return datetime.fromisoformat(v.replace("Z","+00:00"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",required=True,type=Path)
    ap.add_argument("--output-dir",required=True,type=Path)
    a=ap.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=True)
    raw=a.input.read_bytes()
    with a.input.open(newline="",encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=380 or len({r["event_id"] for r in rows})!=380:
        raise ValueError("expected exactly 380 unique Serie A 2023/24 fixtures")
    if any(any(term in c.lower() for term in FORBIDDEN) for c in rows[0]):
        raise ValueError("forbidden feature column present")
    for c in FEATURES+["target_over_2_5","kickoff_utc","event_id"]:
        if c not in rows[0]: raise ValueError("missing column: "+c)
    dates=sorted({parse_dt(r["kickoff_utc"]).date().isoformat() for r in rows})
    if len(dates)<10: raise ValueError("insufficient distinct kickoff dates")
    n=len(dates); i1=max(1,int(n*.60)); i2=max(i1+1,int(n*.80)); i2=min(i2,n-1)
    assignment={d:"train" for d in dates[:i1]}
    assignment.update({d:"validation" for d in dates[i1:i2]})
    assignment.update({d:"test" for d in dates[i2:]})
    clean=[]
    excluded=0
    for r in rows:
        try:
            x=[float(r[c]) if r[c] not in ("",None) else np.nan for c in FEATURES]
            y=int(r["target_over_2_5"])
            if y not in (0,1): raise ValueError("nonbinary target")
            if not np.isfinite(x).all():
                excluded+=1; continue
            clean.append({"x":x,"y":y,"split":assignment[parse_dt(r["kickoff_utc"]).date().isoformat()],"event_id":r["event_id"]})
        except Exception as e:
            raise ValueError(f"invalid row {r.get('event_id')}: {e}") from e
    parts={s:[r for r in clean if r["split"]==s] for s in ("train","validation","test")}
    for s,rs in parts.items():
        if len(rs)<10 or len({r["y"] for r in rs})<2:
            raise ValueError(f"insufficient complete cases/classes in {s}: n={len(rs)}")
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,class_weight="balanced",random_state=42))
    X=np.asarray([r["x"] for r in parts["train"]]); y=np.asarray([r["y"] for r in parts["train"]])
    model.fit(X,y)
    metrics={}
    for s,rs in parts.items():
        xx=np.asarray([r["x"] for r in rs]); yy=np.asarray([r["y"] for r in rs])
        pp=model.predict_proba(xx)[:,1]; pred=(pp>=.5).astype(int)
        metrics[s]={
          "rows":len(rs),"class_counts":{"0":int((yy==0).sum()),"1":int((yy==1).sum())},
          "accuracy":float(accuracy_score(yy,pred)),
          "balanced_accuracy":float(balanced_accuracy_score(yy,pred)),
          "roc_auc":float(roc_auc_score(yy,pp)),
          "brier_score":float(brier_score_loss(yy,pp)),
          "log_loss":float(log_loss(yy,pp,labels=[0,1])),
          "confusion_matrix_labels_0_1":confusion_matrix(yy,pred,labels=[0,1]).tolist()
        }
    joblib.dump(model,a.output_dir/"italy_serie_a_2023_24_experimental.joblib")
    report={
      "status":"EXPERIMENTAL_MODEL_FIT_COMPLETE_NOT_H3_CERTIFIED",
      "competition":"Italy Serie A","season":"2023/24","season_id":"356",
      "source_dataset":"data/training/2023-24/italy/training_dataset_model.csv",
      "source_rows":len(rows),"source_sha256":hashlib.sha256(raw).hexdigest(),
      "candidate_features":FEATURES,"feature_count":len(FEATURES),
      "rows_excluded_for_missing_features_no_imputation":excluded,
      "complete_case_rows":len(clean),
      "split_method":"chronological whole kickoff dates 60/20/20; same-date fixtures remain in one partition",
      "split_date_ranges":{s:{"first":min(parse_dt(r["kickoff_utc"]).date().isoformat() for r in rows if assignment[parse_dt(r["kickoff_utc"]).date().isoformat()]==s),"last":max(parse_dt(r["kickoff_utc"]).date().isoformat() for r in rows if assignment[parse_dt(r["kickoff_utc"]).date().isoformat()]==s)} for s in ("train","validation","test")},
      "metrics":metrics,
      "target":"target_over_2_5",
      "imputation":False,"complete_case_only":True,
      "same_match_postmatch_predictors":False,"odds_used":False,"h2h_used":False,
      "temporal_h3_certified":False,
      "temporal_assumption":"Per user instruction, existing prior-match form features are treated as usable for this experimental run; this is not independent H-3 certification.",
      "model":"StandardScaler + class-balanced LogisticRegression",
      "neon_written":False,"deployment":False,"production_promotion":False
    }
    (a.output_dir/"training_report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
