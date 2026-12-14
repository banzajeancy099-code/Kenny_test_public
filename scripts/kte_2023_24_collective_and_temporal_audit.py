#!/usr/bin/env python3
"""Kenny 2023/24 collective evolution + pre-match certification audit.
Descriptive only: never trains a model or writes to Neon.
"""
import argparse, json, zipfile, hashlib
from pathlib import Path
import pandas as pd

LEAGUES = {"greece":"Greece Super League 1","italy":"Italy Serie A","turkey":"Turkey 1. Lig"}
PHASES = {
  1:"0–<10%", 2:"10–<25%", 3:"25–<50%",
  4:"50–<65%", 5:"65–<90%", 6:"90–100%"
}
FORBIDDEN = ("odds","cote","bookmaker","h2h","head_to_head")
TARGETS = {"target_home_goals","target_away_goals","target_result","target_home_win","target_over_2_5"}

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def load_csv(zf, member):
    import io
    return pd.read_csv(io.BytesIO(zf.read(member)))

def collective(df, league_key):
    rows=[]
    for _,m in df.iterrows():
        date=m["kickoff_utc"]
        for side in ("home","away"):
            team=m[f"{side}_team_name"]
            gf=int(m[f"target_{side}_goals"])
            ga=int(m[f"target_{'away' if side=='home' else 'home'}_goals"])
            pts=3 if gf>ga else (1 if gf==ga else 0)
            win=int(gf>ga); draw=int(gf==ga); loss=int(gf<ga)
            rows.append({"league":LEAGUES[league_key],"team":team,"kickoff_utc":date,
                         "phase":int(m["phase_6"]),"phase_name":PHASES.get(int(m["phase_6"]),"unknown"),
                         "venue":side,"gf":gf,"ga":ga,"goal_diff":gf-ga,"points":pts,
                         "win":win,"draw":draw,"loss":loss,"clean_sheet":int(ga==0),
                         "over25_match":int(int(m["target_home_goals"])+int(m["target_away_goals"])>2)})
    team=pd.DataFrame(rows)
    team["kickoff_utc"]=pd.to_datetime(team["kickoff_utc"],utc=True,errors="coerce")
    team=team.sort_values(["team","kickoff_utc"])
    team["played"]=1
    phase=(team.groupby(["league","team","phase","phase_name"],dropna=False)
           .agg(matches=("played","sum"),points=("points","sum"),gf=("gf","sum"),ga=("ga","sum"),
                wins=("win","sum"),draws=("draw","sum"),losses=("loss","sum"),
                clean_sheets=("clean_sheet","sum"),goal_diff=("goal_diff","sum"))
           .reset_index())
    phase["points_per_match"]=(phase.points/phase.matches).round(3)
    phase["gf_per_match"]=(phase.gf/phase.matches).round(3)
    phase["ga_per_match"]=(phase.ga/phase.matches).round(3)
    phase["win_rate"]=(phase.wins/phase.matches).round(3)
    phase["goal_diff_per_match"]=(phase.goal_diff/phase.matches).round(3)
    overall=(team.groupby(["league","team"])
             .agg(matches=("played","sum"),points=("points","sum"),gf=("gf","sum"),ga=("ga","sum"),
                  wins=("win","sum"),draws=("draw","sum"),losses=("loss","sum"),
                  clean_sheets=("clean_sheet","sum"),goal_diff=("goal_diff","sum"))
             .reset_index())
    overall["points_per_match"]=(overall.points/overall.matches).round(3)
    overall["gf_per_match"]=(overall.gf/overall.matches).round(3)
    overall["ga_per_match"]=(overall.ga/overall.matches).round(3)
    overall["win_rate"]=(overall.wins/overall.matches).round(3)
    # Early vs late comparison is descriptive only; phases 1-2 vs 5-6.
    early=phase[phase.phase.isin([1,2])].groupby("team").agg(early_ppm=("points_per_match","mean"),early_gdpm=("goal_diff_per_match","mean"))
    late=phase[phase.phase.isin([5,6])].groupby("team").agg(late_ppm=("points_per_match","mean"),late_gdpm=("goal_diff_per_match","mean"))
    delta=early.join(late,how="outer").reset_index()
    overall=overall.merge(delta,on="team",how="left")
    overall["ppm_change_late_vs_early"]=(overall.late_ppm-overall.early_ppm).round(3)
    overall["gdpm_change_late_vs_early"]=(overall.late_gdpm-overall.early_gdpm).round(3)
    return team,phase,overall

