"""Chronological, opponent-aware and evidence-linked KTE season narrative."""
from __future__ import annotations
from collections import defaultdict, Counter


def _ordered(rows):
    return sorted(list(rows), key=lambda r: (str(r.get("kickoff_utc", "")), str(r.get("event_id", ""))))


def _summary(items):
    known = [r for r in items if r.get("kte_points") is not None]
    return {
        "matches": len(items), "known_results": len(known),
        "wins": sum(r["kte_result"] == "W" for r in known),
        "draws": sum(r["kte_result"] == "D" for r in known),
        "losses": sum(r["kte_result"] == "L" for r in known),
        "points": sum(r["kte_points"] for r in known),
        "points_per_match": round(sum(r["kte_points"] for r in known) / len(known), 3) if known else None,
        "goals_for": sum(r["kte_goals_for"] for r in known),
        "goals_against": sum(r["kte_goals_against"] for r in known),
        "goal_difference": sum(r["kte_goals_for"] - r["kte_goals_against"] for r in known),
        "event_ids": [str(r.get("event_id", "")) for r in items],
    }


def build_timeline(rows):
    ordered = _ordered(rows)
    total = len(ordered)
    bands = [("season_start",0,10),("early_season",10,25),("pre_midpoint",25,50),
             ("post_midpoint",50,65),("late_season",65,90),("season_end",90,100.000001)]
    timeline=[]
    for i,row in enumerate(ordered):
        phase=next(n for n,l,h in bands if total and l <= i/total*100 < h)
        timeline.append({"sequence":i+1,"event_id":str(row.get("event_id","")),
            "kickoff_utc":row.get("kickoff_utc"),"phase":phase,"venue":row.get("kte_venue"),
            "opponent_id":row.get("kte_opponent_id"),"opponent":row.get("kte_opponent_name"),
            "goals_for":row.get("kte_goals_for"),"goals_against":row.get("kte_goals_against"),
            "result":row.get("kte_result"),"points":row.get("kte_points"),
            "formation":row.get("formation") or row.get("team_formation"),
            "roles":row.get("team_roles") or row.get("player_roles"),
            "match_state":row.get("match_state") or row.get("score_state")})
    phases=[]
    for name,_,_ in bands:
        selected=[m for m in timeline if m["phase"]==name]
        phases.append({"phase":name,**_summary([r for r in ordered if str(r.get("event_id","")) in {m["event_id"] for m in selected}])})
    return {"status":"DESCRIPTIVE_EXPLORATORY","matches_observed":total,"chronology":timeline,
        "six_phases":phases,"evidence_event_ids":[m["event_id"] for m in timeline],
        "phase_boundary_policy":"match-order percentage bands: 0-<10, 10-<25, 25-<50, 50-<65, 65-<90, 90-100"}


def analyze_match_context(rows):
    ordered=_ordered(rows)
    opponents=defaultdict(list); venues=defaultdict(list); situations=defaultdict(list)
    for row in ordered:
        opponents[(str(row.get("kte_opponent_id","")),str(row.get("kte_opponent_name","unknown")))].append(row)
        venues[row.get("kte_venue","unknown")].append(row)
        state=row.get("match_state") or row.get("score_state")
        if state not in (None,""): situations[str(state)].append(row)
    opponent_records={}
    for (oid,name),items in sorted(opponents.items(),key=lambda x:(x[0][1],x[0][0])):
        opponent_records[name]={"opponent_id":oid,**_summary(items),
            "home_matches":_summary([r for r in items if r.get("kte_venue")=="home"]),
            "away_matches":_summary([r for r in items if r.get("kte_venue")=="away"])}
    return {"status":"DESCRIPTIVE_EXPLORATORY","opponent_records":opponent_records,
        "venue_records":{k:_summary(v) for k,v in sorted(venues.items())},
        "explicit_match_situations":{k:_summary(v) for k,v in sorted(situations.items())},
        "opponent_comparison_policy":"Compares only observed team results and goal difference; no opponent-strength rating is inferred.",
        "situation_evidence_policy":"Only explicit match-state fields; no halftime or score-state timeline is inferred.",
        "limitations":["One or two meetings do not establish a stable matchup pattern.",
          "Opponent strength requires independently sourced opponent-season profiles.",
          "Only explicit match-state fields are used; no halftime or score-state timeline is inferred."]}


