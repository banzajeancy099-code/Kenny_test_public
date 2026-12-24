#!/usr/bin/env python3
"""Build a conservative player-ID crosswalk and role-first Serie A profiles.

Inputs are restored historical Bzzoiro artifacts. Raw lineups are never edited.
No API calls, training, database writes, odds, or H2H are used.
"""
from pathlib import Path
import csv, json, re, unicodedata, collections

ROOT = Path(".")
DATA = ROOT / "data/raw/bzzoiro_historical/italy_serie_a"
LINEUPS = DATA / "lineup_audit"
EVENTS = DATA
OUT = ROOT / "artifacts/kpe_followup"
OUT.mkdir(parents=True, exist_ok=True)

# Aliases are explicit variants in the 2025/26 lineup feed. Each ID must exist
# exactly once in that club's own 2025/26 player-season roster before use.
ALIASES = {
 (59,"Amorim",4):2288, (59,"W. L. Ouedraogo",99):22627,
 (60,"J. T. Helgason",14):1830, (64,"M. D. Luca",9):4853,
 (64,"R. F. Mussolini",22):991, (67,"A. D. Pardo",18):2219,
 (67,"M. N. Adopo",8):2203, (67,"Z. Pedro",32):4108,
 (68,"H. N. Caviglia",14):1341, (69,"A. L. Borgne",55):4300,
 (69,"I. V. d. Brempt",77):2840, (69,"L. Bonsignori",57):4460,
 (69,"M. O. Kempf",2):2836, (70,"V. Castellanos",11):2018,
 (73,"Bremer",3):4634, (74,"H. N. Caviglia",41):1341,
 (75,"V. I. Bayo",15):2587, (76,"D. D. Battisti",71):4693,
 (76,"J. A. Akpro",11):3866, (77,"F. P. Esposito",94):1691,
 (77,"R. D. Gennaro",12):4537, (78,"F. Anjorin",14):1854,
 (78,"Perciun",83):4863,
}

def norm(value):
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", value)

# Load all available team-season player aggregates from the three seasons.
aggregates = {}
for path in DATA.glob("**/teams/*_player_season_stats.json"):
    doc = json.loads(path.read_text(encoding="utf-8"))
    season, team_id = doc.get("season_label"), int(doc["team_id"])
    for row in doc.get("player_season_stats", []):
        player = row.get("player") or {}
        player_id = player.get("id")
        if player_id is None:
            continue
        aggregates[(season, team_id, int(player_id))] = {
            "player_id": int(player_id), "player_name": player.get("name"),
            "short_name": player.get("short_name"), **row
        }

rosters = collections.defaultdict(list)
for (season, team_id, _), row in aggregates.items():
    if season == "2025/26":
        rosters[team_id].append(row)

# Crosswalk every listed starter and substitute. Source IDs are preserved;
# 2025/26 null IDs are resolved only by exact roster name or explicit alias.
crosswalk, unresolved, method_counts = [], [], collections.Counter()
lineup_files = sorted(LINEUPS.glob("*_confirmed_lineups.json"))
for path in lineup_files:
    doc = json.loads(path.read_text(encoding="utf-8"))
    season, event_id = doc["season"], int(doc["event_id"])
    for side in ("home", "away"):
        team = doc["lineups"][side]
        team_id = int(team["team_id"])
        index = collections.defaultdict(list)
        for roster_row in rosters.get(team_id, []):
            for key in ("short_name", "player_name"):
                token = norm(roster_row.get(key))
                if token:
                    index[token].append(roster_row)
        for lineup_role in ("players", "substitutes"):
            for player in team.get(lineup_role, []):
                source_id = player.get("id")
                resolved_id = int(source_id) if source_id is not None else None
                method = "source_id" if resolved_id is not None else None
                if resolved_id is None and season == "2025_26":
                    matches = index.get(norm(player.get("short_name")), []) or index.get(norm(player.get("name")), [])
                    unique = {int(x["player_id"]) for x in matches}
                    if len(unique) == 1:
                        resolved_id = next(iter(unique))
                        method = "exact_season_roster_name"
                    if resolved_id is None:
                        alias_id = ALIASES.get((team_id, player.get("name"), player.get("jersey_number")))
                        if alias_id is not None:
                            valid = [x for x in rosters.get(team_id, []) if int(x["player_id"]) == alias_id]
                            if len(valid) == 1:
                                resolved_id = alias_id
                                method = "manual_alias_verified_against_team_season_roster"
                if resolved_id is None:
                    unresolved.append([event_id, season, team_id, team.get("team_name"), side, lineup_role, player.get("name"), player.get("jersey_number")])
                else:
                    method_counts[method] += 1
                crosswalk.append({
                    "season": season, "event_id": event_id, "team_id": team_id,
                    "team_name": team.get("team_name"), "side": side, "lineup_role": lineup_role,
                    "lineup_name": player.get("name"), "short_name": player.get("short_name"),
                    "jersey_number": player.get("jersey_number"), "position_code": player.get("position"),
                    "source_player_id": source_id, "resolved_player_id": resolved_id,
                    "resolution_method": method or "unresolved"
                })

