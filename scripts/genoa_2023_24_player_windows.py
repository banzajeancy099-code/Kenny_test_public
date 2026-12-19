#!/usr/bin/env python3
"""Read-only descriptive windows around Genoa players' first Serie A appearances.
No training, database writes, odds, H2H, or causal claims.
"""
from __future__ import annotations
import csv, json, urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

SOURCE = "https://www.football-data.co.uk/mmz4281/2324/I1.csv"
TEAM = "Genoa"
PLAYERS = [
    ("Mateo Retegui", "2023-08-19", "PERIMETER_704", "confirmed_date"),
    ("Aarón Martín", "2023-08-19", "PERIMETER_704", "confirmed_date"),
    ("Morten Thorsby", "2023-08-19", "PERIMETER_704", "confirmed_date"),
    ("Johan Vásquez", "2023-08-19", "LEGACY_859", "confirmed_date"),
    ("Davide Biraschi", "2023-08-19", "LEGACY_859", "confirmed_date"),
    ("Ruslan Malinovskyi", "2023-08-27", "BOTH_SCOPES_UNRESOLVED", "confirmed_date"),
    ("Kevin Strootman", "2023-08-27", "LEGACY_859", "confirmed_date"),
    ("Junior Messias", "2023-09-28", "BOTH_SCOPES_UNRESOLVED", "confirmed_date"),
    ("George Pușcaș", "2023-10-01", "LEGACY_859", "date_confirmed_minutes_conflict"),
    ("Pablo Galdames", "2023-11-26", "LEGACY_859", "confirmed_date"),
    ("Vitinha", "2024-02-03", "PERIMETER_704", "date_confirmed_minutes_provisional"),
]

def parse_date(value: str):
    value = (value or "").strip()
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unsupported match date: {value!r}")

def fetch_matches():
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Kenny-read-only-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read().decode("utf-8-sig")
    rows = []
    for row in csv.DictReader(raw.splitlines()):
        home, away = row.get("HomeTeam", "").strip(), row.get("AwayTeam", "").strip()
        if home != TEAM and away != TEAM:
            continue
        if not row.get("FTHG") or not row.get("FTAG"):
            continue
        date = parse_date(row["Date"])
        hg, ag = int(float(row["FTHG"])), int(float(row["FTAG"]))
        if home == TEAM:
            gf, ga, venue, opponent = hg, ag, "home", away
        else:
            gf, ga, venue, opponent = ag, hg, "away", home
        points = 3 if gf > ga else (1 if gf == ga else 0)
        rows.append({
            "date": date.isoformat(), "opponent": opponent, "venue": venue,
            "home_team": home, "away_team": away, "home_goals": hg, "away_goals": ag,
            "genoa_goals_for": gf, "genoa_goals_against": ga,
            "goal_difference": gf-ga, "points": points,
            "result": "W" if gf > ga else ("D" if gf == ga else "L"),
            "source": SOURCE,
        })
    rows.sort(key=lambda x: x["date"])
    if len(rows) != 38:
        raise ValueError(f"Expected 38 Genoa Serie A matches in 2023/24, got {len(rows)}")
    if len({x["date"] + "|" + x["opponent"] for x in rows}) != len(rows):
        raise ValueError("Duplicate Genoa fixture detected")
    return rows

def summarize(matches):
    n = len(matches)
    if not n:
        return {"matches": 0, "points": None, "points_per_match": None,
                "gf": None, "ga": None, "goal_difference": None, "record": None}
    wins = sum(x["result"] == "W" for x in matches)
    draws = sum(x["result"] == "D" for x in matches)
    losses = sum(x["result"] == "L" for x in matches)
    pts = sum(x["points"] for x in matches)
    gf = sum(x["genoa_goals_for"] for x in matches)
    ga = sum(x["genoa_goals_against"] for x in matches)
    return {"matches": n, "points": pts, "points_per_match": round(pts/n, 3),
            "gf": gf, "ga": ga, "goal_difference": gf-ga,
            "record": f"{wins}-{draws}-{losses}"}

