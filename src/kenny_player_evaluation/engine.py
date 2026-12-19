from __future__ import annotations
import csv, json, math
from collections import defaultdict
from pathlib import Path

ROLE_ALIASES = {
 "centre_back":{"centre-back","center-back","cb","dc","défenseur central"},
 "full_back":{"full-back","right-back","left-back","rb","lb","latéral","wing-back","rwb","lwb"},
 "defensive_midfielder":{"defensive midfielder","dm","mdf","milieu défensif","holding midfielder"},
 "central_midfielder":{"central midfielder","cm","milieu relayeur","box-to-box"},
 "attacking_midfielder":{"attacking midfielder","am","moc","milieu offensif","number 10"},
 "winger":{"winger","lw","rw","ailier","wide forward"},
 "striker":{"striker","centre-forward","center-forward","cf","st","avant-centre","forward"},
}
ROLE_METRICS = {
 "centre_back":["aerial_duels_won_pct","ground_duels_won_pct","interceptions","passes_completed_pct"],
 "full_back":["successful_dribbles","progressive_carries","shot_assists","crosses","ground_duels_won_pct"],
 "defensive_midfielder":["interceptions","ground_duels_won_pct","passes_completed_pct","progressive_passes","line_breaking_passes"],
 "central_midfielder":["progressive_passes","line_breaking_passes","passes_completed_pct","progressive_carries","shot_assists"],
 "attacking_midfielder":["shot_assists","xg_assisted","successful_dribbles","progressive_passes","line_breaking_passes"],
 "winger":["successful_dribbles","progressive_carries","shot_assists","shots","xg"],
 "striker":["goals","shots","xg","shot_assists","aerial_duels_won_pct"],
}
COUNT_METRICS={"goals","assists","shots","interceptions","successful_dribbles","progressive_carries","progressive_passes","line_breaking_passes","shot_assists","crosses","aerial_duels_won","aerial_duels_total","ground_duels_won","ground_duels_total","passes_completed","passes_attempted"}
ALL_METRICS=COUNT_METRICS|{"xg","xg_assisted"}

def read_csv(path):
 if not path.exists(): return []
 with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))

def number(value):
 try:
  if value is None or str(value).strip()=="": return None
  n=float(value)
  return n if math.isfinite(n) else None
 except (TypeError,ValueError): return None

def normalize_role(position):
 p=(position or "").strip().lower()
 for role, aliases in ROLE_ALIASES.items():
  if p in aliases: return role
 return "unclassified"

def pct(a,b):
 return round(100*a/b,2) if a is not None and b not in (None,0) else None

