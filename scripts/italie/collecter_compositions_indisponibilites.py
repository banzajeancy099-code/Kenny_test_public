#!/usr/bin/env python3
"""Collecte prudente des compositions et indisponibilités historiques Serie A.

Les réponses brutes sont conservées. Les correspondances d'absence sont des
candidats à valider, jamais des faits médicaux ou disciplinaires certifiés.
"""
from __future__ import annotations
import argparse, csv, hashlib, html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

SEASONS={"2023/24","2024/25","2025/26"}
UA="KennyHistoricalCollector/1.0 (public historical-data research)"
INJURY=re.compile(r"\b(infortun\w*|lesion\w*|rottura|problema muscolare|frattura|operat\w*|riabilitazione|indisponibil\w*|out per|non sarà disponibile)\b",re.I)
SUSP=re.compile(r"\b(squalificat\w*|squalifica|giudice sportivo|turn\w* di squalifica|giornat\w* di squalifica)\b",re.I)
RETURN=re.compile(r"\b(rientr\w*|recuperat\w*|a disposizione|convocat\w*)\b",re.I)

def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
def digest(b): return hashlib.sha256(b).hexdigest()
def load_rows(p):
    if p.suffix.lower()==".csv":
        with p.open(newline="",encoding="utf-8-sig") as f: return list(csv.DictReader(f))
    x=json.loads(p.read_text(encoding="utf-8"))
    if isinstance(x,list): return x
    for k in ("matches","data","events","fixtures"):
        if isinstance(x,dict) and isinstance(x.get(k),list): return x[k]
    raise ValueError("Structure JSON fixtures non reconnue")
def mid(m):
    for k in ("match_id","event_id","id","fixture_id","providerId"):
        if m.get(k) not in (None,""): return str(m[k]).strip()
    return ""
def season(m):
    for k in ("season","season_name","seasonName"):
        v=str(m.get(k,"")).strip()
        if v in SEASONS:return v
        if v=="2023":return "2023/24"
        if v=="2024":return "2024/25"
        if v=="2025":return "2025/26"
    return ""
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=35) as r:
        return r.read(),{k.lower():v for k,v in r.headers.items()},r.geturl()
def dump_jsonl(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",encoding="utf-8") as f:
        for x in rows:f.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n")
def dump_csv(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not rows:p.write_text("",encoding="utf-8");return
    keys=list(dict.fromkeys(k for x in rows for k in x))
    with p.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        for x in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in x.items()})

def normalize_lineup(payload, match, source_url, source_sha, observed):
    """Extraction prudente des structures de feuilles de match courantes."""
    rows=[]
    starter_keys=("starters","startingXI","starting_xi","startingPlayers","starting_players","titulares")
    bench_keys=("substitutes","substitutePlayers","substitute_players","bench","reserves","substitutesList")
    def player_row(obj, team, forced_status=None):
        if not isinstance(obj,dict):return
        p=obj.get("player") if isinstance(obj.get("player"),dict) else obj
        name=next((p.get(k) for k in ("displayName","display_name","player_name","name","fullName","shortName") if p.get(k)),None)
        pid=next((p.get(k) for k in ("playerId","player_id","id","providerId") if p.get(k) is not None),None)
        if not name and not pid:return
        starter=obj.get("is_starter",obj.get("isStarter",obj.get("starter")))
        status=forced_status or ("starter" if starter is True else "substitute" if starter is False else "NOT_CLASSIFIED")
        rows.append({"match_id":mid(match),"season":season(match),"club_id":team,
            "player_id":str(pid) if pid is not None else None,"player_name_raw":name,
            "status":status,"position":obj.get("position") or p.get("position"),
            "shirt_number":obj.get("shirt_number") or obj.get("shirtNumber") or p.get("shirtNumber"),
            "formation":None,"source_url":source_url,"source_hash_sha256":source_sha,
            "observed_at_utc":observed,"validation_status":"REQUIRES_SCHEMA_REVIEW"})
    def walk(node,team=None):
        if isinstance(node,list):
            for item in node:walk(item,team)
        elif isinstance(node,dict):
            team=node.get("teamId") or node.get("team_id") or node.get("club_id") or team
            for key in starter_keys:
                if isinstance(node.get(key),list):
                    for item in node[key]:player_row(item,team,"starter")
            for key in bench_keys:
                if isinstance(node.get(key),list):
                    for item in node[key]:player_row(item,team,"substitute")
            if any(k in node for k in ("is_starter","isStarter","starter")):
                player_row(node,team)
            for key,value in node.items():
                if isinstance(value,(dict,list)):walk(value,team)
    walk(payload)
    unique={}
    for row in rows:
        key=(row["match_id"],row["club_id"],row["player_id"],row["player_name_raw"],row["status"])
        unique[key]=row
    return list(unique.values())

