#!/usr/bin/env python3
"""Genoa 2023/24 KTE pilot: chronological reconstruction and descriptive audit only.
No model fitting, no database writes, no odds/H2H, no friendlies.
"""
from pathlib import Path
import json, hashlib
import pandas as pd

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
OUT = Path("artifacts/kte_genoa_2023_24")
PHASES = [
    (10, "0–<10%"),
    (25, "10–<25%"),
    (50, "25–<50%"),
    (65, "50–<65%"),
    (90, "65–<90%"),
    (101, "90–100%"),
]
KPE_CANDIDATES = [
    "kpe_genoa_season_goals_per90",
    "kpe_genoa_season_assists_per90",
    "kpe_genoa_season_passes_completed_per90",
    "kpe_genoa_season_tackles_won_per90",
    "kpe_genoa_season_clearances_per90",
    "kpe_genoa_recent5_goals_per90",
    "kpe_genoa_recent5_tackles_won_per90",
]
FORBIDDEN = ("odds", "cote", "bookmaker", "h2h", "head_to_head")

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def phase_for(progress):
    for upper, label in PHASES:
        if progress < upper:
            return label
    return PHASES[-1][1]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(SOURCE)
    required = ["date","opponent","venue","home_team","away_team","home_goals","away_goals",
                "genoa_goals_for","genoa_goals_against","goal_difference","points","result"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    df = df.sort_values(["date","opponent"], kind="stable").reset_index(drop=True)
    if len(df) != 38:
        raise ValueError(f"Expected 38 Serie A fixtures, found {len(df)}")
    if df["date"].duplicated().any():
        raise ValueError("Duplicate fixture dates require manual identity review")
    if not set(df["venue"]).issubset({"home","away"}):
        raise ValueError("Unexpected venue value")
    for c in ["home_goals","away_goals","genoa_goals_for","genoa_goals_against","goal_difference","points"]:
        df[c] = pd.to_numeric(df[c], errors="raise").astype(int)
    # Independently recompute club-side scores, result and points.
    for i, row in df.iterrows():
        expected_for = row.home_goals if row.venue == "home" else row.away_goals
        expected_against = row.away_goals if row.venue == "home" else row.home_goals
        if (row.genoa_goals_for if False else False):
            pass
        if (row.genoa_goals_for if False else False):
            pass
        if row.genoa_goals_for if False else False:
            pass
        if row.genoa_goals_for != expected_for:
            raise ValueError(f"Genoa goals-for mismatch at row {i+1}")
        if row.genoa_goals_against != expected_against:
            raise ValueError(f"Genoa goals-against mismatch at row {i+1}")
        gd = expected_for - expected_against
        pts = 3 if gd > 0 else 1 if gd == 0 else 0
        result = "W" if gd > 0 else "D" if gd == 0 else "L"
        if row.goal_difference != gd or row.points != pts or row.result != result:
            raise ValueError(f"Outcome/points mismatch at row {i+1}")
    df["match_number"] = range(1, 39)
    df["progress_before_match_pct"] = ((df["match_number"] - 1) / 38 * 100).round(2)
    df["season_phase"] = df["progress_before_match_pct"].map(phase_for)
    df["clean_sheet"] = (df["genoa_goals_against"] == 0).astype(int)
    df["failed_to_score"] = (df["genoa_goals_for"] == 0).astype(int)
    df["both_teams_scored"] = ((df["genoa_goals_for"] > 0) & (df["genoa_goals_against"] > 0)).astype(int)
    df["over_2_5_total_goals"] = ((df["home_goals"] + df["away_goals"]) > 2).astype(int)
    df["points_per_match_cumulative"] = (df["points"].cumsum() / df["match_number"]).round(3)
    df["goals_for_per_match_cumulative"] = (df["genoa_goals_for"].cumsum() / df["match_number"]).round(3)
    df["goals_against_per_match_cumulative"] = (df["genoa_goals_against"].cumsum() / df["match_number"]).round(3)
    df["goal_difference_cumulative"] = df["goal_difference"].cumsum()
    df.to_csv(OUT / "genoa_38_match_chronology.csv", index=False, date_format="%Y-%m-%d")

    phase = (df.groupby("season_phase", sort=False)
        .agg(matches=("match_number","count"), points=("points","sum"),
             wins=("result",lambda x:int((x=="W").sum())),
             draws=("result",lambda x:int((x=="D").sum())),
             losses=("result",lambda x:int((x=="L").sum())),
             goals_for=("genoa_goals_for","sum"), goals_against=("genoa_goals_against","sum"),
             clean_sheets=("clean_sheet","sum"), failed_to_score=("failed_to_score","sum"),
             both_teams_scored=("both_teams_scored","sum"))
        .reset_index())
    phase["points_per_match"] = (phase.points/phase.matches).round(3)
    phase["goals_for_per_match"] = (phase.goals_for/phase.matches).round(3)
    phase["goals_against_per_match"] = (phase.goals_against/phase.matches).round(3)
    phase["goal_difference"] = phase.goals_for-phase.goals_against
    phase["goal_difference_per_match"] = (phase.goal_difference/phase.matches).round(3)
    phase["win_rate"] = (phase.wins/phase.matches).round(3)
    phase.to_csv(OUT / "genoa_collective_by_phase.csv", index=False)

    venue = (df.groupby("venue").agg(matches=("match_number","count"),points=("points","sum"),
        goals_for=("genoa_goals_for","sum"),goals_against=("genoa_goals_against","sum"),
        wins=("result",lambda x:int((x=="W").sum())),
        draws=("result",lambda x:int((x=="D").sum())),
        losses=("result",lambda x:int((x=="L").sum())),
        clean_sheets=("clean_sheet","sum")).reset_index())
    venue["points_per_match"]=(venue.points/venue.matches).round(3)
    venue["goals_for_per_match"]=(venue.goals_for/venue.matches).round(3)
    venue["goals_against_per_match"]=(venue.goals_against/venue.matches).round(3)
    venue.to_csv(OUT / "genoa_home_away_summary.csv", index=False)

    total = {
      "matches": int(len(df)), "home_matches": int((df.venue=="home").sum()),
      "away_matches": int((df.venue=="away").sum()), "points": int(df.points.sum()),
      "wins": int((df.result=="W").sum()), "draws": int((df.result=="D").sum()),
      "losses": int((df.result=="L").sum()), "goals_for": int(df.genoa_goals_for.sum()),
      "goals_against": int(df.genoa_goals_against.sum()),
      "goal_difference": int(df.goal_difference.sum()),
      "points_per_match": round(float(df.points.mean()),3),
      "goals_for_per_match": round(float(df.genoa_goals_for.mean()),3),
      "goals_against_per_match": round(float(df.genoa_goals_against.mean()),3),
      "clean_sheets": int(df.clean_sheet.sum()),
      "failed_to_score": int(df.failed_to_score.sum()),
      "both_teams_scored": int(df.both_teams_scored.sum()),
      "over_2_5_matches": int(df.over_2_5_total_goals.sum())
    }
    # No row-level KPE metric dataset is tracked in this repository path.
    # Candidate fields are explicitly withheld rather than inferred from a narrative summary.
    kpe = pd.DataFrame([{"variable":v,"coverage_rows":0,"total_matches":38,
        "coverage_pct":0.0,"decision":"EXCLUDED_NOT_VERIFIABLE",
        "reason":"No match-level KPE values/provenance file supplied to this pilot; summary mentions are not data rows."}
        for v in KPE_CANDIDATES])
    kpe.to_csv(OUT / "kpe_feature_coverage_gate.csv", index=False)
    source_cols = list(df.columns)
    forbidden = [c for c in source_cols if any(x in c.lower() for x in FORBIDDEN)]
    report = {
      "status":"DESCRIPTIVE_PILOT_COMPLETE_KPE_WITHHELD_NOT_TRAINING",
      "club":"Genoa","competition":"Italy Serie A","season":"2023/24",
      "source_file":str(SOURCE),"source_sha256":sha256(SOURCE),
      "chronology":{"matches":len(df),"strictly_sorted":bool(df.date.is_monotonic_increasing),
        "duplicate_dates":int(df.date.duplicated().sum()),"result_and_points_recomputed":True},
      "season_totals":total,
      "phase_rows":phase.to_dict(orient="records"),
      "kpe_gate":{"candidate_variables":len(KPE_CANDIDATES),"verified_match_level_variables":0,
        "included_variables":0,"excluded_variables":len(KPE_CANDIDATES),
        "reason":"No auditable match-level KPE metric file in repository; no values inferred."},
      "integrity":{"forbidden_columns_found":forbidden,"odds_used":False,"h2h_used":False,
        "friendlies_used":False,"database_writes":False,"model_training":False,"deployment":False},
      "limitations":["Goals and points are verified from the archived match log; shot-based finishing efficiency is unavailable.",
        "Defensive indicators are limited to goals conceded and clean sheets; xGA/pressing/duels are not certified here.",
        "The 3-hour pre-kickoff availability audit is separate and not passed by this descriptive reconstruction.",
        "KPE features remain excluded until match-level values, source semantics, coverage and temporal provenance are independently audited."]
    }
    (OUT/"audit_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md = ["# KTE Genoa 2023/24 — pilote collectif","",
      "**Statut : DESCRIPTIVE_PILOT_COMPLETE_KPE_WITHHELD_NOT_TRAINING**","",
      f"- Matchs reconstitués : {len(df)}/38",
      f"- Bilan : {total['wins']} V — {total['draws']} N — {total['losses']} D",
      f"- Points : {total['points']} ; buts : {total['goals_for']} pour, {total['goals_against']} contre",
      f"- Différence : {total['goal_difference']:+d} ; clean sheets : {total['clean_sheets']}",
      f"- Moyennes : {total['points_per_match']} point, {total['goals_for_per_match']} but marqué et {total['goals_against_per_match']} but encaissé par match",
      "- Variables KPE incluses : 0/7 (preuves ligne par ligne absentes)",
      "- Entraînement KTE : non lancé ; Neon : aucune écriture ; déploiement : aucun","",
      "## Évolution par phase","",
      phase.to_markdown(index=False),"",
      "## Porte de validation KPE","",
      "Les sept variables KPE candidates sont exclues. Le dépôt ne contient pas ici de fichier de valeurs KPE par match avec provenance vérifiable; une mention dans un rapport n'est pas une donnée intégrable.",
      "## Limites","",
      *[f"- {x}" for x in report["limitations"]]]
    (OUT/"audit_report.md").write_text("\n".join(md)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
