#!/usr/bin/env python3
"""Train the existing Italy KTE baseline and a Genoa-only KPE-enriched experiment (corrected artifact extraction).

No imputation. The all-Italy model remains on its established 14 features because
Genoa-only player metrics are not available for the other Italian clubs.
The separate Genoa cohort model tests whether the new three player metrics add
signal on the 38 Genoa fixtures; it is experimental and not production-promoted.
"""
import argparse,csv,json,math
from pathlib import Path
import joblib
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score,brier_score_loss,log_loss,confusion_matrix

BASE_FEATURES=[
"home_prior_matches","home_prior_points_avg","home_prior_goals_for_avg",
"home_prior_goals_against_avg","home_prior_goal_diff_avg","home_prior_win_rate",
"home_prior_draw_rate","away_prior_matches","away_prior_points_avg",
"away_prior_goals_for_avg","away_prior_goals_against_avg","away_prior_goal_diff_avg",
"away_prior_win_rate","away_prior_draw_rate"]
NEW=["kpe_prior5_passes_completed_sum","kpe_prior5_tackles_won_sum","kpe_prior5_clearances_sum"]

def read(path):
    with open(path,newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def value(v):
    if v is None or str(v).strip()=="":return None
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):return None
def matrix(rows,features):
    keep=[];X=[];y=[]
    for r in rows:
        vals=[value(r.get(f)) for f in features]
        target=value(r.get("target_over_2_5"))
        if target is None or any(v is None for v in vals):continue
        keep.append(r);X.append(vals);y.append(int(target))
    return keep,np.asarray(X,dtype=float),np.asarray(y,dtype=int)
def split(rows):
    dates=sorted(set(r["kickoff_utc"][:10] for r in rows))
    if len(dates)<5:raise ValueError("not enough distinct dates for chronological split")
    i1=max(1,int(len(dates)*0.60));i2=max(i1+1,int(len(dates)*0.80))
    train_dates=set(dates[:i1]);val_dates=set(dates[i1:i2]);test_dates=set(dates[i2:])
    return ([i for i,r in enumerate(rows) if r["kickoff_utc"][:10] in train_dates],
            [i for i,r in enumerate(rows) if r["kickoff_utc"][:10] in val_dates],
            [i for i,r in enumerate(rows) if r["kickoff_utc"][:10] in test_dates],
            {"train":{"first":dates[0],"last":dates[i1-1]},
             "validation":{"first":dates[i1],"last":dates[i2-1]},
             "test":{"first":dates[i2],"last":dates[-1]}})
def scores(y,pred,prob):
    out={"rows":int(len(y)),"class_counts":{"0":int((y==0).sum()),"1":int((y==1).sum())},
         "accuracy":float(accuracy_score(y,pred)),
         "balanced_accuracy":float(balanced_accuracy_score(y,pred)),
         "brier_score":float(brier_score_loss(y,prob)),
         "confusion_matrix_labels_0_1":confusion_matrix(y,pred,labels=[0,1]).tolist()}
    out["roc_auc"]=float(roc_auc_score(y,prob)) if len(set(y.tolist()))==2 else None
    out["log_loss"]=float(log_loss(y,prob,labels=[0,1])) if len(set(y.tolist()))==2 else None
    return out
def train_one(rows,features,label,model_path):
    kept,X,y=matrix(rows,features)
    if len(kept)<20 or len(set(y.tolist()))<2:
        return {"status":"NOT_FIT_INSUFFICIENT_COMPLETE_CASES_OR_CLASSES","rows":len(kept),"features":features}
    ti,vi,si,ranges=split(kept)
    if len(set(y[ti].tolist()))<2:
        return {"status":"NOT_FIT_TRAIN_PARTITION_HAS_ONE_CLASS","rows":len(kept),"features":features,"split_date_ranges":ranges}
    pipe=Pipeline([("standardscaler",StandardScaler()),("logisticregression",LogisticRegression(class_weight="balanced",random_state=42,max_iter=1000))])
    pipe.fit(X[ti],y[ti])
    metrics={}
    for name,idx in (("train",ti),("validation",vi),("test",si)):
        if len(idx):
            prob=pipe.predict_proba(X[idx])[:,1];pred=(prob>=0.5).astype(int)
            metrics[name]=scores(y[idx],pred,prob)
        else:metrics[name]={"rows":0,"status":"EMPTY_PARTITION"}
    # Final research candidate is refit on all complete cases after holdout reporting.
    final=Pipeline([("standardscaler",StandardScaler()),("logisticregression",LogisticRegression(class_weight="balanced",random_state=42,max_iter=1000))])
    final.fit(X,y)
    Path(model_path).parent.mkdir(parents=True,exist_ok=True);joblib.dump(final,model_path)
    return {"status":"EXPERIMENTAL_FIT_COMPLETE","label":label,"rows":len(kept),
      "rows_excluded_for_missing_features_no_imputation":len(rows)-len(kept),
      "feature_count":len(features),"features":features,"split_method":"chronological whole kickoff dates 60/20/20",
      "split_date_ranges":ranges,"metrics":metrics,"final_model_refit_on_all_complete_cases":True,
      "imputation":False,"model":"StandardScaler + class-balanced LogisticRegression"}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--kte",required=True);ap.add_argument("--sidecar",required=True);ap.add_argument("--report",required=True);ap.add_argument("--models",required=True);a=ap.parse_args()
    kte=read(a.kte);side=read(a.sidecar);by={r["event_id"]:r for r in side}
    if len(kte)!=380 or len(by)!=38:raise SystemExit(f"BLOCKED: expected 380 Italy rows and 38 Genoa sidecar rows; got {len(kte)}, {len(by)}")
    merged=[]
    for r in kte:
        x=dict(r);s=by.get(r["event_id"])
        for f in NEW:x[f]=""
        if s:
            for f in NEW:x[f]=s[f]
            x["genoa_kpe_lookback_matches"]=s["genoa_prior_match_count"]
        merged.append(x)
    baseline=train_one(merged,BASE_FEATURES,"Italy Serie A baseline 2023/24",str(Path(a.models)/"kte_italy_2023_24_baseline.joblib"))
    # Only the Genoa fixtures have the three new player-level features.
    genoa=[r for r in merged if r["home_team_name"]=="Genoa" or r["away_team_name"]=="Genoa"]
    enriched=train_one(genoa,BASE_FEATURES+NEW,"Genoa-only KPE-enriched KTE experiment 2023/24",str(Path(a.models)/"kte_genoa_kpe_enriched_experimental.joblib"))
    report={"status":"KTE_TRAINING_RUN_COMPLETE_EXPERIMENTAL",
      "source_rows":len(kte),"genoa_fixtures":len(genoa),"sidecar_rows":len(side),
      "all_italy_baseline":baseline,"genoa_enriched_experiment":enriched,
      "integration_decision":"Genoa-only KPE features are trained only in a separate Genoa cohort model; they are not spread to the other 19 clubs or imputed.",
      "no_imputation":True,"odds_used":False,"h2h_used":False,
      "same_match_postmatch_predictors":False,"neon_written":False,"deployment":False,
      "production_promotion":False}
    Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
