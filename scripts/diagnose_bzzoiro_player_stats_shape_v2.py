import json, os, urllib.request, pathlib
url="https://sports.bzzoiro.com/api/v2/teams/324/player-stats/?season_id=362&league_id=24"
key=os.environ.get("BZZOIRO_API_KEY_5","").strip()
req=urllib.request.Request(url,headers={"Authorization":"Token "+key,"Accept":"application/json"})
with urllib.request.urlopen(req,timeout=30) as r: data=json.loads(r.read().decode("utf-8"))
players=data.get("players",[])
out={"top_level_keys":list(data.keys()),"count":data.get("count"),"players_len":len(players),"sample":players[:2]}
pathlib.Path("artifacts").mkdir(exist_ok=True)
pathlib.Path("artifacts/bzzoiro_player_stats_shape_v2.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))