def certification(df, league_key):
    forbidden=[c for c in df.columns if any(x in c.lower() for x in FORBIDDEN)]
    feature_cols=[c for c in df.columns if c.startswith(("home_","away_")) and not c.endswith("_missing")]
    target_cols=sorted(TARGETS.intersection(df.columns))
    records=[]
    for c in feature_cols:
        nulls=int(df[c].isna().sum())
        records.append({"league":LEAGUES[league_key],"variable":c,"role":"candidate_pre_match_feature",
          "null_rows":nulls,"rows":len(df),"internal_values_check":"REVIEW_REQUIRED",
          "availability_evidence":"NOT_PROVIDED","certification":"NOT_CERTIFIED",
          "reason":"Features are historical aggregates in the file, but source publication/availability timestamps per match are not supplied; a 3-hour cutoff label is not independent proof."})
    for c in target_cols:
        records.append({"league":LEAGUES[league_key],"variable":c,"role":"post_match_target",
          "null_rows":int(df[c].isna().sum()),"rows":len(df),"internal_values_check":"TARGET_PRESENT",
          "availability_evidence":"POST_MATCH_RESULT","certification":"EXCLUDED_FROM_PREDICTORS",
          "reason":"Outcome/score label is only known after the match; retain only as target/evaluation label."})
    records.append({"league":LEAGUES[league_key],"variable":"temporal_cutoff","role":"temporal_proxy",
      "null_rows":int(df["temporal_cutoff"].isna().sum()),"rows":len(df),"internal_values_check":str(df["temporal_cutoff"].value_counts(dropna=False).to_dict()),
      "availability_evidence":"STRING_ASSERTION_ONLY","certification":"NOT_CERTIFIED",
      "reason":"The cutoff label says prior results were available at least 3h before kickoff, but no independently verifiable source timestamps/logs accompany the dataset."})
    return records,forbidden

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",default="data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip")
    ap.add_argument("--out",default="artifacts/kte_2023_24_audit")
    a=ap.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    zf=zipfile.ZipFile(a.archive)
    manifest=json.loads(zf.read("manifest.json"))
    all_phase=[]; all_overall=[]; all_cert=[]; league_reports={}
    forbidden_all=[]
    for key,label in LEAGUES.items():
        df=load_csv(zf,f"{key}/training_dataset_model.csv")
        summary=json.loads(zf.read(f"{key}/training_dataset_summary.json"))
        if len(df)!=int(summary["rows"]) or df["event_id"].nunique()!=len(df):
            raise ValueError(f"{key}: row/event uniqueness check failed")
        team,phase,overall=collective(df,key)
        cert,forbidden=certification(df,key)
        if forbidden: forbidden_all += [f"{key}:{x}" for x in forbidden]
        phase.to_csv(out/f"{key}_collective_by_phase.csv",index=False)
        overall.to_csv(out/f"{key}_collective_by_club.csv",index=False)
        all_phase.append(phase); all_overall.append(overall); all_cert.extend(cert)
        league_reports[key]={"league":label,"matches":len(df),"clubs":int(overall.team.nunique()),
          "team_match_rows":len(team),"phase_rows":len(phase),
          "target_over25":df["target_over_2_5"].value_counts().sort_index().to_dict(),
          "phase_match_counts":df["phase_6"].value_counts().sort_index().to_dict(),
          "mean_points_per_club_match":round(float(team.points.mean()),4),
          "mean_goals_for_per_club_match":round(float(team.gf.mean()),4),
          "mean_goals_against_per_club_match":round(float(team.ga.mean()),4)}
    pd.concat(all_phase,ignore_index=True).to_csv(out/"all_leagues_collective_by_phase.csv",index=False)
    pd.concat(all_overall,ignore_index=True).to_csv(out/"all_leagues_collective_by_club.csv",index=False)
    pd.DataFrame(all_cert).to_csv(out/"pre_match_certification_matrix.csv",index=False)
    report={"status":"RETROSPECTIVE_DESCRIPTIVE_NOT_TRAINING","season":"2023/24",
      "archive_sha256":sha256(a.archive),"manifest_status":manifest.get("status"),
      "total_matches":sum(x["matches"] for x in league_reports.values()),
      "leagues":league_reports,"certification":{"candidate_feature_columns":sum(x["role"]=="candidate_pre_match_feature" for x in all_cert),
      "certified_features":0,"not_certified_features":sum(x["role"]=="candidate_pre_match_feature" for x in all_cert),
      "post_match_targets_excluded":sum(x["role"]=="post_match_target" for x in all_cert),
      "temporal_proxy":"NOT_CERTIFIED","reason":"No independent source publication timestamps or retrieval logs per feature/match."},
      "integrity":{"forbidden_columns_found":forbidden_all,"odds_used":False,"h2h_used":False,
      "friendlies_included":False,"database_writes":False,"model_training":False,"deployment":False},
      "limitations":["Retrospective team-level summaries only; not causal evidence.",
      "Early-vs-late phase comparison is descriptive and not adjusted for opponent strength.",
      "Transfer dates are absent, so no before/after-transfer attribution is possible.",
      "Pre-match eligibility is not established by a 3-hour proxy alone."]}
    (out/"audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md=["# Kenny — analyse collective et certification pré-match 2023/24","",
      "**Statut : RETROSPECTIVE_DESCRIPTIVE_NOT_TRAINING**","",
      f"- Matchs contrôlés : {report['total_matches']}","- Variables pré-match certifiées : 0",
      "- Entraînement KTE : non lancé","- Écriture Neon : non effectuée","- Déploiement : non effectué","",
      "## Résultats par championnat",""]
    for k,v in league_reports.items():
      md += [f"### {v['league']}",f"- Matchs : {v['matches']} ; clubs : {v['clubs']}",
        f"- Moyenne points par équipe-match : {v['mean_points_per_club_match']}",
        f"- Moyenne buts marqués/équipe-match : {v['mean_goals_for_per_club_match']}",
        f"- Moyenne buts encaissés/équipe-match : {v['mean_goals_against_per_club_match']}",""]
    md += ["## Certification pré-match","",
      "Aucune variable candidate n'est certifiée. Les agrégats historiques semblent être des variables pré-match par construction, mais le fichier ne fournit pas les horodatages indépendants prouvant leur disponibilité réelle avant chaque coup d'envoi. Le champ temporal_cutoff est une assertion, pas une preuve.","",
      "Les colonnes de score/résultat sont des cibles post-match et sont exclues des prédicteurs.","",
      "## Limites","- Comparaisons descriptives, sans correction de la force des adversaires.",
      "- Pas d'attribution causale au mercato : les dates de transfert ne sont pas dans ce jeu de données.",
      "- Aucun entraînement, aucune écriture base de données, aucun déploiement.","",
      "Les classements détaillés sont dans les CSV générés."]
    (out/"audit_report.md").write_text("\n".join(md)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
