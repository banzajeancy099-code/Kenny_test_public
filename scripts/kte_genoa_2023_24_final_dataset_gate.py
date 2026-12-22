#!/usr/bin/env python3
"""Final split/integrity audit for the Genoa 2023/24 Serie A fixture dataset.
Audit only: no model fitting, database writes, or deployment.
"""
import csv, json, hashlib
from pathlib import Path
from datetime import date

SOURCE = Path("data/research/genoa_2023_24_serie_a_match_log.csv")
OUT = Path("artifacts/kte_genoa_2023_24_final_dataset_gate")
EXPECTED_ROWS = 38
ALLOWED_SOURCE = "https://www.football-data.co.uk/mmz4281/2324/I1.csv"
COMPETITION = "Italy Serie A"
SEASON = "2023/24"

def fail(message):
    raise SystemExit("DATASET GATE FAIL: " + message)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not SOURCE.is_file():
        fail(f"missing source file: {SOURCE}")
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != EXPECTED_ROWS:
        fail(f"expected {EXPECTED_ROWS} league fixtures, found {len(rows)}")
    required = {"date","opponent","venue","home_team","away_team","home_goals","away_goals",
                "genoa_goals_for","genoa_goals_against","points","result","source"}
    if not rows or not required.issubset(rows[0]):
        fail("required fixture/label columns missing")

    normalized = []
    seen = set()
    for row in rows:
        try:
            d = date.fromisoformat(row["date"])
            hg, ag = int(row["home_goals"]), int(row["away_goals"])
            gf, ga, pts = int(row["genoa_goals_for"]), int(row["genoa_goals_against"]), int(row["points"])
        except (ValueError, TypeError) as e:
            fail(f"invalid date or numeric label: {e}")
        if row["source"].strip() != ALLOWED_SOURCE:
            fail(f"source not in Serie A-only allowlist: {row['source']}")
        if row["venue"] not in ("home","away"):
            fail(f"invalid venue {row['venue']}")
        if not row["home_team"].strip() or not row["away_team"].strip() or row["home_team"] == row["away_team"]:
            fail("missing or identical home/away team identity")
        expected_gf, expected_ga = (hg,ag) if row["venue"] == "home" else (ag,hg)
        expected_pts = 3 if expected_gf > expected_ga else (1 if expected_gf == expected_ga else 0)
        expected_result = "W" if expected_pts == 3 else ("D" if expected_pts == 1 else "L")
        if (gf,ga,pts,row["result"]) != (expected_gf,expected_ga,expected_pts,expected_result):
            fail(f"label/score inconsistency on {row['date']} vs {row['opponent']}")
        # Undirected identity catches duplicate fixtures even if home/away is accidentally reversed.
        pair = tuple(sorted((row["home_team"].strip().casefold(), row["away_team"].strip().casefold())))
        key = (d.isoformat(), pair)
        if key in seen:
            fail(f"duplicate fixture (including reversed home/away): {key}")
        seen.add(key)
        normalized.append({**row, "_date": d, "_fixture_key": key})

    normalized.sort(key=lambda x: (x["_date"], x["home_team"], x["away_team"]))
    if any(normalized[i]["_date"] >= normalized[i+1]["_date"] for i in range(len(normalized)-1)):
        fail("fixture dates are not strictly increasing")

    # Strict chronological holdout; never shuffle.
    n = len(normalized)
    n_train = int(n * 0.70)
    n_val = int(n * 0.15)
    # Remainder is test. For 38 fixtures: 26 / 5 / 7.
    split_rows = []
    for i, r in enumerate(normalized):
        split = "train" if i < n_train else ("validation" if i < n_train+n_val else "test")
        fixture_id = hashlib.sha256(("|".join(r["_fixture_key"][0:1])+"|"+"|".join(r["_fixture_key"][1])).encode()).hexdigest()[:16]
        split_rows.append({
            "fixture_id": fixture_id, "date": r["date"], "competition": COMPETITION,
            "season": SEASON, "home_team": r["home_team"], "away_team": r["away_team"],
            "split": split, "target_result": r["result"], "target_points": r["points"],
            "target_goals_for": r["genoa_goals_for"], "target_goals_against": r["genoa_goals_against"],
            "source": r["source"]
        })

    buckets = {s:[r for r in split_rows if r["split"] == s] for s in ("train","validation","test")}
    key_sets = {s:{(r["date"], tuple(sorted((r["home_team"].casefold(),r["away_team"].casefold())))) for r in v}
                for s,v in buckets.items()}
    overlaps = {f"{a}_{b}":len(key_sets[a] & key_sets[b])
                for a,b in (("train","validation"),("train","test"),("validation","test"))}
    if any(overlaps.values()):
        fail(f"fixture overlap across splits: {overlaps}")
    if not (max(r["date"] for r in buckets["train"]) < min(r["date"] for r in buckets["validation"])
            and max(r["date"] for r in buckets["validation"]) < min(r["date"] for r in buckets["test"])):
        fail("chronological split boundaries overlap or are reversed")

    competitions = sorted({r["competition"] for r in split_rows})
    seasons = sorted({r["season"] for r in split_rows})
    friendly_rows = [r for r in split_rows if "friendly" in (r["competition"]+" "+r["source"]).casefold()
                     or "amist" in (r["competition"]+" "+r["source"]).casefold()]
    if friendly_rows:
        fail("friendly fixture detected")
    if competitions != [COMPETITION] or seasons != [SEASON]:
        fail("competition/season contamination detected")

    # The fixture log contains outcomes/labels only; it does not contain certified pre-match predictors.
    label_columns = ["target_result","target_points","target_goals_for","target_goals_against"]
    certified_predictors = []
    training_ready = False
    report = {
        "status":"DATASET_INTEGRITY_PASS_TRAINING_BLOCKED",
        "competition":COMPETITION,"season":SEASON,"source_allowlist":[ALLOWED_SOURCE],
        "fixtures":n,"split_policy":"strict chronological 70/15/15 approximation; no shuffle",
        "split_counts":{k:len(v) for k,v in buckets.items()},
        "split_date_ranges":{k:{"from":min(x["date"] for x in v),"to":max(x["date"] for x in v)} for k,v in buckets.items()},
        "chronological_order":"PASS","duplicate_fixture_check":"PASS",
        "cross_split_duplicate_counts":overlaps,"cross_split_overlap":"PASS",
        "friendly_exclusion":"PASS — Serie A-only Football-Data I1 source allowlisted; no friendly rows in input",
        "competition_separation":"PASS — one competition only; cups/other leagues not mixed",
        "season_separation":"PASS — 2023/24 only",
        "target_columns":label_columns,"certified_pre_match_predictor_columns":certified_predictors,
        "training_ready":training_ready,
        "training_blockers":[
            "The 38-row source file contains match outcomes/labels, not a verified pre-match feature matrix.",
            "The seven KPE candidate features remain excluded because T-3h availability is not certified.",
            "A single club-season with 38 fixtures is an audit slice, not a sufficient general KTE training corpus."
        ],
        "model_training":False,"neon_writes":False,"deployment":False,"odds_used":False,"h2h_used":False
    }
    with (OUT/"genoa_2023_24_temporal_splits.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(split_rows[0])); w.writeheader(); w.writerows(split_rows)
    (OUT/"final_dataset_gate.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md = [
      "# Genoa 2023/24 — contrôle final du dataset",
      "",
      "**Résultat : intégrité des données PASS ; entraînement BLOQUÉ.**",
      "",
      f"- Fixtures : {n}/38.",
      f"- Découpage chronologique : train {len(buckets['train'])}, validation {len(buckets['validation'])}, test {len(buckets['test'])}.",
      "- Aucun mélange aléatoire : les matchs les plus anciens restent dans train, puis validation, puis test.",
      "- Doublons inter-ensembles : 0.",
      "- Amicaux : exclus par la source autorisée Serie A uniquement (Football-Data I1).",
      "- Compétitions : Serie A uniquement ; aucune coupe ou autre ligue mélangée.",
      "- Saison : 2023/24 uniquement.",
      "",
      "## Fenêtres temporelles",
      "",
      "| Ensemble | Matchs | Du | Au |",
      "|---|---:|---|---|"
    ]
    for k in ("train","validation","test"):
        b=buckets[k]
        md.append(f"| {k} | {len(b)} | {min(x['date'] for x in b)} | {max(x['date'] for x in b)} |")
    md += [
      "",
      "## Pourquoi l'entraînement reste bloqué",
      "",
      "- Ce fichier de 38 rencontres contient les résultats cibles, pas une matrice de variables explicatives pré-match certifiées.",
      "- Les sept variables KPE sont exclues tant que leur disponibilité à T-3h n'est pas prouvée.",
      "- 38 rencontres d'un seul club sur une seule saison ne constituent pas un corpus général suffisant pour entraîner KTE.",
      "",
      "**Décision : dataset d'audit validé pour l'intégrité et le découpage ; dataset non certifié pour le fit KTE.**",
      "Aucun entraînement, aucune écriture Neon, aucun déploiement."
    ]
    (OUT/"final_dataset_gate.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
