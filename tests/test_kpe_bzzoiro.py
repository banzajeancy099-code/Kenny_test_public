import json, urllib.error
from kenny_player_evaluation.bzzoiro_client import BzzoiroClient, collect_genoa_season, BzzoiroError

class Response:
 def __init__(self,p): self.p=p
 def __enter__(self): return self
 def __exit__(self,*a): return False
 def read(self): return json.dumps(self.p).encode()

def test_client_uses_minutes_played_and_ignores_zero_minute_bench():
 calls=[]
 def opener(req,timeout=0):
  calls.append(req.full_url)
  url=req.full_url
  if "/teams/?" in url: return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in url: return Response({"count":1,"results":[{"id":77,"status":"finished","league_id":4,"home_team_id":10,"away_team_id":20,"home_team_name":"Genoa","away_team_name":"Roma","event_date":"2023-08-19T18:30:00Z"}]})
  if "/lineups/" in url: return Response({"lineup_status":"confirmed","lineups":{"home":{"starting":[{"player_id":1}]},"away":{"starting":[{"player_id":3}]}}})
  if "/player-stats/" in url: return Response({"event_id":77,"players":[
   {"player_id":1,"player_name":"Starter","position":"CM","team_id":10,"minutes_played":90,"passes_completed":40},
   {"player_id":2,"player_name":"Unused","position":"FW","team_id":10,"minutes_played":0}
  ]})
  raise AssertionError(url)
 client=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 team,matches,players,apps,stats=collect_genoa_season(client)
 assert team["id"]==10 and len(matches)==1
 assert len(players)==1 and players[0]["name"]=="Starter"
 assert apps[0]["minutes"]==90 and apps[0]["match_id"]=="77"
 assert apps[0]["started"] is True and apps[0]["team_id"]==10
 assert stats[0]["passes_completed"]==40
 assert all("odds" not in url and "h2h" not in url for url in calls)

def test_missing_minutes_field_is_rejected():
 def opener(req,timeout=0):
  if "/teams/?" in req.full_url: return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in req.full_url: return Response({"count":1,"results":[{"id":77,"status":"finished","league_id":4,"home_team_id":10,"away_team_id":20,"event_date":"2023-08-19T18:30:00Z"}]})
  return Response({"players":[{"player_id":1,"player_name":"No Minutes"}]})
 c=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 try: collect_genoa_season(c)
 except BzzoiroError as e: assert "minutes_played absent" in str(e)
 else: assert False, "missing minutes should fail closed"

def test_pagination_uses_offset():
 calls=[]
 def opener(req,timeout=0):
  calls.append(req.full_url)
  if "offset=0" in req.full_url: return Response({"count":2,"results":[{"id":1}]})
  return Response({"count":2,"results":[{"id":2}]})
 c=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 rows=c.list_all("/teams/",{})
 assert [x["id"] for x in rows]==[1,2] and len(calls)==2

def test_duplicate_team_name_resolved_by_competition_participation():
 calls=[]
 def opener(req,timeout=0):
  url=req.full_url
  calls.append(url)
  if "/teams/?" in url:
   return Response({"count":2,"results":[
    {"id":10,"name":"Genoa","country_name":"Italy"},
    {"id":11,"name":"Genoa","country_name":"Other"}
   ]})
  if "/events/?" in url:
   if "team_id=10" in url:
    return Response({"count":1,"results":[
     {"id":77,"status":"finished","league_id":4,"home_team_id":10,
      "away_team_id":20,"home_team_name":"Genoa","away_team_name":"Roma",
      "event_date":"2023-08-19T18:30:00Z"}
    ]})
   return Response({"count":0,"results":[]})
  if "/lineups/" in url: return Response({"lineup_status":"unavailable","lineups":None})
  if "/player-stats/" in url:
   return Response({"players":[
    {"player_id":1,"player_name":"Starter","position":"CM","team_id":10,"minutes_played":90}
   ]})
  raise AssertionError(url)
 client=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 team,matches,players,apps,stats=collect_genoa_season(client)
 assert team["id"]==10
 assert [m["id"] for m in matches]==[77]
 assert apps[0]["minutes"]==90
 assert any("team_id=10" in url for url in calls)
 assert any("team_id=11" in url for url in calls)

