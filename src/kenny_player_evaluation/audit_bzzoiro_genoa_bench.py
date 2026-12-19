from __future__ import annotations
import argparse, json, re, sys, time, unicodedata
from pathlib import Path
from kenny_player_evaluation.bzzoiro_client import BzzoiroClient, BzzoiroError

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()

def player_obj(item):
    if not isinstance(item, dict): return {}
    p = item.get("player") if isinstance(item.get("player"), dict) else {}
    return {"id": item.get("player_id", item.get("id", p.get("id"))),
            "name": item.get("player_name", item.get("name", p.get("name")))}

def side_lists(block):
    starters, bench = [], []
    for key in ("starting", "starting_xi", "starting_players", "startXI", "startingXI", "xi", "lineup"):
        if isinstance(block.get(key), list):
            starters = [player_obj(x) for x in block[key]]
            break
    for key in ("substitutes", "subs", "bench", "substitute_players"):
        if isinstance(block.get(key), list):
            bench = [player_obj(x) for x in block[key]]
            break
    # Some schemas expose a combined players list with a starter flag.
    if not starters and isinstance(block.get("players"), list):
        for x in block["players"]:
            p = player_obj(x)
            if x.get("is_substitute") is True or x.get("substitute") is True:
                bench.append(p)
            else:
                starters.append(p)
    return starters, bench

