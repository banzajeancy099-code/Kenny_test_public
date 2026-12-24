#!/usr/bin/env python3
import json,os,re,sys,time,urllib.request,urllib.error
from pathlib import Path
BASE="https://sports.bzzoiro.com/api/v2"
BLOCKED=re.compile(r"(head.?to.?head|odds|cote)",re.I)
def clean(x):
 if isinstance(x,dict): return {k:clean(v) for k,v in x.items() if not BLOCKED.search(str(k))}
 if isinstance(x,list): return [clean(v) for v in x]
 return x
def main():
 token=os.getenv("BZZOIRO_API_KEY_5") or os.getenv("BZZOIRO_API_KEY")
 if not token: print("Missing BZZOIRO key"); return 2
 m=json.load(open("data/manifests/bzzoiro_serie_a_2025_26_missing_event_ids.json"))
 out=Path("bzzoiro_serie_a_2025_26_missing_probe"); out.mkdir(exist_ok=True)
 report={"season":m["season"],"matches":[],"api_calls":0,"read_only":True,"training":False,"neon_writes":False,"odds_requested":False,"h2h_requested":False}
 for eid in m["event_ids"]:
  row={"event_id":eid,"routes":{}}
  for route in ("stats","lineups","incidents"):
   status=None; payload=None; error=None
   for attempt in range(6):
    req=urllib.request.Request(f"{BASE}/events/{eid}/{route}/",headers={"Authorization":f"Token {token}","Accept":"application/json"})
    try:
     with urllib.request.urlopen(req,timeout=60) as res: status=res.status; payload=json.loads(res.read().decode()); break
    except urllib.error.HTTPError as e:
     status=e.code; error=e.read().decode("utf-8","replace")[:200]
     if status==429 or 500<=status<600:
      retry=e.headers.get("Retry-After")
      time.sleep(max(1,int(retry)) if retry else min(60,2**(attempt+1)))
      continue
     break
    except Exception as e:
     error=type(e).__name__; time.sleep(min(30,2**(attempt+1)))
   info={"http_status":status,"error":error}
   if payload is not None:
    payload=clean(payload); name=f"{eid}_{route}.json"; (out/name).write_text(json.dumps(payload,ensure_ascii=False)+"\n")
    info["saved_file"]=name
   row["routes"][route]=info; report["api_calls"]+=1; time.sleep(.25)
  report["matches"].append(row)
 (out/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
 print(json.dumps(report,ensure_ascii=False))
 return 0 if all(x["routes"][r]["http_status"]==200 for x in report["matches"] for r in ("stats","lineups","incidents")) else 1
if __name__=="__main__": sys.exit(main())