def test_unused_substitute_without_identity_is_ignored_before_identity_check():
 def opener(req,timeout=0):
  url=req.full_url
  if "/teams/?" in url:
   return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in url:
   return Response({"count":1,"results":[
    {"id":77,"status":"finished","league_id":4,"home_team_id":10,
     "away_team_id":20,"home_team_name":"Genoa","away_team_name":"Roma",
     "event_date":"2023-08-19T18:30:00Z"}
   ]})
  if "/lineups/" in url: return Response({"lineup_status":"unavailable","lineups":None})
  if "/player-stats/" in url:
   return Response({"players":[
    {"player_id":1,"player_name":"Starter","position":"CM","team_id":10,"minutes_played":90},
    {"minutes_played":0,"team_id":10,"player":None}
   ]})
  raise AssertionError(url)
 client=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 team,matches,players,apps,stats=collect_genoa_season(client)
 assert len(players)==1 and players[0]["player_id"]=="1"
 assert len(apps)==1 and apps[0]["minutes"]==90


def test_player_id_is_resolved_from_player_profile_when_match_row_has_no_name():
 calls=[]
 def opener(req,timeout=0):
  url=req.full_url
  calls.append(url)
  if "/teams/?" in url: return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in url: return Response({"count":1,"results":[
   {"id":77,"status":"finished","league_id":4,"home_team_id":10,"away_team_id":20,
    "home_team_name":"Genoa","away_team_name":"Roma","event_date":"2023-08-19T18:30:00Z"}
  ]})
  if "/lineups/" in url: return Response({"lineup_status":"unavailable","lineups":None})
  if "/player-stats/" in url: return Response({"players":[
   {"id":9001,"player_id":501,"minutes_played":90,"team_id":10,"total_pass":42}
  ]})
  if "/players/501/" in url:
   return Response({"id":501,"name":"Verified Player","specific_position":"CM"})
  raise AssertionError(url)
 client=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 team,matches,players,apps,stats=collect_genoa_season(client)
 assert players==[{"player_id":"501","name":"Verified Player","position":"CM"}]
 assert apps[0]["player_id"]=="501" and apps[0]["minutes"]==90
 assert stats[0]["player_id"]=="501"
 assert any("/players/501/" in url for url in calls)



def test_opponent_rows_are_excluded_and_starters_require_confirmed_lineup():
 def opener(req,timeout=0):
  url=req.full_url
  if "/teams/?" in url: return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in url: return Response({"count":1,"results":[{"id":77,"status":"finished","league_id":4,"home_team_id":10,"away_team_id":20,"home_team_name":"Genoa","away_team_name":"Roma","event_date":"2023-08-19T18:30:00Z"}]})
  if "/lineups/" in url: return Response({"lineup_status":"confirmed","lineups":{"home":{"team_id":10,"players":[{"id":1}],"substitutes":[]},"away":{"team_id":20,"players":[{"id":2}],"substitutes":[]}}})
  if "/player-stats/" in url: return Response({"players":[
   {"player_id":1,"player_name":"Genoa Player","team_id":10,"minutes_played":90},
   {"player_id":2,"player_name":"Roma Player","team_id":20,"minutes_played":90}
  ]})
  raise AssertionError(url)
 c=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 _,_,players,apps,_=collect_genoa_season(c)
 assert [p["name"] for p in players]==["Genoa Player"]
 assert len(apps)==1 and apps[0]["team_id"]==10 and apps[0]["started"] is True


def test_missing_team_id_for_playing_row_fails_closed():
 def opener(req,timeout=0):
  url=req.full_url
  if "/teams/?" in url: return Response({"count":1,"results":[{"id":10,"name":"Genoa"}]})
  if "/events/?" in url: return Response({"count":1,"results":[{"id":77,"status":"finished","league_id":4,"home_team_id":10,"away_team_id":20,"event_date":"2023-08-19T18:30:00Z"}]})
  if "/lineups/" in url: return Response({"lineup_status":"unavailable","lineups":None})
  return Response({"players":[{"player_id":1,"player_name":"No team","minutes_played":90}]})
 c=BzzoiroClient(api_key="test",opener=opener,sleep=lambda _:None)
 try: collect_genoa_season(c)
 except BzzoiroError as e: assert "team_id absent" in str(e)
 else: assert False, "missing team_id must fail closed"