def main():
    out = Path("artifacts/genoa_2023_24_windows")
    out.mkdir(parents=True, exist_ok=True)
    matches = fetch_matches()
    with (out / "genoa_serie_a_match_log.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(matches[0]))
        w.writeheader(); w.writerows(matches)

    results, exceptions = [], []
    for player, debut, scope, status in PLAYERS:
        debut_index = next((i for i, m in enumerate(matches) if m["date"] == debut), None)
        if debut_index is None:
            exceptions.append({"player": player, "debut_date": debut, "issue": "No Genoa fixture found on recorded debut date"})
            continue
        debut_match = matches[debut_index]
        before = matches[max(0, debut_index-5):debut_index]
        after = matches[debut_index+1:debut_index+6]
        row = {
            "player": player, "first_appearance_date": debut, "source_scope": scope,
            "debut_date_status": status, "debut_fixture_opponent": debut_match["opponent"],
            "debut_fixture_venue": debut_match["venue"], "debut_fixture_result": debut_match["result"],
            "debut_fixture_gf": debut_match["genoa_goals_for"],
            "debut_fixture_ga": debut_match["genoa_goals_against"],
            "before_first_date": before[0]["date"] if before else None,
            "before_last_date": before[-1]["date"] if before else None,
            "before_opponents": "|".join(x["opponent"] for x in before),
            "before_results": "|".join(x["result"] for x in before),
            "before_summary_json": json.dumps(summarize(before), ensure_ascii=False, sort_keys=True),
            "after_first_date": after[0]["date"] if after else None,
            "after_last_date": after[-1]["date"] if after else None,
            "after_opponents": "|".join(x["opponent"] for x in after),
            "after_results": "|".join(x["result"] for x in after),
            "after_summary_json": json.dumps(summarize(after), ensure_ascii=False, sort_keys=True),
            "window_definition": "5 immediately preceding Genoa Serie A matches; debut fixture reported separately; 5 immediately following matches",
            "causal_interpretation": "NOT_ESTABLISHED",
        }
        results.append(row)

    with (out / "player_five_match_windows.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]))
        w.writeheader(); w.writerows(results)

    summary = {
        "status": "DESCRIPTIVE_ONLY_NOT_TRAINING",
        "season": "2023/24", "club": TEAM, "competition": "Serie A",
        "source": SOURCE, "source_description": "Football-Data.co.uk Italy I1 results CSV",
        "genoa_matches_loaded": len(matches), "players_with_debut_date_checked": len(PLAYERS),
        "players_with_windows": len(results), "exceptions": exceptions,
        "window_rule": "Five immediately preceding club league matches; debut fixture isolated; five immediately following club league matches.",
        "first_match_boundary": "Players debuting in Genoa's first league fixture have no pre-season Serie A window; count is 0, not imputed.",
        "limitations": [
            "Team results are not player-on-pitch exposure: injuries, bench status, minutes, and availability are not controlled.",
            "Windows overlap across players and are not independent observations.",
            "Opponent strength, coach, venue mix, schedule congestion, and squad changes are not adjusted.",
            "Transfer causality is not inferred. The debut date is a sporting marker, not proof of legal registration date.",
            "Football-Data match results are an independent results source, not a source for player minutes or event-level player statistics.",
            "The 704 and legacy-859 source scopes remain separate; scope labels are not reconciled by this calculation.",
        ],
        "integrity": {"odds_used": False, "h2h_used": False, "friendlies_used": False,
                      "database_writes": False, "model_training": False, "deployment": False},
    }
    (out / "audit_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        "# Genoa 2023/24 — fenêtres collectives autour des premières apparitions",
        "", "**Statut : DESCRIPTIF UNIQUEMENT — non causal, non KTE.**",
        "", f"- Matchs Genoa Serie A récupérés : {len(matches)}",
        f"- Joueurs avec date de début contrôlée : {len(results)}/{len(PLAYERS)}",
        "- Fenêtre avant : cinq matchs de championnat précédant strictement le match de début.",
        "- Match de début : isolé et affiché séparément.",
        "- Fenêtre après : cinq matchs de championnat suivant strictement le match de début.",
        "", "| Joueur | Début | Match début | Avant (M, Pts, BP-BC, V-N-D) | Après (M, Pts, BP-BC, V-N-D) |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        b, a = json.loads(r["before_summary_json"]), json.loads(r["after_summary_json"])
        bs = f'{b["matches"]}, {b["points"] if b["points"] is not None else "NA"}, {b["gf"] if b["gf"] is not None else "NA"}-{b["ga"] if b["ga"] is not None else "NA"}, {b["record"] or "NA"}'
        ass = f'{a["matches"]}, {a["points"] if a["points"] is not None else "NA"}, {a["gf"] if a["gf"] is not None else "NA"}-{a["ga"] if a["ga"] is not None else "NA"}, {a["record"] or "NA"}'
        md.append(f'| {r["player"]} | {r["first_appearance_date"]} | {r["debut_fixture_opponent"]} ({r["debut_fixture_result"]}) | {bs} | {ass} |')
    md += ["", "## Interprétation et limites",
           "- Ces fenêtres décrivent les résultats du club, pas l'effet individuel du joueur : elles ne prouvent pas qu'il était sur le terrain dans chacun des matchs.",
           "- Les fenêtres de joueurs proches se chevauchent; les observations ne sont pas indépendantes.",
           "- Aucun ajustement n'est fait pour l'adversaire, le lieu, l'entraîneur, les blessures, le calendrier ou les changements d'effectif.",
           "- Les dates de première apparition ne prouvent pas la date légale d'enregistrement.",
           "- Les deux périmètres source (704 et archive legacy 859) restent séparés.",
           "- Aucune cote, aucun H2H, aucun amical, aucune écriture Neon, aucun entraînement, aucun déploiement.",
           "", "Les données match par match et les résumés complets sont dans les deux CSV et le JSON de cet artefact."]
    (out / "audit_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