def write_csv(path, rows, fields=None):
    if fields is None:
        fields = list(dict.fromkeys(k for row in rows for k in row.keys()))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

write_csv(OUT / "lineup_player_id_crosswalk.csv", crosswalk)

# Inspect the Monza 2024/25 event and add an independent correction layer.
monza_event_path = EVENTS / "2024_25/events/307372.json"
monza_lineup_path = LINEUPS / "307372_confirmed_lineups.json"
monza_event = json.loads(monza_event_path.read_text(encoding="utf-8"))
monza_lineup = json.loads(monza_lineup_path.read_text(encoding="utf-8"))["lineups"]["home"]
monza_positions = monza_event["team_match_stats"]["average_positions"]["home"]
monza_listed_ids = {int(p["id"]) for p in monza_lineup["players"] if p.get("id") is not None}
monza_candidates = []
for player in monza_positions:
    player_id = int(player["player_id"])
    if player_id not in monza_listed_ids:
        roster = aggregates.get(("2024/25", 1286, player_id), {})
        monza_candidates.append({
            "player_id": player_id, "name": player.get("name"), "position_code": player.get("pos"),
            "season_roster_name": roster.get("player_name"),
            "season_minutes": roster.get("minutes")
        })
monza_report = {
    "event_id": 307372, "team": "Monza", "api_starters_listed": len(monza_lineup["players"]),
    "formation": monza_lineup.get("formation"),
    "candidates_not_in_api_starter_list": monza_candidates,
    "official_correction": {
        "player_id": 4200, "player_name": "Georgios Kyriakopoulos", "jersey_number": 77,
        "position_code": "D", "lineup_role": "starter",
        "source": "https://img.legaseriea.it/vimages/6726a150/2024-25_A_UNICO_UNI_11_MONMIL_ENG.pdf#page=2"
    },
    "decision": "Keep raw Bzzoiro JSON unchanged; apply the official match-sheet correction only in a separate layer."
}
(OUT / "monza_307372_lineup_anomaly.json").write_text(json.dumps(monza_report, ensure_ascii=False, indent=2), encoding="utf-8")
write_csv(OUT / "confirmed_lineup_corrections.csv", [{
    "season":"2024/25", "event_id":307372, "team_id":1286, "team_name":"Monza",
    "side":"home", "lineup_role":"starter", "player_id":4200,
    "player_name":"Georgios Kyriakopoulos", "jersey_number":77, "position_code":"D",
    "formation":"3-4-2-1", "correction_status":"verified_official_match_sheet",
    "verification_source":monza_report["official_correction"]["source"]
}])

# Role distribution from observed match positions; keep every role transition.
role_counts = collections.defaultdict(collections.Counter)
bridge = ROOT / "artifacts/position_bridge/player_match_position_bridge.csv"
with bridge.open(encoding="utf-8", newline="") as handle:
    for row in csv.DictReader(handle):
        key = (row["season"], int(row["team_id"]), int(row["player_id"]))
        role_counts[key][row["role_group"]] += 1