def lineup_run(fixtures,template,out,delay,limit):
    selected=[m for m in fixtures if season(m) in SEASONS and mid(m)]
    if limit:selected=selected[:limit]
    raw=[];status=[];normalized_all=[]
    for i,m in enumerate(selected,1):
        ident=mid(m);url=template.format(match_id=urllib.parse.quote(ident,safe=""),
            season=urllib.parse.quote(season(m),safe=""),
            date=urllib.parse.quote(str(m.get("date") or m.get("matchDateUtc") or ""),safe=""))
        try:
            body,h,final=fetch(url);sha=digest(body)
            p=out/"raw"/"lineups"/(ident+".json");p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
            try:payload=json.loads(body.decode("utf-8-sig"));state="JSON_PARSED"
            except Exception:payload=None;state="NON_JSON_RESPONSE"
            observed=now()
            normalized=normalize_lineup(payload,m,final,sha,observed) if payload is not None else []
            raw.append({"match_id":ident,"season":season(m),"source_url":final,"source_hash_sha256":sha,
                "archive_path":str(p),"payload":payload,"data_state":"VALUE" if payload is not None else "INVALID",
                "http_date":h.get("date"),"http_last_modified":h.get("last-modified"),
                "source_available_at_utc":None,"observed_at_utc":observed,"validation_status":"NOT_CERTIFIED_H3",
                "review_note":"Date/Last-Modified HTTP ne prouve pas la première disponibilité."})
            status.append({"match_id":ident,"season":season(m),"status":state,"source_url":final,
                           "normalized_player_rows":len(normalized)})
            normalized_all.extend(normalized)
        except Exception as e:
            status.append({"match_id":ident,"season":season(m),"status":"FETCH_ERROR","source_url":url,
                           "error":type(e).__name__+": "+str(e)})
        print(f"[lineups] {i}/{len(selected)} {ident}: {status[-1]['status']}",flush=True)
        if delay and i<len(selected):time.sleep(delay)
    dump_jsonl(out/"compositions_sources_raw.jsonl",raw)
    dump_jsonl(out/"compositions_normalisees.jsonl",normalized_all)
    dump_csv(out/"compositions_normalisees.csv",normalized_all)
    dump_jsonl(out/"compositions_fetch_status.jsonl",status);dump_csv(out/"compositions_fetch_status.csv",status)

class VisibleText(HTMLParser):
    def __init__(self):super().__init__();self.parts=[];self.hidden=0
    def handle_starttag(self,t,a):
        if t in ("script","style","noscript"):self.hidden+=1
    def handle_endtag(self,t):
        if t in ("script","style","noscript") and self.hidden:self.hidden-=1
    def handle_data(self,d):
        if not self.hidden and d.strip():self.parts.append(d.strip())
def extract(body,ctype):
    if "pdf" in ctype.lower() or body[:4]==b"%PDF":
        try:
            from pypdf import PdfReader
            import io
            return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(body)).pages)
        except ImportError:raise RuntimeError("PDF : installer pypdf (pip install pypdf)")
    p=VisibleText();p.feed(body.decode("utf-8",errors="replace"));return html.unescape(" ".join(p.parts))
