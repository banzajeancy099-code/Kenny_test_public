from __future__ import annotations
import argparse, json, os, re, sys, time, unicodedata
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
    return {
        "id": item.get("player_id", item.get("id", p.get("id"))),
        "name": item.get("player_name", item.get("name", p.get("name"))),
    }

def lineup_side(payload, side):
    if payload.get("lineup_status") != "confirmed":
        return None, []
    lineups = payload.get("lineups")
    if not isinstance(lineups, dict) or not isinstance(lineups.get(side), dict):
        return None, []
    block = lineups[side]
    bench = None
    for key in ("substitutes", "subs", "bench", "substitute_players", "substitute"):
        if isinstance(block.get(key), list):
            bench = block[key]; break
    if bench is None:
        return block, []
    return block, [player_obj(x) for x in bench]

def incident_players(payload):
    rows = payload.get("incidents")
    if not isinstance(rows, list): rows = payload.get("results")
    if not isinstance(rows, list): rows = payload.get("events")
    if not isinstance(rows, list): rows = []
    incoming, outgoing = set(), set()
    for ev in rows:
        if not isinstance(ev, dict): continue
        typ = str(ev.get("type", ev.get("incident_type", ""))).casefold()
        if typ not in ("substitution", "subst", "sub"): continue
        # Bzzoiro's documented commentary convention: player goes off,
        # related_player comes on. Also accept explicit incoming/outgoing aliases.
        outp = player_obj(ev.get("player")) if isinstance(ev.get("player"), dict) else player_obj({"id":ev.get("player_id"),"name":ev.get("player_name")})
        inp = player_obj(ev.get("related_player")) if isinstance(ev.get("related_player"), dict) else player_obj({"id":ev.get("related_player_id",ev.get("player_in_id")),"name":ev.get("related_player_name",ev.get("player_in_name"))})
        if outp.get("id") is not None: outgoing.add(str(outp["id"]))
        if outp.get("name"): outgoing.add("name:"+norm(outp["name"]))
        if inp.get("id") is not None: incoming.add(str(inp["id"]))
        if inp.get("name"): incoming.add("name:"+norm(inp["name"]))
    return incoming, outgoing

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--raw-player-stats", required=True)
    ap.add_argument("--output-dir", required=True)
    args=ap.parse_args()
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    fixtures=read_json(args.fixtures)
    raw=read_json(args.raw_player_stats)
    candidates=[]
    # API-Football archive stores one payload per fixture; retain only Genoa rows
    for pack in raw:
        fid=str(pack.get("fixture_id"))
        payload=pack.get("payload",{})
        for team_block in payload.get("response",[]) or []:
            team=(team_block.get("team") or {})
            if norm(team.get("name")) != "genoa": continue
            for pb in team_block.get("players",[]) or []:
                player=pb.get("player") or {}
                stats_list=pb.get("statistics") or []
                games=(stats_list[0].get("games") or {}) if stats_list else {}
                if games.get("substitute") is True and games.get("minutes") is None:
                    candidates.append({"fixture_id":fid,"api_player_id":player.get("id"),
                        "player_name":player.get("name"),"minutes":games.get("minutes"),
                        "substitute":games.get("substitute")})
    client=BzzoiroClient()
    lineup_saved=[]; incidents_saved=[]; report=[]; failures=[]
    for i, f in enumerate(fixtures,1):
        fid=str(f["fixture_id"])
        try:
            lu=client.get(f"/events/{fid}/lineups/")
            lineup_saved.append({"fixture_id":fid,"api_fixture_id":api_fid,"payload":lu})
            time.sleep(0.25)
            inc=client.get(f"/events/{fid}/incidents/")
            incidents_saved.append({"fixture_id":fid,"api_fixture_id":api_fid,"payload":inc})
            status=lu.get("lineup_status")
            home_id=(lu.get("lineups") or {}).get("home",{}).get("team_id")
            away_id=(lu.get("lineups") or {}).get("away",{}).get("team_id")
            incoming,outgoing=incident_players(inc)
            for c in [x for x in candidates if x["fixture_id"]==api_fid]:
                # Player ids are provider-specific; exact names are used only as a cautious crosswalk.
                key="name:"+norm(c["player_name"])
                found_sides=[]
                for side in ("home","away"):
                    block, bench=lineup_side(lu,side)
                    if block is None: continue
                    all_lists=[]
                    for k in ("starting","starting_xi","starting_players","startXI","players","substitutes","subs","bench"):
                        if isinstance(block.get(k),list): all_lists.extend(player_obj(z) for z in block[k])
                    if any(norm(p.get("name"))==norm(c["player_name"]) for p in all_lists):
                        found_sides.append((side,block,bench))
                if status!="confirmed":
                    verdict="LINEUP_UNAVAILABLE"
                elif len(found_sides)!=1:
                    verdict="UNRESOLVED"
                else:
                    side,block,bench=found_sides[0]
                    bench_match=any(norm(p.get("name"))==norm(c["player_name"]) for p in bench)
                    if not bench_match:
                        verdict="UNRESOLVED"
                    elif key in incoming:
                        verdict="SUBSTITUTE_ENTERED"
                    else:
                        verdict="UNUSED_SUBSTITUTE_CANDIDATE"
                report.append({**c,"bzzoiro_event_id":fid,"api_fixture_id":api_fid,"lineup_status":status,
                    "bzzoiro_side":found_sides[0][0] if len(found_sides)==1 else None,
                    "bench_name_match":bool(len(found_sides)==1 and any(norm(p.get("name"))==norm(c["player_name"]) for p in found_sides[0][2])),
                    "substitution_incoming_name_match":("name:"+norm(c["player_name"])) in incoming,
                    "verdict":verdict,
                    "identity_crosswalk":"normalized_exact_name_only; provider player IDs not assumed equivalent"})
        except Exception as exc:
            failures.append({"fixture_id":fid,"error":str(exc)[:500]})
        print(f"[{i}/{len(fixtures)}] event={fid} captured")
    (out/"bzzoiro_lineups_raw.json").write_text(json.dumps(lineup_saved,ensure_ascii=False,indent=2))
    (out/"bzzoiro_incidents_raw.json").write_text(json.dumps(incidents_saved,ensure_ascii=False,indent=2))
    (out/"missing_minutes_280_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    counts={}
    for row in report: counts[row["verdict"]]=counts.get(row["verdict"],0)+1
    summary={"provider":"Bzzoiro","fixtures_expected":len(fixtures),"bzzoiro_events_mapped":len(bzz_events),"lineups_captured":len(lineup_saved),
      "incidents_captured":len(incidents_saved),"api_football_missing_minute_candidates":len(candidates),
      "audit_rows":len(report),"verdict_counts":counts,"failures":failures,
      "odds_requested":False,"h2h_requested":False,"database_writes":False,"model_training":False,
      "note":"Bzzoiro IDs are not assumed equal to API-Football IDs. Exact normalized names are provisional crosswalk only; no automatic confirmation from name match alone."}
    summary["status"]="COMPLETE_REQUIRES_IDENTITY_REVIEW" if not failures and len(report)==len(candidates) else "PARTIAL_OR_UNRESOLVED"
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if failures: sys.exit(2)
if __name__=="__main__": main()