def incident_players(payload):
    rows = payload.get("incidents")
    if not isinstance(rows, list): rows = payload.get("results")
    if not isinstance(rows, list): rows = payload.get("events")
    if not isinstance(rows, list): rows = []
    incoming, outgoing = set(), set()
    for ev in rows:
        if not isinstance(ev, dict) or str(ev.get("type", ev.get("incident_type", ""))).casefold() not in ("substitution", "subst", "sub"):
            continue
        outp = player_obj(ev.get("player")) if isinstance(ev.get("player"), dict) else player_obj({"id":ev.get("player_id"),"name":ev.get("player_name")})
        inp = player_obj(ev.get("related_player")) if isinstance(ev.get("related_player"), dict) else player_obj({"id":ev.get("related_player_id",ev.get("player_in_id")),"name":ev.get("related_player_name",ev.get("player_in_name"))})
        for p, target in ((outp,outgoing),(inp,incoming)):
            if p.get("id") is not None: target.add("id:"+str(p["id"]))
            if p.get("name"): target.add("name:"+norm(p["name"]))
    return incoming, outgoing

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--fixtures",required=True)
    ap.add_argument("--raw-player-stats",required=True)
    ap.add_argument("--output-dir",required=True)
    args=ap.parse_args()
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    fixtures=read_json(args.fixtures)
    raw=read_json(args.raw_player_stats)
    candidates=[]
    for pack in raw:
        api_fid=str(pack.get("fixture_id"))
        payload=pack.get("payload") or {}
        for team_block in payload.get("response",[]) or []:
            if norm((team_block.get("team") or {}).get("name"))!="genoa": continue
            for pb in team_block.get("players",[]) or []:
                player=pb.get("player") or {}
                stats_list=pb.get("statistics") or []
                games=(stats_list[0].get("games") or {}) if stats_list else {}
                if games.get("substitute") is True and games.get("minutes") is None:
                    candidates.append({"api_fixture_id":api_fid,"api_player_id":player.get("id"),
                        "player_name":player.get("name"),"minutes":None,"substitute":True})
    client=BzzoiroClient()
    # Resolve Bzzoiro event IDs independently; never assume API-Football IDs match.
    team_candidates=client.find_team_candidates("Genoa")
    eligible=[]
    for team in team_candidates:
        tid=team.get("id")
        if isinstance(tid,int):
            events=client.list_team_matches(tid,4,"2023-08-01","2024-06-30")
            if events: eligible.append((team,events))
    if len(eligible)!=1:
        raise BzzoiroError(f"Équipe Genoa/Serie A non résolue sans ambiguïté: {len(eligible)} candidat(s) avec matchs.")
    _, bzz_events=eligible[0]
    event_index={}
    for ev in bzz_events:
        key=(str(ev.get("event_date",ev.get("date","")))[:10],
             norm(ev.get("home_team_name",ev.get("home_team",""))),
             norm(ev.get("away_team_name",ev.get("away_team",""))))
        event_index.setdefault(key,[]).append(ev)
    lineups_saved=[]; incidents_saved=[]; report=[]; failures=[]
    for i, fixture in enumerate(fixtures,1):
        api_fid=str(fixture["fixture_id"])
        key=(str(fixture.get("date",""))[:10),norm(fixture.get("home_team")),norm(fixture.get("away_team")))
        matches=event_index.get(key,[])
        if len(matches)!=1:
            failures.append({"api_fixture_id":api_fid,"mapping_key":key,"matches_found":len(matches),"error":"Bzzoiro match mapping not unique"})
            continue
        event=matches[0]; bzz_id=str(event["id"])
        try:
            lu=client.get(f"/events/{bzz_id}/lineups/")
            inc=client.get(f"/events/{bzz_id}/incidents/")
            lineups_saved.append({"api_fixture_id":api_fid,"bzzoiro_event_id":bzz_id,"payload":lu})
            incidents_saved.append({"api_fixture_id":api_fid,"bzzoiro_event_id":bzz_id,"payload":inc})
            status=lu.get("lineup_status")
            incoming,outgoing=incident_players(inc)
            for candidate in (x for x in candidates if x["api_fixture_id"]==api_fid):
                matches_in_lineup=[]
                if status=="confirmed" and isinstance(lu.get("lineups"),dict):
                    for side in ("home","away"):
                        block=lu["lineups"].get(side)
                        if not isinstance(block,dict): continue
                        starters,bench=side_lists(block)
                        if any(norm(p.get("name"))==norm(candidate["player_name"]) for p in starters+bench):
                            matches_in_lineup.append((side,starters,bench))
                if status!="confirmed":
                    verdict="LINEUP_UNAVAILABLE"
                elif len(matches_in_lineup)!=1:
                    verdict="UNRESOLVED"
                else:
                    side,starters,bench=matches_in_lineup[0]
                    bench_match=any(norm(p.get("name"))==norm(candidate["player_name"]) for p in bench)
                    incoming_match=("name:"+norm(candidate["player_name"])) in incoming
                    if not bench_match:
                        verdict="UNRESOLVED"
                    elif incoming_match:
                        verdict="SUBSTITUTE_ENTERED"
                    else:
                        verdict="UNUSED_SUBSTITUTE_CANDIDATE"
                report.append({**candidate,"bzzoiro_event_id":bzz_id,"lineup_status":status,
                    "bzzoiro_side":matches_in_lineup[0][0] if len(matches_in_lineup)==1 else None,
                    "bench_name_match":bool(len(matches_in_lineup)==1 and any(norm(p.get("name"))==norm(candidate["player_name"]) for p in matches_in_lineup[0][2])),
                    "substitution_incoming_name_match":("name:"+norm(candidate["player_name"])) in incoming,
                    "verdict":verdict,"identity_crosswalk":"exact normalized name; provider IDs not assumed equivalent"})
        except Exception as exc:
            failures.append({"api_fixture_id":api_fid,"bzzoiro_event_id":bzz_id,"error":str(exc)[:500]})
        print(f"[{i}/{len(fixtures)}] API fixture={api_fid}; Bzzoiro event={bzz_id}")
        time.sleep(0.2)
    (out/"bzzoiro_lineups_raw.json").write_text(json.dumps(lineups_saved,ensure_ascii=False,indent=2))
    (out/"bzzoiro_incidents_raw.json").write_text(json.dumps(incidents_saved,ensure_ascii=False,indent=2))
    (out/"missing_minutes_280_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    counts={}
    for row in report: counts[row["verdict"]]=counts.get(row["verdict"],0)+1
    summary={"provider":"Bzzoiro","api_fixtures_expected":len(fixtures),"bzzoiro_events_found":len(bzz_events),
      "lineups_captured":len(lineups_saved),"incidents_captured":len(incidents_saved),
      "api_football_missing_minute_candidates":len(candidates),"audit_rows":len(report),
      "verdict_counts":counts,"failures":failures,"odds_requested":False,"h2h_requested":False,
      "database_writes":False,"model_training":False,
      "note":"Bzzoiro event IDs are mapped by exact date and home/away team names. Player IDs are not treated as cross-provider IDs; exact normalized names remain provisional pending identity review."}
    summary["status"]="CAPTURE_COMPLETE_REQUIRES_IDENTITY_REVIEW" if not failures and len(report)==len(candidates) else "PARTIAL_OR_UNRESOLVED"
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if failures: sys.exit(2)

if __name__=="__main__": main()
