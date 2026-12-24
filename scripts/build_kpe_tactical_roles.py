#!/usr/bin/env python3
"""Build formation-aware tactical role observations and player trajectories.

Exploratory, deterministic, offline only. Uses confirmed lineups and observed
average positions. No API calls, model training, Neon writes, or raw-data mutation.
"""
from pathlib import Path
import csv, json, re, collections, math

ROOT = Path(".")
DATA = ROOT / "data/raw/bzzoiro_historical/italy_serie_a"
LINEUP_DIR = DATA / "lineup_audit"
BRIDGE = ROOT / "artifacts/position_bridge/player_match_position_bridge.csv"
OUT = ROOT / "artifacts/kpe_tactical_roles"
OUT.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row.keys()))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def formation_numbers(value):
    if value and re.fullmatch(r"\d+(?:-\d+)+", value):
        return tuple(int(x) for x in value.split("-"))
    return tuple()


def assign_formation_slots(starters, formation):
    """Infer starting roles from official formation, broad lineup position and x/y."""
    nums = formation_numbers(formation)
    if not nums:
        return {}
    back = nums[0]
    by_pos = collections.defaultdict(list)
    for row in starters:
        code = row.get("position_code")
        if code in ("G", "D", "M", "F"):
            by_pos[code].append(row)
    roles = {}
    for p in by_pos["G"]:
        roles[p["resolved_player_id"]] = ("GOALKEEPER", "high", "confirmed_lineup_position")

    shape_ok = (len(by_pos["G"]) == 1 and len(by_pos["D"]) == back and
                sum(len(by_pos[x]) for x in ("D", "M", "F")) == 10)
    slot_conf = "high" if shape_ok else "medium"

    defenders = sorted(by_pos["D"], key=lambda p: float(p["avg_y"]))
    for i, p in enumerate(defenders):
        if back == 4:
            role = "FULL_BACK" if i in (0, len(defenders)-1) else "CENTRE_BACK"
        elif back >= 5:
            role = "WING_BACK" if i in (0, len(defenders)-1) else "CENTRE_BACK"
        else:
            role = "CENTRE_BACK"
        roles[p["resolved_player_id"]] = (role, slot_conf, "formation_backline_plus_average_position_lane")

    mids = by_pos["M"]
    mid_sorted_x = sorted(mids, key=lambda p: float(p["avg_x"]))
    mid_sorted_y = sorted(mids, key=lambda p: float(p["avg_y"]))
    wide_mid_ids = set()
    central_mids = list(mids)

    if back == 3 and len(mids) >= 4:
        # Three-at-the-back systems normally use two outer midfield wing-backs.
        for p in (mid_sorted_y[0], mid_sorted_y[-1]):
            roles[p["resolved_player_id"]] = ("WING_BACK", slot_conf, "three_back_shape_plus_wide_midfield_lane")
            wide_mid_ids.add(p["resolved_player_id"])
        central_mids = [p for p in mids if p["resolved_player_id"] not in wide_mid_ids]
    elif back == 5 and len(mids) == 4:
        # The wing-backs are already in the five-player back line.
        for p in (mid_sorted_y[0], mid_sorted_y[-1]):
            roles[p["resolved_player_id"]] = ("WIDE_MIDFIELDER", slot_conf, "five_back_shape_with_four_midfielders")
            wide_mid_ids.add(p["resolved_player_id"])
        central_mids = [p for p in mids if p["resolved_player_id"] not in wide_mid_ids]
    elif back == 4 and len(mids) == 4 and 4 in nums[1:]:
        for p in (mid_sorted_y[0], mid_sorted_y[-1]):
            roles[p["resolved_player_id"]] = ("WIDE_MIDFIELDER", slot_conf, "four_midfield_line_plus_wide_lane")
            wide_mid_ids.add(p["resolved_player_id"])
        central_mids = [p for p in mids if p["resolved_player_id"] not in wide_mid_ids]
    elif back == 4 and len(mids) == 5 and nums == (4, 2, 3, 1):
        # 4-2-3-1: two pivots, two wide attackers and a central number ten.
        deep, advanced = mid_sorted_x[:2], mid_sorted_x[2:]
        roles[deep[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "4231_deepest_pivot")
        roles[deep[1]["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "4231_second_pivot")
        advanced_y = sorted(advanced, key=lambda p: float(p["avg_y"]))
        roles[advanced_y[0]["resolved_player_id"]] = ("WINGER", slot_conf, "4231_wide_attacking_midfielder")
        roles[advanced_y[-1]["resolved_player_id"]] = ("WINGER", slot_conf, "4231_wide_attacking_midfielder")
        roles[advanced_y[1]["resolved_player_id"]] = ("ATTACKING_MIDFIELDER", slot_conf, "4231_central_number_ten")
        central_mids = []
    elif back == 4 and len(mids) == 5 and nums == (4, 3, 2, 1):
        deep_three, advanced_two = mid_sorted_x[:3], mid_sorted_x[3:]
        roles[deep_three[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "4321_deep_midfield_line")
        for p in deep_three[1:]:
            roles[p["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "4321_central_midfield_line")
        for p in advanced_two:
            roles[p["resolved_player_id"]] = ("ATTACKING_MIDFIELDER", slot_conf, "4321_two_advanced_midfielders")
        central_mids = []
    elif back == 4 and len(mids) == 5 and nums == (4, 5, 1):
        for p in (mid_sorted_y[0], mid_sorted_y[-1]):
            roles[p["resolved_player_id"]] = ("WIDE_MIDFIELDER", slot_conf, "451_wide_midfield_line")
            wide_mid_ids.add(p["resolved_player_id"])
        central = sorted([p for p in mids if p["resolved_player_id"] not in wide_mid_ids],
                         key=lambda p: float(p["avg_x"]))
        if central:
            roles[central[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "451_central_midfield_depth")
        for p in central[1:]:
            roles[p["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "451_central_midfield_depth")
        central_mids = []
    elif back == 4 and len(mids) == 5 and nums == (4, 1, 4, 1):
        roles[mid_sorted_x[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "4141_single_pivot")
        line4 = mid_sorted_x[1:]
        line4_y = sorted(line4, key=lambda p: float(p["avg_y"]))
        for p in (line4_y[0], line4_y[-1]):
            roles[p["resolved_player_id"]] = ("WIDE_MIDFIELDER", slot_conf, "4141_wide_midfield_line")
        for p in line4:
            if p["resolved_player_id"] not in roles:
                roles[p["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "4141_central_midfield_line")
        central_mids = []
    elif back == 4 and len(mids) == 4 and nums == (4, 3, 1, 2):
        for i, p in enumerate(mid_sorted_x):
            role = "DEFENSIVE_MIDFIELDER" if i == 0 else "ATTACKING_MIDFIELDER" if i == 3 else "CENTRAL_MIDFIELDER"
            roles[p["resolved_player_id"]] = (role, slot_conf, "4312_midfield_depth_order")
        central_mids = []
    elif back == 4 and len(mids) == 4 and nums == (4, 2, 2, 2):
        for i, p in enumerate(mid_sorted_x):
            role = "DEFENSIVE_MIDFIELDER" if i == 0 else "CENTRAL_MIDFIELDER" if i == 1 else "ATTACKING_MIDFIELDER"
            roles[p["resolved_player_id"]] = (role, slot_conf, "4222_midfield_depth_order")
        central_mids = []

    central_sorted = sorted(central_mids, key=lambda p: float(p["avg_x"]))
    if len(central_sorted) == 1:
        p = central_sorted[0]
        role = "DEFENSIVE_MIDFIELDER" if float(p["avg_x"]) < 47 else "CENTRAL_MIDFIELDER"
        roles[p["resolved_player_id"]] = (role, "medium", "single_central_midfielder_average_position")
    elif len(central_sorted) == 2:
        roles[central_sorted[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "central_midfield_depth_order")
        roles[central_sorted[1]["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "central_midfield_depth_order")
    elif len(central_sorted) >= 3:
        roles[central_sorted[0]["resolved_player_id"]] = ("DEFENSIVE_MIDFIELDER", slot_conf, "central_midfield_depth_order")
        for p in central_sorted[1:]:
            roles[p["resolved_player_id"]] = ("CENTRAL_MIDFIELDER", slot_conf, "central_midfield_depth_order")

    forwards = by_pos["F"]
    f_sorted_x = sorted(forwards, key=lambda p: float(p["avg_x"]))
    f_sorted_y = sorted(forwards, key=lambda p: float(p["avg_y"]))
    if len(forwards) == 1:
        roles[forwards[0]["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "single_centre_forward_slot")
    elif len(forwards) == 2:
        if len(nums) >= 4 and nums[-2:] == (1, 1):
            roles[f_sorted_x[0]["resolved_player_id"]] = ("ATTACKING_MIDFIELDER", slot_conf, "support_forward_plus_striker_depth")
            roles[f_sorted_x[1]["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "support_forward_plus_striker_depth")
        else:
            for p in forwards:
                roles[p["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "two_striker_line")
    elif len(forwards) == 3:
        if nums == (3, 4, 2, 1):
            for p in f_sorted_x[:2]:
                roles[p["resolved_player_id"]] = ("ATTACKING_MIDFIELDER", slot_conf, "3421_two_advanced_attacking_midfielders")
            roles[f_sorted_x[2]["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "3421_central_striker")
        elif len(nums) >= 4 and nums[-2:] == (1, 2):
            roles[f_sorted_x[0]["resolved_player_id"]] = ("ATTACKING_MIDFIELDER", slot_conf, "one_number_ten_behind_two_strikers")
            for p in f_sorted_x[1:]:
                roles[p["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "two_striker_line")
        else:
            roles[f_sorted_y[0]["resolved_player_id"]] = ("WINGER", slot_conf, "three_forward_line_wide_lane")
            roles[f_sorted_y[-1]["resolved_player_id"]] = ("WINGER", slot_conf, "three_forward_line_wide_lane")
            for p in forwards:
                if p["resolved_player_id"] not in roles:
                    roles[p["resolved_player_id"]] = ("CENTRE_FORWARD", slot_conf, "three_forward_line_central_lane")
    else:
        for p in forwards:
            roles[p["resolved_player_id"]] = ("CENTRE_FORWARD", "low", "nonstandard_forward_count")
    return roles


def main():
    if not BRIDGE.exists():
        raise SystemExit(f"Missing position bridge: {BRIDGE}")
    cross_candidates = list(ROOT.rglob("lineup_player_id_crosswalk.csv"))
    profile_candidates = list(ROOT.rglob("player_season_role_profiles.csv"))
    if not cross_candidates or not profile_candidates:
        raise SystemExit("Missing KPE crosswalk or player-season profile artifact")

    bridge_rows = read_csv(BRIDGE)
    cross_rows = read_csv(cross_candidates[0])
    base_profiles = read_csv(profile_candidates[0])
    lineup_files = sorted(LINEUP_DIR.glob("*_confirmed_lineups.json"))
    if len(lineup_files) != 1140:
        raise SystemExit(f"Expected 1,140 confirmed lineup files, found {len(lineup_files)}")

    team_info = {}
    for path in lineup_files:
        doc = json.loads(path.read_text(encoding="utf-8"))
        event_id = str(doc["event_id"])
        for side in ("home", "away"):
            team = doc["lineups"][side]
            team_info[(event_id, str(team["team_id"]))] = {
                "formation": team.get("formation"), "team_name": team.get("team_name"), "side": side
            }

    lineup_index = {}
    for row in cross_rows:
        pid = row.get("resolved_player_id")
        if pid:
            lineup_index[(str(row["event_id"]), str(row["team_id"]), str(pid))] = row
    # Official Monza match-sheet correction is a separate overlay; source JSON is untouched.
    lineup_index[("307372", "1286", "4200")] = {
        "event_id": "307372", "team_id": "1286", "resolved_player_id": "4200",
        "lineup_role": "players", "position_code": "D", "lineup_name": "Georgios Kyriakopoulos",
        "jersey_number": "77", "resolution_method": "official_match_sheet_correction"
    }

    grouped = collections.defaultdict(list)
    for row in bridge_rows:
        grouped[(str(row["event_id"]), str(row["team_id"]))].append(row)

    observations = []
    counters = collections.Counter()
    formations = collections.Counter()
    for key, match_rows in grouped.items():
        info = team_info.get(key)
        if not info:
            continue
        formation = info["formation"] or ""
        formations[formation] += 1
        starters = []
        for r in match_rows:
            cross = lineup_index.get((str(r["event_id"]), str(r["team_id"]), str(r["player_id"])))
            if cross and cross.get("lineup_role") == "players":
                starters.append({**cross, "avg_x": r["avg_x"], "avg_y": r["avg_y"]})
        slot_roles = assign_formation_slots(starters, formation)

        for r in match_rows:
            pid = str(r["player_id"])
            cross = lineup_index.get((str(r["event_id"]), str(r["team_id"]), pid))
            lineup_status = ("STARTER" if cross and cross.get("lineup_role") == "players"
                             else "SUBSTITUTE" if cross and cross.get("lineup_role") == "substitutes"
                             else "NO_LINEUP_LINK")
            lineup_code = cross.get("position_code") if cross else None
            if pid in slot_roles:
                role, confidence, evidence = slot_roles[pid]
                basis = "formation_slot"
            elif lineup_status == "SUBSTITUTE":
                candidates = []
                for sr in starters:
                    if lineup_code and sr.get("position_code") != lineup_code:
                        continue
                    starter_role = slot_roles.get(str(sr["resolved_player_id"]))
                    if not starter_role:
                        continue
                    distance = math.hypot(float(sr["avg_x"]) - float(r["avg_x"]),
                                          float(sr["avg_y"]) - float(r["avg_y"]))
                    candidates.append((distance, starter_role[0], starter_role[2]))
                if not candidates:
                    role, confidence, evidence, basis = "UNCLASSIFIED", "none", "no_comparable_starter_slot", "none"
                else:
                    distance, role, source_evidence = min(candidates, key=lambda x: x[0])
                    confidence = "high" if distance <= 10 else "medium" if distance <= 18 else "low"
                    evidence = f"nearest_starter_distance_{distance:.1f};{source_evidence}"
                    basis = "nearest_starter_spatial_slot"
            else:
                role, confidence, evidence, basis = "UNCLASSIFIED", "none", "no_confirmed_lineup_player_link", "none"
            if lineup_status == "NO_LINEUP_LINK":
                confidence = "none"

            observations.append({
                "season": r["season"], "event_id": r["event_id"], "team_id": r["team_id"],
                "team_name": r["team_name"], "side": info["side"], "player_id": pid,
                "minutes_played": r["minutes_played"], "broad_position": r["role_group"],
                "lineup_position_code": lineup_code or "", "lineup_status": lineup_status,
                "formation": formation, "avg_x": r["avg_x"], "avg_y": r["avg_y"],
                "tactical_role": role, "role_confidence": confidence,
                "assignment_basis": basis, "role_evidence": evidence,
                "id_resolution_method": cross.get("resolution_method") if cross else ""
            })
            counters["observations"] += 1
            counters[f"confidence_{confidence}"] += 1
            counters[f"lineup_{lineup_status.lower()}"] += 1
            counters[f"role_{role}"] += 1

    write_csv(OUT / "player_match_tactical_role_observations.csv", observations)

    season_role = collections.defaultdict(lambda: collections.defaultdict(float))
    season_apps = collections.Counter()
    season_total_apps = collections.Counter()
    season_total_minutes = collections.Counter()
    season_names = {}
    for r in observations:
        key = (r["season"], r["team_id"], r["team_name"], r["player_id"])
        season_total_apps[key] += 1
        season_total_minutes[key] += float(r["minutes_played"] or 0)
        if r["role_confidence"] in ("high", "medium") and r["tactical_role"] != "UNCLASSIFIED":
            season_role[key][r["tactical_role"]] += float(r["minutes_played"] or 0)
            season_apps[key] += 1

    profiles = []
    all_player_keys = set(season_total_apps)
    bridge_compact_keys = {(r["season"], str(r["team_id"]), str(r["player_id"])) for r in bridge_rows}
    team_name_map = {(r["season"], str(r["team_id"])): r["team_name"] for r in bridge_rows}
    for c in cross_rows:
        team_name_map.setdefault((str(c.get("season", "")).replace("_", "/"), str(c["team_id"])), c.get("team_name", ""))
    base_by_key = {}
    for base in base_profiles:
        season, team_id, player_id = base["season"], str(base["team_id"]), str(base["player_id"])
        team_name = team_name_map.get((season, team_id), "")
        key = (season, team_id, team_name, player_id)
        base_by_key[(season, team_id, player_id)] = base
        all_player_keys.add(key)

    for key in sorted(all_player_keys):
        season, team_id, team_name, player_id = key
        roles = season_role.get(key, {})
        ranked = sorted(roles.items(), key=lambda x: (-x[1], x[0]))
        base = base_by_key.get((season, team_id, player_id), {})
        apps = season_apps[key]
        total_apps = season_total_apps[key] or int(float(base.get("matches") or 0))
        total_minutes = season_total_minutes[key] or float(base.get("minutes") or 0)
        if ranked:
            primary, primary_minutes = ranked[0]
            classified_minutes = sum(roles.values())
            share = primary_minutes / classified_minutes if classified_minutes else 0
            secondary = ";".join(f"{role}:{mins:.1f}" for role, mins in ranked[1:])
            status = "PRIMARY_ROLE" if apps >= 5 and share >= .70 else "MIXED_ROLE" if apps >= 5 else "LOW_SAMPLE"
            primary_label = primary if status != "MIXED_ROLE" else "MIXED_ROLE"
        elif (season, team_id, player_id) in bridge_compact_keys:
            primary, share, classified_minutes, secondary = "LOW_CONFIDENCE_ONLY", 0, 0, ""
            status, primary_label = "LOW_CONFIDENCE_ONLY", "LOW_CONFIDENCE_ONLY"
        elif total_minutes > 0:
            primary, share, classified_minutes, secondary = "UNOBSERVED", 0, 0, ""
            status, primary_label = "UNOBSERVED", "UNOBSERVED"
        else:
            primary, share, classified_minutes, secondary = "NO_MINUTES", 0, 0, ""
            status, primary_label = "NO_MINUTES", "NO_MINUTES"
        coverage = classified_minutes / total_minutes if total_minutes else 0
        profiles.append({
            "season": season, "team_id": team_id, "team_name": team_name, "player_id": player_id,
            "player_name": base.get("player_name", ""),
            "total_appearances": total_apps, "total_observed_minutes": round(total_minutes, 1),
            "classified_appearances": apps, "classified_minutes": round(classified_minutes, 1),
            "role_classification_minute_coverage": round(coverage, 4),
            "primary_tactical_role": primary_label, "dominant_role_candidate": primary,
            "dominant_role_minutes_share": round(share, 4),
            "role_stability_status": status, "secondary_role_minutes": secondary
        })
    write_csv(OUT / "player_season_tactical_roles.csv", profiles)

    by_player = collections.defaultdict(dict)
    for p in profiles:
        by_player[p["player_id"]].setdefault(p["season"], []).append(p)
    trajectories = []
    ordered_seasons = ("2023/24", "2024/25", "2025/26")
    for pid, seasons in by_player.items():
        row = {"player_id": pid, "player_name": next((p.get("player_name", "") for p in profiles
                                                        if p["player_id"] == pid and p.get("player_name")), "")}
        roles_ordered = []
        for season in ordered_seasons:
            candidates = seasons.get(season, [])
            suffix = season.replace("/", "_")
            if candidates:
                best = max(candidates, key=lambda x: float(x["total_observed_minutes"]))
                role = best["dominant_role_candidate"] if best["role_stability_status"] not in (
                    "MIXED_ROLE", "NO_MINUTES", "UNOBSERVED", "LOW_CONFIDENCE_ONLY") else best["role_stability_status"]
                row[suffix + "_team"] = best["team_name"]
                row[suffix + "_role"] = role
                row[suffix + "_role_share"] = best["dominant_role_minutes_share"]
                row[suffix + "_status"] = best["role_stability_status"]
                roles_ordered.append((season, role))
            else:
                row[suffix + "_team"] = ""
                row[suffix + "_role"] = ""
                row[suffix + "_role_share"] = ""
                row[suffix + "_status"] = ""
        concrete = [role for _, role in roles_ordered if role not in (
            "MIXED_ROLE", "NO_MINUTES", "UNOBSERVED", "LOW_CONFIDENCE_ONLY")]
        row["observed_seasons"] = len(roles_ordered)
        row["role_trajectory"] = " -> ".join(f"{season}:{role}" for season, role in roles_ordered)
        row["role_change_count"] = sum(1 for a, b in zip(concrete, concrete[1:]) if a != b)
        trajectories.append(row)
    write_csv(OUT / "player_tactical_role_trajectories.csv", trajectories)

    club_counts = collections.Counter()
    for p in profiles:
        if p["role_stability_status"] == "PRIMARY_ROLE":
            club_counts[(p["season"], p["team_id"], p["team_name"], p["dominant_role_candidate"])] += 1
    club_rows = [{"season": k[0], "team_id": k[1], "team_name": k[2],
                  "tactical_role": k[3], "players": v} for k, v in sorted(club_counts.items())]
    write_csv(OUT / "club_season_tactical_role_profiles.csv", club_rows)

    report = {
        "status": "EXPLORATORY_TACTICAL_ROLE_CLASSIFICATION_NOT_CERTIFIED",
        "confirmed_lineup_files": len(lineup_files),
        "team_match_formations": sum(formations.values()),
        "formations_seen": dict(formations),
        "position_bridge_appearances": len(bridge_rows),
        "tactical_role_observations": len(observations),
        "lineup_join_counts": {k.replace("lineup_", ""): v for k, v in counters.items() if k.startswith("lineup_")},
        "confidence_counts": {k.replace("confidence_", ""): v for k, v in counters.items() if k.startswith("confidence_")},
        "tactical_role_counts": {k.replace("role_", ""): v for k, v in counters.items() if k.startswith("role_")},
        "player_team_season_profiles": len(profiles),
        "player_trajectory_rows": len(trajectories),
        "club_season_role_rows": len(club_rows),
        "profile_status_counts": dict(collections.Counter(p["role_stability_status"] for p in profiles)),
        "profiles_with_minutes_from_position_bridge": len(bridge_compact_keys),
        "profiles_no_minutes": sum(p["role_stability_status"] == "NO_MINUTES" for p in profiles),
        "profiles_unobserved": sum(p["role_stability_status"] == "UNOBSERVED" for p in profiles),
        "profiles_low_confidence_only": sum(p["role_stability_status"] == "LOW_CONFIDENCE_ONLY" for p in profiles),
        "primary_role_counts": dict(collections.Counter(
            p["dominant_role_candidate"] for p in profiles if p["role_stability_status"] == "PRIMARY_ROLE")),
        "guards": {
            "confirmed_lineups_only": True, "predicted_lineups_used": False,
            "raw_sources_modified": False, "fuzzy_name_matching_used": False,
            "missing_metrics_imputed_zero": False, "training": False,
            "neon_writes": False, "odds": False, "h2h": False
        },
        "method_limits": [
            "Tactical sub-roles are inferred from formation slots and observed average-position coordinates; they are not official provider sub-position labels.",
            "Substitute roles are inferred from the nearest same-lineup-position starter slot and carry distance-based confidence.",
            "Role trajectories describe observed usage, not a causal explanation or a certified player identity beyond the existing crosswalk.",
            "Roster profiles without minutes, without average-position observations, or with only low-confidence assignments are retained with explicit statuses.",
            "No H-3 availability or pre-match admissibility is implied."
        ],
        "outputs": [
            "player_match_tactical_role_observations.csv", "player_season_tactical_roles.csv",
            "player_tactical_role_trajectories.csv", "club_season_tactical_role_profiles.csv"
        ]
    }
    (OUT / "tactical_role_coverage_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if len(observations) != len(bridge_rows):
        raise SystemExit(f"Position bridge coverage mismatch: {len(observations)} vs {len(bridge_rows)}")
    if len(profiles) != len(base_profiles):
        raise SystemExit(f"Player-season profile coverage mismatch: {len(profiles)} vs {len(base_profiles)}")


if __name__ == "__main__":
    main()
