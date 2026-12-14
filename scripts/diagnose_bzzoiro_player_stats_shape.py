import json, os, urllib.request, urllib.error
from pathlib import Path
url="https://sports.bzzoiro.com/api/v2/teams/324/player-stats/?season_id=362&league_id=24"
key=os.environ.get("BZZOIRO_API_KEY_5","").strip()
Path("artifacts").mkdir(exist_ok=True)
out={"endpoint":"/teams/324/player-stats/?season_id=362&league_id=24","read_only":True}
try:
 req=urllib.request.Request(url,headers={"Authorization":"Token "+key,"Accept":"application/json"})
 with urllib.request.urlopen(req,timeout=30) as resp:
  raw=resp.read().decode("utf-8")
 data=json.loads(raw)
 out["http_status"]=200
 out["top_level_type"]=type(data).__name__
 out["top_level_keys"]=list(data.keys()) if isinstance(data,dict) else []
 rows=data.get("results",data if isinstance(data,list) else [])
 out["row_count"]=len(rows) if isinstance(rows,list) else None
 out["sample_rows"]=rows[:3] if isinstance(rows,list) else rows
except urllib.error.HTTPError as e:
 out.update({"http_status":e.code,"error":e.read().decode("utf-8","replace")[:500]})
except Exception as e: out["error"]=str(e)
Path("artifacts/bzzoiro_player_stats_shape.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))
if out.get("http_status")!=200: raise SystemExit(1)
