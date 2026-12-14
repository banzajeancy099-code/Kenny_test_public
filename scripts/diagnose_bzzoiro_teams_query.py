import json, os, urllib.request, urllib.error
from pathlib import Path
url = "https://sports.bzzoiro.com/api/v2/teams/?league_id=24&season_id=362&limit=200"
key = os.environ.get("BZZOIRO_API_KEY_5", "").strip()
Path("artifacts").mkdir(exist_ok=True)
report = {"endpoint": "/teams/?league_id=24&season_id=362&limit=200", "read_only": True}
try:
    if not key:
        raise RuntimeError("BZZOIRO_API_KEY_5 absent")
    req = urllib.request.Request(url, headers={"Authorization": "Token " + key, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    rows = data.get("results", data if isinstance(data, list) else [])
    report.update({"http_status": 200, "count": data.get("count") if isinstance(data, dict) else len(rows),
                   "teams": [{"id": x.get("id"), "name": x.get("name")} for x in rows if isinstance(x, dict)]})
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", "replace")[:1000]
    report.update({"http_status": e.code, "error_body": body})
except Exception as e:
    report.update({"error": str(e)})
Path("artifacts/bzzoiro_team_query_diagnostic.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(report, ensure_ascii=False))
if report.get("http_status") != 200:
    raise SystemExit(1)