def absence_run(src_csv,roster_csv,out,delay,limit):
    with src_csv.open(newline="",encoding="utf-8-sig") as f:sources=list(csv.DictReader(f))
    with roster_csv.open(newline="",encoding="utf-8-sig") as f:roster=list(csv.DictReader(f))
    required={"player_id","player_name","club_id","season"}
    if roster and not required.issubset(roster[0]):raise ValueError("roster CSV requis: "+",".join(sorted(required)))
    raw=[];candidates=[];errors=[]
    for i,s in enumerate(sources[:limit] if limit else sources,1):
        url=s.get("url","").strip();typ=s.get("source_type","").strip()
        if typ not in ("club_medical","official_disciplinary"):
            errors.append({"url":url,"error":"source_type invalide"});continue
        try:
            body,h,final=fetch(url);sha=digest(body);txt=extract(body,h.get("content-type",""))
            p=out/"raw"/"absence_sources"/(sha+".bin");p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
            raw.append({"source_type":typ,"source_url":final,"source_hash_sha256":sha,"archive_path":str(p),
                "http_date":h.get("date"),"http_last_modified":h.get("last-modified"),"observed_at_utc":now(),
                "published_at_utc":None,"source_available_at_utc":None,"validation_status":"NOT_CERTIFIED_H3"})
            terms=SUSP if typ=="official_disciplinary" else INJURY
            for player in roster:
                if s.get("season") and player["season"]!=s["season"]:continue
                if s.get("club_id") and player["club_id"]!=s["club_id"]:continue
                name=player["player_name"].strip()
                if len(name)<5:continue
                hit=re.search(r"(?i)(?<!\w)"+re.escape(name)+r"(?!\w)",txt)
                if not hit:continue
                snippet=re.sub(r"\s+"," ",txt[max(0,hit.start()-220):min(len(txt),hit.end()+360)]).strip()
                if not terms.search(snippet):continue
                cat="return_or_availability_candidate" if RETURN.search(snippet) else ("suspension_candidate" if typ=="official_disciplinary" else "injury_candidate")
                candidates.append({"player_id":player["player_id"],"player_name_raw":name,"club_id":player["club_id"],
                    "season":player["season"],"absence_type":"suspension" if typ=="official_disciplinary" else "injury",
                    "candidate_category":cat,"source_type":typ,"source_url":final,"source_hash_sha256":sha,
                    "snippet_for_review":snippet,"valid_from_utc":None,"valid_to_utc":None,"published_at_utc":None,
                    "source_available_at_utc":None,"observed_at_utc":now(),"confidence":"UNREVIEWED_NAME_AND_KEYWORD_MATCH",
                    "data_state":"VALUE","validation_status":"REQUIRES_HUMAN_REVIEW","h3_status":"NOT_CERTIFIED_H3"})
        except Exception as e:errors.append({"url":url,"source_type":typ,"error":type(e).__name__+": "+str(e)})
        print(f"[absence] {i}/{len(sources)} candidates={len(candidates)}",flush=True)
        if delay and i<len(sources):time.sleep(delay)
    dump_jsonl(out/"indisponibilites_sources_raw.jsonl",raw)
    dump_jsonl(out/"indisponibilites_candidates.jsonl",candidates)
    dump_csv(out/"indisponibilites_candidates.csv",candidates)
    dump_jsonl(out/"collection_errors.jsonl",errors)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixtures",type=Path,required=True)
    p.add_argument("--lineup-url-template",default=os.getenv("KENNY_LINEUP_URL_TEMPLATE"),
        help="Endpoint public validé contenant {match_id}; variables {season} et {date} facultatives.")
    p.add_argument("--sources-csv",type=Path);p.add_argument("--roster-csv",type=Path)
    p.add_argument("--out",type=Path,default=Path("data/italie/collecte_historique/run"))
    p.add_argument("--delay",type=float,default=1.5);p.add_argument("--limit",type=int)
    a=p.parse_args();fixtures=load_rows(a.fixtures)
    ids={mid(m) for m in fixtures if season(m) in SEASONS and mid(m)}
    print(f"Matchs uniques valides: {len(ids)} / 1140 attendus")
    if len(ids)!=1140:print("ATTENTION: inventaire incomplet ou identifiants non reconnus.",file=sys.stderr)
    if a.lineup_url_template:lineup_run(fixtures,a.lineup_url_template,a.out,a.delay,a.limit)
    else:print("Compositions ignorées: aucun endpoint public de lineups validé n'est configuré.",file=sys.stderr)
    if a.sources_csv or a.roster_csv:
        if not(a.sources_csv and a.roster_csv):p.error("--sources-csv et --roster-csv sont requis ensemble")
        absence_run(a.sources_csv,a.roster_csv,a.out,a.delay,a.limit)
    else:print("Absences ignorées: fournir le registre de sources et le roster.",file=sys.stderr)
    print("Terminé. Aucune donnée H-3 certifiée; aucune écriture Neon ni entraînement KTE.")
if __name__=="__main__":raise SystemExit(main())