def build_report(team,season,input_dir):
 input_dir=Path(input_dir)
 players=read_csv(input_dir/"players.csv")
 apps=read_csv(input_dir/"appearances.csv")
 stats=read_csv(input_dir/"player_match_stats.csv")
 if not players: raise ValueError("players.csv absent/vide : aucune identité joueur ne sera inventée.")
 if not apps: raise ValueError("appearances.csv absent/vide : aucune minute ne sera déduite.")
 by_id={p["player_id"].strip():p for p in players if p.get("player_id","").strip()}
 stat_map={(s.get("player_id","").strip(),s.get("match_id","").strip()):s for s in stats}
 unique={}; duplicates=[]; invalid=[]
 for a in apps:
  key=(a.get("player_id","").strip(),a.get("match_id","").strip())
  if not all(key): continue
  if key in unique: duplicates.append({"player_id":key[0],"match_id":key[1]}); continue
  unique[key]=a
  m=number(a.get("minutes"))
  if m is None or m<0 or m>130: invalid.append({"player_id":key[0],"match_id":key[1],"minutes":a.get("minutes","")})
 grouped=defaultdict(list)
 for (pid,mid),a in unique.items():
  if pid not in by_id: continue
  s=stat_map.get((pid,mid),{})
  metrics={k:number(s.get(k)) for k in ALL_METRICS}
  grouped[pid].append({"match_id":mid,"date":a.get("date",""),"competition":a.get("competition",""),"opponent":a.get("opponent",""),"minutes":number(a.get("minutes")),"started":(str(a.get("started","")).lower() in {"1","true","yes"}) if str(a.get("started","")).strip() else None,"source_url":a.get("source_url",""),"observed_at":a.get("observed_at",""),"metrics":metrics})
 output=[]
 for pid,p in by_id.items():
  matches=sorted(grouped[pid],key=lambda x:(x["date"],x["match_id"]))
  minutes=sum(x["minutes"] or 0 for x in matches)
  totals={}
  for metric in ALL_METRICS:
   vals=[x["metrics"][metric] for x in matches if x["metrics"][metric] is not None]
   if vals: totals[metric]=round(sum(vals),3)
  totals["aerial_duels_won_pct"]=pct(totals.get("aerial_duels_won"),totals.get("aerial_duels_total"))
  totals["ground_duels_won_pct"]=pct(totals.get("ground_duels_won"),totals.get("ground_duels_total"))
  totals["passes_completed_pct"]=pct(totals.get("passes_completed"),totals.get("passes_attempted"))
  per90={k:round(v*90/minutes,3) for k,v in totals.items() if k in ALL_METRICS and v is not None and minutes>0}
  role=normalize_role(p.get("position",""))
  output.append({"player_id":pid,"name":p.get("name",""),"listed_position":p.get("position",""),"role_group":role,"matches_played":len(matches),"starts":sum(x["started"] is True for x in matches),"starts_known":sum(x["started"] is not None for x in matches),"total_minutes":round(minutes,1),"average_minutes_per_appearance":round(minutes/len(matches),1) if matches else None,"per_match":matches,"season_totals":totals,"per_90":per90,"role_profile":{k:totals.get(k) for k in ROLE_METRICS.get(role,[]) },"evaluation_status":"DESCRIPTIVE_ONLY" if role!="unclassified" else "ROLE_REVIEW_REQUIRED","data_coverage":{"appearances_with_source":sum(bool(x["source_url"]) for x in matches),"stat_lines":sum(any(v is not None for v in x["metrics"].values()) for x in matches),"metric_coverage":{k:sum(x["metrics"][k] is not None for x in matches) for k in ALL_METRICS}}})
 return {"engine":"KPE","version":"0.1.0","team":team,"season":season,"status":"DESCRIPTIVE_ONLY_NOT_TRAINING","players":output,"quality":{"players_loaded":len(by_id),"appearances_loaded":len(apps),"team_ids_in_appearances":sorted({str(a.get("team_id","")) for a in apps}),"confirmed_lineup_appearances":sum(str(a.get("started","")).strip()!="" for a in apps),"unique_player_match_pairs":len(unique),"duplicate_player_match_pairs":duplicates,"invalid_or_missing_minutes":invalid,"metric_coverage_by_appearance":{k:sum(number(s.get(k)) is not None for s in stats) for k in ALL_METRICS},"stats_rows_loaded":len(stats),"integrity":{"odds_used":False,"friendlies_included":False,"database_writes":False,"model_training":False},"limitations":["Une donnée manquante reste null, jamais zéro.","Les rôles sont une première classification à confirmer match par match.","Les taux et valeurs par 90 sont descriptifs et dépendent de définitions de source comparables.","Aucun score global unique ni attribution causale.","Aucune écriture Neon, aucun entraînement KTE, aucun déploiement."]}}

def write_report(report,output_dir):
 out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
 (out/"player_evaluation_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 with (out/"player_match_minutes.csv").open("w",encoding="utf-8",newline="") as f:
  fields=["player_id","player_name","date","competition","team_id","opponent","minutes","started","started_source","source_url","observed_at"]
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
  for p in report["players"]:
   for m in p["per_match"]: w.writerow({"player_id":p["player_id"],"player_name":p["name"],**{k:m.get(k) for k in fields[2:]}})
 lines=[f"# KPE — {report['team']} — {report['season']}","","**Statut : DESCRIPTIF UNIQUEMENT**","","| Joueur | Rôle | Matchs | Titularisations (connues) | Minutes |","|---|---|---:|---:|---:|"]
 for p in report["players"]: lines.append(f"| {p['name']} | {p['role_group']} | {p['matches_played']} | {p['starts']}/{p['starts_known']} | {p['total_minutes']} |")
 lines += ["","## Limites",*[f"- {x}" for x in report["quality"]["limitations"]]]
 (out/"player_evaluation_report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
