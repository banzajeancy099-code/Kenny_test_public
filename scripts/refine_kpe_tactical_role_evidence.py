#!/usr/bin/env python3
"""Refine KPE tactical roles with source-confidence separation and starter-only profiles.

Offline and deterministic. Does not change raw source files, call APIs, train models,
or write to Neon. Substitute role guesses are retained as usage-only evidence.
"""
from pathlib import Path
import csv, json, collections

ROOT = Path(".")
OBS = ROOT / "artifacts/kpe_tactical_roles/player_match_tactical_role_observations.csv"
BASE = ROOT / "artifacts/kpe_followup/player_season_role_profiles.csv"
OUT = ROOT / "artifacts/kpe_tactical_roles_external_review"
OUT.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def main():
    if not OBS.exists() or not BASE.exists():
        raise SystemExit(f"Missing inputs: {OBS} or {BASE}")
    observations = read_csv(OBS)
    base_profiles = read_csv(BASE)

    # The lineup presence can be confirmed while a substitute's precise tactical
    # role remains inferred. Never label nearest-starter inference as high confidence.
    for r in observations:
        status = r.get("lineup_status", "")
        r["lineup_presence_status"] = {
            "STARTER": "CONFIRMED_STARTER",
            "SUBSTITUTE": "CONFIRMED_SUBSTITUTE",
            "NO_LINEUP_LINK": "UNLINKED"
        }.get(status, "UNKNOWN")
        if status == "SUBSTITUTE" and r.get("role_confidence") == "high":
            r["role_confidence"] = "medium"
            r["role_evidence"] = (r.get("role_evidence", "") +
                                  ";substitute_role_inference_capped_at_medium")

    key_fields = ("season", "team_id", "team_name", "player_id")
    all_obs = collections.defaultdict(list)
    starter_role_minutes = collections.defaultdict(float)
    starter_role_apps = collections.Counter()
    starter_total_minutes = collections.defaultdict(float)
    starter_total_apps = collections.Counter()
    sub_role_minutes = collections.defaultdict(float)
    sub_role_apps = collections.Counter()
    total_obs_minutes = collections.defaultdict(float)
    total_obs_apps = collections.Counter()

    for r in observations:
        key = tuple(r.get(k, "") for k in key_fields)
        all_obs[key].append(r)
        mins = num(r.get("minutes_played"))
        total_obs_minutes[key] += mins
        total_obs_apps[key] += 1
        if r.get("lineup_status") == "STARTER":
            starter_total_minutes[key] += mins
            if r.get("role_confidence") in ("high", "medium") and r.get("tactical_role") != "UNCLASSIFIED":
                starter_role_minutes[key + (r["tactical_role"],)] += mins
                starter_role_apps[key + (r["tactical_role"],)] += 1
                starter_total_apps[key] += 1
        elif r.get("lineup_status") == "SUBSTITUTE" and r.get("tactical_role") != "UNCLASSIFIED":
            sub_role_minutes[key + (r["tactical_role"],)] += mins
            sub_role_apps[key + (r["tactical_role"],)] += 1

    profiles = []
    for base in base_profiles:
        season, team_id, player_id = base.get("season", ""), base.get("team_id", ""), base.get("player_id", "")
        team_name = ""
        matching_keys = [k for k in all_obs if k[0] == season and k[1] == team_id and k[3] == player_id]
        if matching_keys:
            team_name = matching_keys[0][2]
        key = (season, team_id, team_name, player_id)
        role_values = {k[4]: v for k, v in starter_role_minutes.items() if k[:4] == key}
        ranked = sorted(role_values.items(), key=lambda x: (-x[1], x[0]))
        total_minutes = num(base.get("minutes")) or total_obs_minutes.get(key, 0.0)
        total_appearances = int(num(base.get("matches")) or total_obs_apps.get(key, 0))
        starter_minutes = starter_total_minutes.get(key, 0.0)
        classified_minutes = sum(role_values.values())
        classified_apps = starter_total_apps.get(key, 0)
        if ranked:
            primary, primary_minutes = ranked[0]
            share = primary_minutes / classified_minutes if classified_minutes else 0.0
            secondary = ";".join(f"{role}:{mins:.1f}" for role, mins in ranked[1:])
            if classified_apps >= 5 and share >= 0.70:
                status, primary_label = "PRIMARY_ROLE", primary
            elif classified_apps >= 5:
                status, primary_label = "MIXED_ROLE", "MIXED_ROLE"
            else:
                status, primary_label = "LOW_SAMPLE", primary
        elif total_minutes <= 0:
            primary = primary_label = "NO_MINUTES"
            share, secondary, status = 0.0, "", "NO_MINUTES"
        elif starter_minutes <= 0 and any(r.get("lineup_status") == "SUBSTITUTE" for r in all_obs.get(key, [])):
            primary = primary_label = "SUBSTITUTE_ONLY"
            share, secondary, status = 0.0, "", "SUBSTITUTE_ONLY"
        else:
            primary = primary_label = "UNOBSERVED"
            share, secondary, status = 0.0, "", "UNOBSERVED"

        sub_roles = {k[4]: v for k, v in sub_role_minutes.items() if k[:4] == key}
        sub_ranked = sorted(sub_roles.items(), key=lambda x: (-x[1], x[0]))
        sub_usage = ";".join(f"{role}:{mins:.1f}" for role, mins in sub_ranked)
        sub_apps = sum(sub_role_apps[k] for k in sub_role_apps if k[:4] == key)
        profiles.append({
            "season": season, "team_id": team_id, "team_name": team_name,
            "player_id": player_id, "player_name": base.get("player_name", ""),
            "total_appearances": total_appearances, "total_observed_minutes": round(total_minutes, 1),
            "starter_appearances_classified": classified_apps,
            "starter_observed_minutes": round(starter_minutes, 1),
            "classified_starter_minutes": round(classified_minutes, 1),
            "role_classification_starter_minute_coverage": round(classified_minutes / starter_minutes, 4) if starter_minutes else 0,
            "role_classification_total_minute_coverage": round(classified_minutes / total_minutes, 4) if total_minutes else 0,
            "primary_tactical_role": primary_label, "dominant_role_candidate": primary,
            "dominant_role_starter_minute_share": round(share, 4),
            "role_stability_status": status, "secondary_starter_role_minutes": secondary,
            "substitute_role_usage_minutes": sub_usage, "substitute_role_usage_appearances": sub_apps
        })

    # Player trajectories use starter-only roles; substitute usage stays separate.
    by_player = collections.defaultdict(list)
    for p in profiles:
        by_player[p["player_id"]].append(p)
    trajectories = []
    seasons_order = ("2023/24", "2024/25", "2025/26")
    for pid, rows in by_player.items():
        row = {"player_id": pid, "player_name": next((x["player_name"] for x in rows if x["player_name"]), "")}
        roles_ordered = []
        for season in seasons_order:
            found = [x for x in rows if x["season"] == season]
            suffix = season.replace("/", "_")
            if found:
                p = max(found, key=lambda x: num(x["total_observed_minutes"]))
                role = p["dominant_role_candidate"] if p["role_stability_status"] not in (
                    "MIXED_ROLE", "NO_MINUTES", "UNOBSERVED", "SUBSTITUTE_ONLY") else p["role_stability_status"]
                row[suffix + "_team"] = p["team_name"]
                row[suffix + "_role"] = role
                row[suffix + "_role_share"] = p["dominant_role_starter_minute_share"]
                row[suffix + "_status"] = p["role_stability_status"]
                roles_ordered.append((season, role))
            else:
                row[suffix + "_team"] = ""
                row[suffix + "_role"] = ""
                row[suffix + "_role_share"] = ""
                row[suffix + "_status"] = ""
        concrete = [role for _, role in roles_ordered if role not in (
            "MIXED_ROLE", "NO_MINUTES", "UNOBSERVED", "SUBSTITUTE_ONLY")]
        row["observed_seasons"] = len(roles_ordered)
        row["role_trajectory"] = " -> ".join(f"{s}:{r}" for s, r in roles_ordered)
        row["role_change_count"] = sum(a != b for a, b in zip(concrete, concrete[1:]))
        trajectories.append(row)

    club_counts = collections.Counter()
    for p in profiles:
        if p["role_stability_status"] == "PRIMARY_ROLE":
            club_counts[(p["season"], p["team_id"], p["team_name"], p["dominant_role_candidate"])] += 1
    club_rows = [{"season": k[0], "team_id": k[1], "team_name": k[2],
                  "tactical_role": k[3], "players": n} for k, n in sorted(club_counts.items())]

    substitute_rows = []
    for k, minutes in sub_role_minutes.items():
        substitute_rows.append({
            "season": k[0], "team_id": k[1], "team_name": k[2], "player_id": k[3],
            "tactical_role_inferred": k[4], "substitute_appearances": sub_role_apps[k],
            "substitute_minutes": round(minutes, 1),
            "primary_role_eligible": "NO",
            "reason": "Substitute role is inferred by spatial proximity to a starter, not an official role label."
        })

    evidence = [
        ["LEG-2025-26-ATA-PIS-MD1","2025/26","Atalanta-Pisa MD1","Formation slots","Official Lega match report gives both starting XIs and both 3-4-2-1 formation diagrams.","DIRECT_OFFICIAL_MATCH_REPORT","https://images.legaseriea.it/image/private/fl_attachment/prd/i8bvtbz3ratf6z0k8lai.pdf#page=2"],
        ["LEG-2024-25-COM-JUV-MD24","2024/25","Como-Juventus MD24","Formation slots","Official Lega report lists lineups and 4-2-3-1 for both teams; it also includes average-position and substitution pages.","DIRECT_OFFICIAL_MATCH_REPORT","https://img.legaseriea.it/vimages/67a682c7/2024-25_A_UNICO_UNI_24_COMJUV_ENG.pdf#page=2"],
        ["LEG-2025-26-ATA-INT-MD17","2025/26","Atalanta-Inter MD17","Formation slots","Official Lega report shows Atalanta 3-4-2-1 and Inter 3-5-2 with starting XIs and substitution timeline.","DIRECT_OFFICIAL_MATCH_REPORT","https://images.legaseriea.it/image/private/fl_attachment/prd/hhfh0uuxl0bdk51vludz.pdf#page=2"],
        ["MIL-2023-24-MIL-SAS-MD18","2023/24","Milan-Sassuolo MD18","Rafael Leao / formation","AC Milan official lineup identifies 4-3-3 and places Leao in the forward line.","DIRECT_OFFICIAL_CLUB_LINEUP","https://www.acmilan.com/en/news/articles/serie-a/2023-12-30/ac-milan-v-sassuolo-the-official-line-ups"],
        ["MIL-2024-25-MIL-TOR-MD1","2024/25","Milan-Torino MD1","Rafael Leao / formation","AC Milan official lineup identifies 4-2-3-1 with Leao in the advanced three behind the striker.","DIRECT_OFFICIAL_CLUB_LINEUP","https://www.acmilan.com/en/news/articles/serie-a/2024-08-17/ac-milan-v-torino-official-line-ups"],
        ["MIL-2024-25-MIL-FIO-MD31","2024/25","Milan-Fiorentina MD31","Rafael Leao / formation","AC Milan official lineup identifies 4-2-3-1 with Leao in the advanced three behind the striker.","DIRECT_OFFICIAL_CLUB_LINEUP","https://www.acmilan.com/en/news/articles/serie-a/2025-04-05/ac-milan-v-fiorentina-the-official-line-ups"],
        ["MIL-2025-26-MIL-ATA-MD36","2025/26","Milan-Atalanta MD36","Rafael Leao / formation","AC Milan official lineup identifies 3-5-2 with Leao and Gimenez as the forward pair.","DIRECT_OFFICIAL_CLUB_LINEUP","https://www.acmilan.com/en/news/articles/serie-a/2026-05-10/ac-milan-v-atalanta-official-line-ups"],
        ["INT-HAKAN-2023-24","2023/24","Inter season review","Hakan Calhanoglu","Inter describes him as regista and the tempo-setter; use REGISTA as a functional overlay, not a forced DM/CM correction.","OFFICIAL_CLUB_ROLE_DESCRIPTION","https://www.inter.it/en/news/hakan-calhanoglu-best-midfielder-serie-a-23-24"],
        ["INT-HAKAN-2025-26","2025/26","Inter season review","Hakan Calhanoglu","Inter describes him as the playmaker entrusted with the keys to midfield; supports retaining a regista/playmaker overlay.","OFFICIAL_CLUB_ROLE_DESCRIPTION","https://www.inter.it/en/news/calhanoglu-season-inter-2025-26"],
        ["ATA-CDK-2023-24","2023/24","Atalanta season review","Charles De Ketelaere","Atalanta described him at signing as attacking midfielder/forward and later as a striker; retain a hybrid AM/FORWARD interpretation.","OFFICIAL_CLUB_ROLE_DESCRIPTION","https://en.atalanta.it/news/charles-de-ketelaere-is-an-atalanta-player"]
    ]
    write_csv(OUT / "player_match_tactical_role_observations_refined.csv", observations)
    write_csv(OUT / "player_season_tactical_roles_starter_only.csv", profiles)
    write_csv(OUT / "player_tactical_role_trajectories_starter_only.csv", trajectories)
    write_csv(OUT / "club_season_tactical_role_profiles_starter_only.csv", club_rows)
    write_csv(OUT / "substitute_role_usage_not_primary.csv", substitute_rows)
    write_csv(OUT / "external_evidence_register.csv", [
        {"evidence_id":e[0],"season":e[1],"match_or_scope":e[2],"subject":e[3],
         "finding":e[4],"evidence_strength":e[5],"source_url":e[6]} for e in evidence
    ])

    report = {
        "status": "EXPLORATORY_EXTERNAL_EVIDENCE_REVIEWED_NOT_CERTIFIED",
        "input_appearances": len(observations),
        "lineup_presence_counts": dict(collections.Counter(r["lineup_status"] for r in observations)),
        "role_confidence_counts_after_substitute_cap": dict(collections.Counter(r["role_confidence"] for r in observations)),
        "player_team_season_profiles": len(profiles),
        "starter_only_profile_status_counts": dict(collections.Counter(p["role_stability_status"] for p in profiles)),
        "starter_only_primary_role_counts": dict(collections.Counter(p["dominant_role_candidate"] for p in profiles if p["role_stability_status"] == "PRIMARY_ROLE")),
        "player_trajectories": len(trajectories),
        "substitute_role_usage_rows": len(substitute_rows),
        "external_official_evidence_records": len(evidence),
        "policy": {
            "confirmed_lineup_presence_is_separate_from_role_confidence": True,
            "substitute_role_confidence_maximum": "medium",
            "substitute_roles_eligible_for_primary_season_role": False,
            "primary_and_mixed_profiles_use_confirmed_starters_only": True,
            "predicted_lineups_used": False, "raw_sources_modified": False,
            "training": False, "neon_writes": False, "odds": False, "h2h": False
        },
        "limits": [
            "External official sources validate formation diagrams and selected player role descriptions; they do not individually adjudicate every appearance or every mixed profile.",
            "Starter roles remain inferred from official formation, broad provider position and observed average-position lane.",
            "Official formation diagrams are starting snapshots, not full in-possession/out-of-possession tracking.",
            "The external register is targeted corroboration, not a complete external audit of all 1,140 matches."
        ]
    }
    (OUT / "external_role_validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if len(profiles) != len(base_profiles):
        raise SystemExit(f"Profile coverage mismatch: {len(profiles)} != {len(base_profiles)}")
    if sum(report["lineup_presence_counts"].values()) != len(observations):
        raise SystemExit("Observation count mismatch")


if __name__ == "__main__":
    main()

# Trigger external evidence review after workflow file publication.