def analyze_tactical_evidence(rows):
    ordered=_ordered(rows); formations=defaultdict(list); roles=defaultdict(list); players={}
    previous=None; changes=[]; lineup_rows=0; starters=subs=0
    for row in ordered:
        eid=str(row.get("event_id","")); formation=row.get("formation") or row.get("team_formation")
        if formation:
            formations[str(formation)].append(eid)
            if previous is not None and str(formation)!=previous[1]:
                changes.append({"event_id":eid,"from":previous[1],"to":str(formation),
                    "previous_event_id":previous[0]})
            previous=(eid,str(formation))
        raw_roles=row.get("team_roles") or row.get("player_roles")
        if isinstance(raw_roles,dict):
            for role in raw_roles: roles[str(role)].append(eid)
        elif isinstance(raw_roles,list):
            for role in raw_roles: roles[str(role)].append(eid)
        lineup=row.get("lineup_players") or []
        if lineup: lineup_rows+=1
        stats={str(p.get("player_id")):p for p in (row.get("kpe_player_match_rows") or []) if p.get("player_id") not in (None,"")}
        for item in lineup:
            pid=str(item.get("player_id") or "")
            if not pid: continue
            rec=players.setdefault(pid,{"player_id":pid,"name":item.get("name"),"source_position_codes":Counter(),
                "starter_selections":0,"substitute_selections":0,"appearances_with_minutes":0,
                "minutes_observed":0.0,"captain_selections":0,"event_ids":[]})
            if item.get("source_position_code"): rec["source_position_codes"][str(item["source_position_code"])]+=1
            status=item.get("lineup_status")
            rec["starter_selections"]+=status=="starter"; rec["substitute_selections"]+=status=="substitute"
            rec["captain_selections"]+=item.get("captain") is True
            stat=stats.get(pid,{}); raw=stat.get("raw_player_row") if isinstance(stat.get("raw_player_row"),dict) else stat
            minutes=raw.get("minutes_played",raw.get("minutes"))
            try: minutes=float(minutes) if minutes not in (None,"") else None
            except (ValueError,TypeError): minutes=None
            if minutes is not None:
                rec["minutes_observed"]+=minutes; rec["appearances_with_minutes"]+=minutes>0
            rec["event_ids"].append(eid); rec["name"]=rec["name"] or item.get("name")
            starters+=status=="starter"; subs+=status=="substitute"
    position_labels={"G":"goalkeeper","D":"defender","M":"midfielder","F":"forward"}
    player_records=[]
    for pid,r in sorted(players.items(),key=lambda x:(x[1]["name"] or "",x[0])):
        codes=dict(r["source_position_codes"])
        player_records.append({**{k:v for k,v in r.items() if k!="source_position_codes"},
            "source_position_codes":codes,
            "observed_position_categories":sorted(position_labels.get(c,"unmapped:"+c) for c in codes)})
    return {"status":"DESCRIPTIVE_EXPLORATORY" if formations or lineup_rows else "INSUFFICIENT_TACTICAL_EVIDENCE",
        "formation_evidence":{k:{"matches":len(v),"event_ids":v} for k,v in sorted(formations.items())},
        "formation_changes_between_matches":changes,
        "role_evidence":{k:{"observations":len(v),"event_ids":v} for k,v in sorted(roles.items())},
        "lineup_coverage":{"matches_with_lineup":lineup_rows,"starter_slots":starters,"substitute_slots":subs},
        "player_usage_evidence":player_records,
        "limits":["Formation is a team-sheet label, not proof of in-game shape or tactical instructions.",
          "Position categories are not precise tactical roles.","Selection is not proof of playing time; minutes require player-stat evidence."]}


def build_historical_narrative(rows,timeline=None,match_context=None,tactical=None,deep_context=None):
    ordered=_ordered(rows); timeline=timeline or build_timeline(ordered)
    match_context=match_context or analyze_match_context(ordered)
    tactical=tactical or analyze_tactical_evidence(ordered)
    deep_context=deep_context or {}
    narratives=[]
    for phase in timeline["six_phases"]:
        ids=set(phase["event_ids"]); subset=[r for r in ordered if str(r.get("event_id","")) in ids]
        narratives.append({"phase":phase["phase"],
          "text":f"{phase['matches']} matchs observés : {phase['wins']} victoires, {phase['draws']} nuls, {phase['losses']} défaites, {phase['points']} points, {phase['goals_for']} buts marqués et {phase['goals_against']} encaissés.",
          "evidence_event_ids":phase["event_ids"]})
    highlights=[]
    known=[r for r in ordered if r.get("kte_points") is not None]
    for kind,selector in (("largest_win_margin",lambda r:r["kte_goals_for"]-r["kte_goals_against"]),
                          ("largest_loss_margin",lambda r:r["kte_goals_against"]-r["kte_goals_for"])):
        candidates=[r for r in known if (r["kte_result"]=="W" if kind=="largest_win_margin" else r["kte_result"]=="L")]
        if candidates:
            best=max(selector(r) for r in candidates)
            highlights.append({"type":kind,"margin":best,"event_ids":[str(r["event_id"]) for r in candidates if selector(r)==best]})
    opponent_story=[{"opponent":name,"matches":rec["matches"],"record":f"{rec['wins']}-{rec['draws']}-{rec['losses']}",
        "points":rec["points"],"goal_difference":rec["goal_difference"],"evidence_event_ids":rec["event_ids"]}
        for name,rec in match_context["opponent_records"].items()]
    tactical_story={"formation_counts":{k:v["matches"] for k,v in tactical["formation_evidence"].items()},
        "formation_changes":tactical["formation_changes_between_matches"],
        "lineup_coverage":tactical["lineup_coverage"]}
    club=deep_context.get("club_evolution_events",{})
    states=deep_context.get("match_state_analysis",{})
    return {"status":"EVIDENCE_LINKED_DESCRIPTIVE_NARRATIVE","phase_narratives":narratives,
        "match_highlights":highlights,"opponent_chapter":opponent_story,"tactical_chapter":tactical_story,
        "match_state_chapter":{"status":states.get("status","NOT_AVAILABLE"),
            "matches_with_reconstructable_goal_timeline":states.get("matches_with_reconstructable_goal_timeline",0)},
        "club_events_chapter":{"status":club.get("status","NO_CLUB_EVENT_EVIDENCE"),
            "event_count":club.get("club_event_count",0),"events":club.get("chronological_events",[])},
        "all_claims_have_event_ids":all(bool(p["evidence_event_ids"]) for p in narratives),
        "causal_claims_made":False,
        "limitations":["Narrative is descriptive, not causal.","Missing event, role and club records are explicitly left unavailable.",
          "Opponent comparisons are not strength-adjusted."]}
