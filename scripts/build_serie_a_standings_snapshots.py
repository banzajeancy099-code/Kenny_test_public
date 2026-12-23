#!/usr/bin/env python3
"""Build dated Serie A standings snapshots without counting unplayed fixtures.

Input: preserved OpenFootball TXT result archives.
Output: overall, home, away standings at the completion date of each round,
plus a separate register of later blocks (postponed/rescheduled candidates).
No training, database writes, odds, or H2H predictor features.
"""
from __future__ import annotations

# Calendar audit: carry each explicit kickoff forward within its date group; retain source mode.
# Archive group kickoff times are not evidence of the original pre-season schedule.
import argparse, csv, re, json
from collections import defaultdict
from datetime import date
from pathlib import Path

MONTHS = {m:i for i,m in enumerate(
    ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}
DATE_RE = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
ROUND_RE = re.compile(r"^\s*[▪•]\s*(?:Matchday|Regular Season)\s*[- ]\s*(\d+)\s*$", re.I)
V_RE = re.compile(r"^\s*(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s+\([^)]*\))?\s*$")
SCORE_RE = re.compile(r"^\s*(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+(\d+)-(\d+)(?:\s+\([^)]*\))?\s+(.+?)\s*$")

def parse_archive(path: Path, season: str):
    start_year = int(season[:4])
    current_year = start_year
    last_month = None
    current_round = None
    occurrence = 0
    current_date = None
    current_archive_kickoff_time = ""
    matches = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        rm = ROUND_RE.match(line)
        if rm:
            current_round = int(rm.group(1))
            occurrence += 1
            continue
        dm = DATE_RE.match(line)
        if dm:
            month, day = MONTHS[dm.group(1)], int(dm.group(2))
            if dm.group(3):
                current_year = int(dm.group(3))
            elif last_month is not None and month < last_month:
                current_year += 1
            last_month = month
            current_date = date(current_year, month, day)
            current_archive_kickoff_time = ""
            continue
        if current_round is None or current_date is None:
            continue
        m = V_RE.match(line)
        if m:
            explicit_archive_kickoff_time = m.group(1) or ""
            if explicit_archive_kickoff_time:
                current_archive_kickoff_time = explicit_archive_kickoff_time
            archive_kickoff_time = current_archive_kickoff_time
            archive_kickoff_time_source = "EXPLICIT_LINE" if explicit_archive_kickoff_time else ("INHERITED_SAME_DATE_GROUP" if archive_kickoff_time else "UNAVAILABLE")
            home, away, hg, ag = m.group(2).strip(), m.group(3).strip(), int(m.group(4)), int(m.group(5))
        else:
            m = SCORE_RE.match(line)
            if not m:
                continue
            explicit_archive_kickoff_time = m.group(1) or ""
            if explicit_archive_kickoff_time:
                current_archive_kickoff_time = explicit_archive_kickoff_time
            archive_kickoff_time = current_archive_kickoff_time
            archive_kickoff_time_source = "EXPLICIT_LINE" if explicit_archive_kickoff_time else ("INHERITED_SAME_DATE_GROUP" if archive_kickoff_time else "UNAVAILABLE")
            home, hg, ag, away = m.group(2).strip(), int(m.group(3)), int(m.group(4)), m.group(5).strip()
        matches.append({
            "season": season, "round": current_round, "occurrence": occurrence,
            "date": current_date.isoformat(), "home": home, "away": away,
            "home_goals": hg, "away_goals": ag, "source_line": line_no,
            "archive_listed_kickoff_time": archive_kickoff_time,
            "archive_kickoff_time_source": archive_kickoff_time_source
        })
    if len(matches) != 380:
        raise ValueError(f"{season}: expected 380 scored fixtures, found {len(matches)}")
    teams = {m["home"] for m in matches} | {m["away"] for m in matches}
    rounds = {m["round"] for m in matches}
    if len(teams) != 20 or rounds != set(range(1,39)):
        raise ValueError(f"{season}: invalid structure teams={len(teams)}, rounds={sorted(rounds)}")
    return matches

def stats_for(matches, team, venue):
    played=won=drawn=lost=gf=ga=points=0
    for m in matches:
        is_home = m["home"] == team
        is_away = m["away"] == team
        if not (is_home or is_away): continue
        if venue == "home" and not is_home: continue
        if venue == "away" and not is_away: continue
        scored = m["home_goals"] if is_home else m["away_goals"]
        conceded = m["away_goals"] if is_home else m["home_goals"]
        played += 1; gf += scored; ga += conceded
        if scored > conceded: won += 1; points += 3
        elif scored == conceded: drawn += 1; points += 1
        else: lost += 1
    return {"played":played,"won":won,"drawn":drawn,"lost":lost,
            "gf":gf,"ga":ga,"gd":gf-ga,"points":points}

def make_table(all_matches, teams, venue, season, round_no, cutoff, final=False):
    eligible = [m for m in all_matches if m["date"] <= cutoff]
    rows=[]
    for team in teams:
        s=stats_for(eligible, team, venue)
        row={"season":season,"snapshot_round":round_no,"as_of_date":cutoff,
             "table_type":venue,"team":team,**s}
        if final and venue == "overall":
            row["h2h_points"] = 0
            row["h2h_gd"] = 0
            row["ranking_basis"] = "FIGC_CLASSIFICA_AVULSA"
        else:
            row["ranking_basis"] = "PROVISIONAL_POINTS_GD_GF"
        rows.append(row)

    if final and venue == "overall":
        by_points=defaultdict(list)
        for row in rows:
            by_points[row["points"]].append(row)
        for tied in by_points.values():
            if len(tied) < 2:
                continue
            group={r["team"] for r in tied}
            for row in tied:
                direct=[m for m in eligible if m["home"] in group and m["away"] in group
                        and (m["home"] == row["team"] or m["away"] == row["team"])]
                hp=0; hgf=0; hga=0
                for m in direct:
                    if m["home"] == row["team"]:
                        gf,ga=m["home_goals"],m["away_goals"]
                    else:
                        gf,ga=m["away_goals"],m["home_goals"]
                    hgf += gf; hga += ga
                    if gf > ga: hp += 3
                    elif gf == ga: hp += 1
                row["h2h_points"]=hp
                row["h2h_gd"]=hgf-hga
        rows.sort(key=lambda r:(-r["points"],-r["h2h_points"],-r["h2h_gd"],
                                -r["gd"],-r["gf"],r["team"].casefold()))
        rank_key=lambda r:(r["points"],r["h2h_points"],r["h2h_gd"],r["gd"],r["gf"])
        prior=None; rank=0
        for i,row in enumerate(rows,1):
            key=rank_key(row)
            if key != prior: rank=i
            row["position_provisional"]=rank
            row["tie_status"]=("TIED_AFTER_OFFICIAL_CRITERIA_DRAW_REQUIRED"
                               if sum(1 for x in rows if rank_key(x)==key)>1
                               else "RESOLVED_BY_OFFICIAL_CRITERIA")
            prior=key
    else:
        rows.sort(key=lambda r:(-r["points"],-r["gd"],-r["gf"],r["team"].casefold()))
        prior=None; rank=0
        for i,row in enumerate(rows,1):
            key=(row["points"],row["gd"],row["gf"])
            if key != prior: rank=i
            row["position_provisional"]=rank
            row["tie_status"]=("TIED_ON_PTS_GD_GF" if sum(
                1 for x in rows if (x["points"],x["gd"],x["gf"])==key)>1
                else "CLEAR_ON_PTS_GD_GF")
            prior=key
    return rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",default="data/training")
    ap.add_argument("--out",default="artifacts/serie_a_standings")
    ap.add_argument("--seasons",nargs="+",default=["2023-24","2024-25","2025-26"])
    args=ap.parse_args()
    root=Path(args.root); out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    overall=[]; home=[]; away=[]; delayed=[]; calendar=[]; reports={}
    for season in args.seasons:
        path=root/season/"italy"/"raw"/f"openfootball_serie_a_{season}.txt"
        matches=parse_archive(path,season)
        for m in matches:
            calendar.append({**m, "scheduled_date": "", "kickoff_time": "",
                "actual_played_date": m["date"], "status": "PLAYED_FINAL",
                "score": str(m["home_goals"]) + "-" + str(m["away_goals"]),
                "schedule_metadata_status": "NOT_PRESENT_IN_RAW_SOURCE"})
        groups=defaultdict(list)
        for m in matches: groups[(m["round"],m["occurrence"])].append(m)
        first_group={}
        for (rnd,occ), group in groups.items():
            first_group.setdefault(rnd, group)
            if group is not first_group[rnd]:
                for m in group:
                    delayed.append({**m,"classification":"RESCHEDULED_OR_SPLIT_ROUND_CANDIDATE",
                      "counted_from":m["date"],"not_counted_before_played":True})
        all_teams=sorted({m["home"] for m in matches}|{m["away"] for m in matches})
        last_date=max(m["date"] for m in matches)
        for rnd in range(1,39):
            # Snapshot only when every fixture assigned to this matchday has
            # actually been played. This may be later than the first source
            # block when postponed fixtures are listed in a later block.
            # The table is a chronological "as of" snapshot: it includes every
            # Serie A result actually played by that date, but never a future
            # fixture. Thus an earlier-round recovery is included only from
            # its real played date onward.
            cutoff=last_date if rnd == 38 else max(m["date"] for m in matches if m["round"] == rnd)
            for venue, target in [("overall",overall),("home",home),("away",away)]:
                target.extend(make_table(matches,all_teams,venue,season,rnd,cutoff,final=(rnd==38)))
        reports[season]={"matches":len(matches),"clubs":len(all_teams),
          "rounds":38,"latest_played_date":last_date,
          "later_round_blocks":sum(1 for rnd in range(1,39) if sum(1 for rr,occ in groups if rr==rnd)>1),
          "later_block_matches":sum(1 for x in delayed if x["season"]==season),
          "raw_file":str(path)}
    def write(name, rows):
        if not rows: return
        with (out/name).open("w",newline="",encoding="utf-8") as f:
            fieldnames=list(dict.fromkeys(k for row in rows for k in row.keys()))
            w=csv.DictWriter(f,fieldnames=fieldnames,extrasaction="raise"); w.writeheader(); w.writerows(rows)
    write("standings_overall_by_matchday.csv",overall)
    write("standings_home_by_matchday.csv",home)
    write("standings_away_by_matchday.csv",away)
    write("rescheduled_round_matches_register.csv",delayed)
    write("calendar_fixtures.csv",calendar)
    report={"status":"DERIVED_STANDINGS_NOT_TRAINING","seasons":reports,
      "calendar":{"fixtures":len(calendar),"expected_fixtures":1140,
        "status":"COMPLETE_FOR_PLAYED_FIXTURES_ONLY",
        "fields_present":["season","round","date","actual_played_date","home","away","home_goals","away_goals","score","status","source_line"],
        "fields_not_available_in_raw_source":["original_scheduled_date","kickoff_time","pre_match_fixture_status"],
        "policy":"The source archive contains played fixtures and their recorded dates, not the original scheduling history or kickoff times. Missing schedule metadata remains blank and is never inferred."},
      "snapshot_policy":"For each round, the snapshot date is the actual played date of the last fixture assigned to that round. It includes every league fixture actually played on or before that date, irrespective of its originally assigned round, and excludes every fixture played later. A postponed fixture therefore enters only from its real played date onward.",
      "postponement_policy":"A later source block is kept in a separate candidate register and its match contributes only from its actual played date. Earlier snapshots are not backfilled.",
      "interim_tiebreak":"Points, overall goal difference, goals scored; unresolved ties remain explicitly tied. This is a provisional snapshot ordering, not a claim that final-season head-to-head criteria are already decidable.",
      "final_tiebreak":"Overall final table applies FIGC classifica avulsa: direct-match points, direct-match goal difference, overall goal difference, goals scored. Remaining exact ties are explicitly unresolved for the required draw; title and 17th/18th-place playoff outcomes remain separate sporting decisions. No draw or playoff result is invented.",
      "controls":{"odds":False,"H2H_predictor_features":False,"friendlies_or_cups":False,"training":False,"Neon_writes":False,"deployment":False}}
    (out/"standings_build_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