metric_fields = {
 "goals":"goals", "assists":"goal_assist", "shots":"total_shots",
 "shots_on_target":"shots_on_target", "key_passes":"key_pass", "passes":"total_pass",
 "accurate_passes":"accurate_pass", "long_balls":"total_long_balls",
 "accurate_long_balls":"accurate_long_balls", "duels_won":"duel_won",
 "duels_lost":"duel_lost", "aerial_won":"aerial_won", "tackles":"total_tackle",
 "won_tackles":"won_tackle", "interceptions":"interception", "recoveries":"ball_recovery",
 "clearances":"total_clearance", "blocks":"blocked_scoring_attempt",
 "errors_to_goal":"error_lead_to_a_goal", "errors_to_shot":"error_lead_to_a_shot",
 "xg":"expected_goals", "xa":"expected_assists", "big_chances_created":"big_chance_created",
 "saves":"saves", "goals_conceded":"goals_conceded", "goals_prevented":"goals_prevented"
}
profiles = []
for (season, team_id, player_id), row in aggregates.items():
    try:
        minutes = float(row.get("minutes") or 0)
    except (TypeError, ValueError):
        minutes = 0
    roles = role_counts.get((season, team_id, player_id), collections.Counter())
    role_total = sum(roles.values())
    if minutes <= 0:
        role, share, distribution, participation = "NO_MINUTES", None, "", "NO_MINUTES"
    elif role_total == 0:
        role, share, distribution, participation = "UNOBSERVED", None, "", "PLAYED"
    else:
        top_role, top_count = roles.most_common(1)[0]
        role = "MULTI_ROLE" if len(roles) > 1 else top_role
        share = round(top_count / role_total, 4)
        distribution = ";".join(f"{k}:{v}" for k,v in sorted(roles.items()))
        participation = "PLAYED"
    out = {
        "season":season, "team_id":team_id, "player_id":player_id,
        "player_name":row.get("player_name"), "short_name":row.get("short_name"),
        "matches":row.get("matches"), "minutes":minutes, "participation_status":participation,
        "role_group":role, "dominant_role_share":share,
        "role_appearance_distribution":distribution, "avg_rating":row.get("avg_rating")
    }
    for label, field in metric_fields.items():
        value = row.get(field)
        out[label] = value
        try:
            out[label+"_per90"] = round(float(value)*90/minutes, 4) if value is not None and minutes > 0 else None
        except (TypeError, ValueError):
            out[label+"_per90"] = None
    try:
        out["pass_accuracy_pct"] = round(float(row["accurate_pass"])/float(row["total_pass"])*100, 2) if row.get("accurate_pass") is not None and float(row.get("total_pass") or 0)>0 else None
    except (TypeError, ValueError, ZeroDivisionError):
        out["pass_accuracy_pct"] = None
    profiles.append(out)

