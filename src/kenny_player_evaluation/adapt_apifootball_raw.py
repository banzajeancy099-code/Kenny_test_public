from __future__ import annotations
import argparse, csv, json
from collections import Counter
from pathlib import Path
from typing import Any

TEAM_ID = "495"
PLAYER_FIELDS = ["player_id","name","position"]
APP_FIELDS = ["player_id","match_id","date","competition","opponent","minutes","started","role","team_id","source_url","observed_at","home_away","formation","team_possession_pct","score_state","opponent_strength_band"]
STAT_FIELDS = ["player_id","match_id","goals","assists","shots","shots_on_target","key_passes","interceptions","successful_dribbles"]

def rows_from(path: Path):
    obj=json.loads(path.read_text(encoding="utf-8"))
    rows=obj if isinstance(obj,list) else obj.get("response",obj.get("data",obj.get("results",[]))) if isinstance(obj,dict) else None
    if not isinstance(rows,list): raise ValueError("JSON must contain a list of player-match rows")
    return [r for r in rows if isinstance(r,dict)]

def s(v): return "" if v is None else str(v)
def group(stats,key):
    return stats[0].get(key) or {} if isinstance(stats,list) and stats and isinstance(stats[0],dict) else {}
def get(stats,g,k): return s(group(stats,g).get(k))

def adapt(input_json: Path, output_dir: Path, team_id: str=TEAM_ID):
    raw=rows_from(input_json); players={}; apps=[]; stats_out=[]; seen=set(); duplicates=[]; excluded=Counter(); missing=0; positions=Counter()
    for r in raw:
        tid=s(r.get("source_team_id"))
        if tid != str(team_id): excluded[tid or "MISSING"]+=1; continue
        pid=s(r.get("source_player_id")).strip(); mid=s(r.get("source_fixture_id")).strip()
        if not pid or not mid: missing+=1; continue
        pair=(pid,mid)
        if pair in seen: duplicates.append({"player_id":pid,"match_id":mid}); continue
        seen.add(pair)
        g=group(r.get("statistics"),"games"); pos=s(g.get("position")).strip(); positions[pos or "MISSING"]+=1
        if pid not in players: players[pid]={"player_id":pid,"name":s(r.get("player_name")),"position":pos}
        elif not players[pid]["position"] and pos: players[pid]["position"]=pos
        sub=g.get("substitute"); started=("false" if sub else "true") if isinstance(sub,bool) else ""
        apps.append({"player_id":pid,"match_id":mid,"date":s(r.get("fixture_date")),"competition":s(r.get("competition")),"opponent":s(r.get("opponent")),"minutes":s(g.get("minutes")),"started":started,"role":"","team_id":tid,"source_url":s(r.get("source_url")),"observed_at":s(r.get("observed_at")),"home_away":"","formation":"","team_possession_pct":"","score_state":"","opponent_strength_band":""})
        st=r.get("statistics")
        stats_out.append({"player_id":pid,"match_id":mid,"goals":get(st,"goals","total"),"assists":get(st,"goals","assists"),"shots":get(st,"shots","total"),"shots_on_target":get(st,"shots","on"),"key_passes":get(st,"passes","key"),"interceptions":get(st,"tackles","interceptions"),"successful_dribbles":get(st,"dribbles","success")})
    output_dir.mkdir(parents=True,exist_ok=True)
    for name,fields,data in [("players.csv",PLAYER_FIELDS,list(players.values())),("appearances.csv",APP_FIELDS,apps),("player_match_stats.csv",STAT_FIELDS,stats_out)]:
        with (output_dir/name).open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(data)
    audit={"adapter":"KPE API-Football raw adapter","version":"1.0.0","input_file":input_json.name,"team_id_filter":str(team_id),"source_rows_total":len(raw),"source_rows_selected_team":len(apps)+len(duplicates),"source_rows_excluded_other_teams":dict(excluded),"rows_missing_player_or_fixture_id":missing,"duplicate_player_fixture_rows_excluded":duplicates,"output_players":len(players),"output_appearances":len(apps),"output_stat_rows":len(stats_out),"unique_fixtures":len({a["match_id"] for a in apps}),"unique_player_ids":len(players),"provider_broad_position_counts":dict(positions),"tactical_roles_assigned":0,"xg_xa_source_fields_present":False,"nulls_preserved":True,"odds_used":False,"h2h_used":False,"database_writes":False,"model_training":False,"limitations":["G/D/M/F sont des positions larges, pas des rôles tactiques.","Titulaire est dérivé du booléen substitute et reste une inférence fournisseur.","Aucune métrique absente n'est convertie en zéro.","xG/xA, passes réussies, sous-types de duels et rôles tactiques ne sont pas inventés.","Les joueurs adverses sont exclus du profil Genoa."]}
    (output_dir/"adapter_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    return audit

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True,type=Path); p.add_argument("--output-dir",required=True,type=Path); p.add_argument("--team-id",default=TEAM_ID); a=p.parse_args()
    print(json.dumps(adapt(a.input,a.output_dir,a.team_id),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