# Role-specific descriptive percentile indices. Only players with >=450 minutes
# are scored; missing component metrics are omitted, never replaced by zero.
components = {
 "DEFENSE": {
  "DEFENDER":[("tackles_per90",1),("won_tackles_per90",1),("interceptions_per90",1),("clearances_per90",1),("blocks_per90",1),("errors_to_goal_per90",-1),("errors_to_shot_per90",-1)],
  "MIDFIELDER":[("tackles_per90",1),("won_tackles_per90",1),("interceptions_per90",1),("blocks_per90",1),("errors_to_goal_per90",-1),("errors_to_shot_per90",-1)],
  "FORWARD":[("tackles_per90",1),("interceptions_per90",1),("errors_to_goal_per90",-1),("errors_to_shot_per90",-1)],
  "GOALKEEPER":[("saves_per90",1),("goals_prevented_per90",1),("goals_conceded_per90",-1)]},
 "DUELS": {r:[("duels_won_per90",1),("aerial_won_per90",1),("duels_lost_per90",-1)] for r in ("DEFENDER","MIDFIELDER","FORWARD")},
 "PASSES": {
  "DEFENDER":[("accurate_passes_per90",1),("pass_accuracy_pct",1),("accurate_long_balls_per90",1)],
  "MIDFIELDER":[("accurate_passes_per90",1),("pass_accuracy_pct",1),("accurate_long_balls_per90",1)],
  "FORWARD":[("accurate_passes_per90",1),("pass_accuracy_pct",1),("key_passes_per90",1)],
  "GOALKEEPER":[("accurate_passes_per90",1),("pass_accuracy_pct",1),("accurate_long_balls_per90",1)]},
 "RECOVERIES": {r:[("recoveries_per90",1)] for r in ("DEFENDER","MIDFIELDER","FORWARD","GOALKEEPER")},
 "CREATION": {
  "DEFENDER":[("key_passes_per90",1),("xa_per90",1),("assists_per90",1)],
  "MIDFIELDER":[("key_passes_per90",1),("xa_per90",1),("assists_per90",1),("big_chances_created_per90",1)],
  "FORWARD":[("key_passes_per90",1),("xa_per90",1),("assists_per90",1),("xg_per90",1),("goals_per90",1),("big_chances_created_per90",1)]}
}
for dimension, role_map in components.items():
    for role, metrics in role_map.items():
        for field, direction in metrics:
            grouped = collections.defaultdict(list)
            for index, player in enumerate(profiles):
                if player["role_group"] == role and player["minutes"] >= 450 and player.get(field) is not None:
                    grouped[player["season"]].append((float(player[field])*direction, index))
            for season, values in grouped.items():
                values.sort(key=lambda x:x[0]); count=len(values); start=0
                while start<count:
                    end=start+1
                    while end<count and values[end][0] == values[start][0]:
                        end += 1
                    pct = 50.0 if count == 1 else ((start+end-1)/2)/(count-1)*100
                    for _, index in values[start:end]:
                        profiles[index][f"_{dimension}_{field}_pct"] = round(pct,2)
                    start=end
for player in profiles:
    for dimension, role_map in components.items():
        metrics = role_map.get(player["role_group"], [])
        vals = [player.get(f"_{dimension}_{field}_pct") for field,_ in metrics if player.get(f"_{dimension}_{field}_pct") is not None]
        min_count = 1 if dimension == "RECOVERIES" else 2
        player[dimension.lower()+"_score"] = round(sum(vals)/len(vals),2) if len(vals)>=min_count and player["minutes"]>=450 else None
        player[dimension.lower()+"_metric_coverage"] = len(vals)
write_csv(OUT / "player_season_role_profiles.csv", profiles)

report = {
 "status":"EXPLORATORY_CROSSWALK_AND_ROLE_PROFILES_BUILT_NOT_CERTIFIED",
 "lineup_files":len(lineup_files), "lineup_entries":len(crosswalk),
 "lineup_entries_resolved":sum(x["resolved_player_id"] is not None for x in crosswalk),
 "lineup_entries_unresolved":len(unresolved), "resolution_methods":dict(method_counts),
 "unresolved_rows":unresolved,
 "player_season_profiles":len(profiles),
 "profiles_by_season":dict(collections.Counter(x["season"] for x in profiles)),
 "profiles_by_role":dict(collections.Counter(x["role_group"] for x in profiles)),
 "profiles_played":sum(x["participation_status"]=="PLAYED" for x in profiles),
 "profiles_no_minutes":sum(x["participation_status"]=="NO_MINUTES" for x in profiles),
 "multi_role_profiles":sum(x["role_group"]=="MULTI_ROLE" for x in profiles),
 "monza_official_correction_rows":1,
 "guards":{"raw_lineups_modified":False,"predicted_lineups_used":False,"missing_values_imputed_zero":False,"training":False,"neon_writes":False,"odds":False,"h2h":False},
 "files":["lineup_player_id_crosswalk.csv","confirmed_lineup_corrections.csv","monza_307372_lineup_anomaly.json","player_season_role_profiles.csv"]
}
(OUT / "kpe_followup_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k!="unresolved_rows"},ensure_ascii=False,indent=2))
if unresolved:
    raise SystemExit(f"Crosswalk incomplete: {len(unresolved)} unresolved lineup rows")

# Re-run after correcting workflow artifact authentication expressions.
