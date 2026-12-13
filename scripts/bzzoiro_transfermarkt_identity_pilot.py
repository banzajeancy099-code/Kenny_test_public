#!/usr/bin/env python3
"""Strict, read-only Transfermarkt <-> Bzzoiro identity reconciliation pilot."""
import json, os, re, time, unicodedata
from urllib.parse import urlencode, urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://sports.bzzoiro.com/api/v2"
HOST = urlparse(BASE).netloc
PAUSE = 0.7
MAX_TRANSFER_PAGES = 50
CANDIDATES = [
    {"competition":"Greece Super League 1","season":"2024/25","tm_player_id":"222209","name":"Thomas Strakosha","date_of_birth":"1995-03-19","nationalities":["Albania","Greece"],"position":"Goalkeeper","club":"AEK Athens","tm_joined":"2024-07-08"},
    {"competition":"Greece Super League 1","season":"2024/25","tm_player_id":"929878","name":"Filip Sidklev","date_of_birth":"2005-03-12","nationalities":["Sweden"],"position":"Goalkeeper","club":"Aris Thessaloniki","tm_joined":"2024-08-10"},
    {"competition":"Greece Super League 1","season":"2024/25","tm_player_id":"707103","name":"Fotis Sgouris","date_of_birth":"2002-04-29","nationalities":["Greece"],"position":"Goalkeeper","club":"Asteras Aktor","tm_joined":"2020-09-16"},
    {"competition":"Greece Super League 1","season":"2024/25","tm_player_id":"402644","name":"Athanasios Pantos","date_of_birth":"1998-10-09","nationalities":["Greece"],"position":"Goalkeeper","club":"Athens Kallithea","tm_joined":"2020-07-31"},
    {"competition":"Italy Serie A","season":"2024/25","tm_player_id":"521964","name":"Malick Thiaw","date_of_birth":"2001-08-08","nationalities":["Germany","Finland"],"position":"Centre-Back","club":"AC Milan","tm_joined":"2022-08-29"},
    {"competition":"Italy Serie A","season":"2024/25","tm_player_id":"543666","name":"Stefano Turati","date_of_birth":"2001-09-05","nationalities":["Italy"],"position":"Goalkeeper","club":"AC Monza","tm_joined":"2024-08-23"},
    {"competition":"Italy Serie A","season":"2024/25","tm_player_id":"59377","name":"David de Gea","date_of_birth":"1990-11-07","nationalities":["Spain"],"position":"Goalkeeper","club":"ACF Fiorentina","tm_joined":"2024-08-09"},
    {"competition":"Italy Serie A","season":"2024/25","tm_player_id":"128969","name":"Mathew Ryan","date_of_birth":"1992-04-08","nationalities":["Australia","Scotland"],"position":"Goalkeeper","club":"AS Roma","tm_joined":"2024-07-17"},
    {"competition":"Japan J1 League","season":"2024/25","tm_player_id":"844080","name":"Ryuga Tashiro","date_of_birth":"1998-08-27","nationalities":["Japan"],"position":"Goalkeeper","club":"Albirex Niigata","tm_joined":"2025-01-20"},
    {"competition":"Japan J1 League","season":"2024/25","tm_player_id":"653097","name":"Yuma Obata","date_of_birth":"2001-11-07","nationalities":["Japan"],"position":"Goalkeeper","club":"Avispa Fukuoka","tm_joined":"2025-01-20"},
    {"competition":"Japan J1 League","season":"2024/25","tm_player_id":"505640","name":"Koki Fukui","date_of_birth":"1995-11-04","nationalities":["Japan"],"position":"Goalkeeper","club":"Cerezo Osaka","tm_joined":"2025-01-20"},
    {"competition":"Japan J1 League","season":"2024/25","tm_player_id":"183292","name":"Svend Brodersen","date_of_birth":"1997-03-22","nationalities":["Germany","Poland"],"position":"Goalkeeper","club":"Fagiano Okayama","tm_joined":"2024-01-08"},
    {"competition":"Türkiye 1. Lig","season":"2024/25","tm_player_id":"727077","name":"Jankat Yılmaz","date_of_birth":"2004-08-16","nationalities":["Türkiye"],"position":"Goalkeeper","club":"Adanaspor","tm_joined":"2024-07-29"},
    {"competition":"Türkiye 1. Lig","season":"2024/25","tm_player_id":"458173","name":"Nurullah Aslan","date_of_birth":"1997-07-05","nationalities":["Türkiye"],"position":"Goalkeeper","club":"Amed SK","tm_joined":"2024-07-30"},
    {"competition":"Türkiye 1. Lig","season":"2024/25","tm_player_id":"85389","name":"Metin Uçar","date_of_birth":"1991-04-07","nationalities":["Türkiye"],"position":"Goalkeeper","club":"Ankara Keciörengücü","tm_joined":"2022-01-12"},
    {"competition":"Türkiye 1. Lig","season":"2024/25","tm_player_id":"576566","name":"Zafer Görgen","date_of_birth":"2000-06-21","nationalities":["Türkiye"],"position":"Goalkeeper","club":"Bandirma Spor","tm_joined":"2024-02-02"},
]

def norm(v):
    s=unicodedata.normalize("NFKD",str(v or ""))
    s="".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+"," ",s).strip()

ALIASES={"turkiye":"turkey","turkish":"turkey","italian":"italy","french":"france","japanese":"japan"}
def natset(values):
    out=set()
    for v in values or []:
        n=norm(v)
        out.add(ALIASES.get(n,n))
    return out

def family(v):
    n=norm(v)
    # Bzzoiro profile API uses compact position codes (G/D/M/F).
    compact={"g":"GK","d":"DEF","m":"MID","f":"FWD"}
    if n in compact: return compact[n]
    if any(x in n for x in ["goalkeeper","keeper"]): return "GK"
    if any(x in n for x in ["back","defender","defence","defense","sweeper"]): return "DEF"
    if any(x in n for x in ["midfielder","midfield"]): return "MID"
    if any(x in n for x in ["forward","striker","winger","attacker"]): return "FWD"
    return "UNKNOWN"

def api(path, params=None):
    key=os.getenv("BZZOIRO_API_KEY","").strip()
    if not key: raise RuntimeError("missing_BZZOIRO_API_KEY")
    if str(path).startswith("https://"):
        parsed=urlparse(path)
        if parsed.netloc!=HOST or not parsed.path.startswith("/api/v2/"):
            raise RuntimeError("pagination_url_outside_bzzoiro_api")
        url=path
    else:
        url=f"{BASE}/{str(path).lstrip('/')}"
        if params: url += "?"+urlencode(params)
    req=Request(url,headers={"Authorization":f"Token {key}","Accept":"application/json","User-Agent":"Kenny-Identity-Reconciliation-Pilot/1.0"})
    try:
        with urlopen(req,timeout=20) as r:
            d=json.loads(r.read().decode("utf-8"))
            if not isinstance(d,dict): raise RuntimeError("unexpected_json_type")
            return d
    except HTTPError as e: raise RuntimeError(f"http_{e.code}") from None
    except (URLError,TimeoutError,json.JSONDecodeError) as e: raise RuntimeError(f"request_failed:{type(e).__name__}") from None

def unwrap(d):
    if isinstance(d.get("data"),dict): return d["data"]
    return d

def transfer_list(payload):
    for key in ("transfers","results","data"):
        value=payload.get(key)
        if isinstance(value,list):
            return [x for x in value if isinstance(x,dict)]
        if isinstance(value,dict):
            for nested in ("transfers","results"):
                if isinstance(value.get(nested),list):
                    return [x for x in value[nested] if isinstance(x,dict)]
    return []

def collect_all_transfers(first):
    rows=transfer_list(first)
    next_url=first.get("next")
    seen=set()
    pages=1
    while next_url and pages<MAX_TRANSFER_PAGES:
        if next_url in seen:
            raise RuntimeError("transfer_pagination_loop")
        seen.add(next_url)
        time.sleep(PAUSE)
        payload=api(urljoin(BASE+"/",next_url))
        rows.extend(transfer_list(payload))
        pages+=1
        next_url=payload.get("next")
    return rows, pages, not bool(next_url)

def main():
    report={"read_only":True,"database_writes":False,"training":False,"odds":False,
            "matching_policy":"Exact normalized name + exact DOB + nationality overlap + compatible position; otherwise manual review.",
            "results":[],"transfer_type_code_counts":{}}
    for tm in CANDIDATES:
        row={"competition":tm["competition"],"season":tm["season"],"tm_player_id":tm["tm_player_id"],"tm_name":tm["name"],"tm_club":tm["club"],"tm_joined":tm["tm_joined"]}
        try:
            search=api("players/",{"name":tm["name"]})
            hits=search.get("results") or search.get("players") or []
            if not hits and isinstance(search.get("data"),dict):
                hits=search["data"].get("results") or search["data"].get("players") or []
            exact=[p for p in hits if norm(p.get("name") or p.get("full_name"))==norm(tm["name"])]
            row["search_result_count"]=len(hits)
            row["exact_name_candidates"]=len(exact)
            if len(exact)!=1:
                row["decision"]="MANUAL_REVIEW"
                row["reason"]="no_exact_candidate" if not exact else "multiple_exact_name_candidates"
                report["results"].append(row); time.sleep(PAUSE); continue
            p=exact[0]
            pid=p.get("id") or p.get("player_id")
            if not pid:
                row["decision"]="MANUAL_REVIEW"; row["reason"]="bzzoiro_player_id_missing"
                report["results"].append(row); time.sleep(PAUSE); continue
            row["bzzoiro_player_id"]=pid
            time.sleep(PAUSE)
            profile=unwrap(api(f"players/{pid}/"))
            bname=profile.get("name") or profile.get("full_name") or p.get("name")
            bdob=str(profile.get("date_of_birth") or "")
            bnat=profile.get("nationality")
            if isinstance(bnat,str): bnat=[bnat]
            elif not isinstance(bnat,list): bnat=[]
            bpos=profile.get("position") or profile.get("specific_position") or ""
            bteam=profile.get("current_team") or profile.get("team") or ""
            if isinstance(bteam,dict): bteam=bteam.get("name") or ""
            name_ok=norm(bname)==norm(tm["name"])
            dob_ok=bool(bdob) and bdob==tm["date_of_birth"]
            nat_ok=bool(natset(tm["nationalities"]) & natset(bnat))
            tf,bf=family(tm["position"]),family(bpos)
            pos_ok=(tf!="UNKNOWN" and bf!="UNKNOWN" and tf==bf)
            row["checks"]={"exact_name":name_ok,"exact_date_of_birth":dob_ok,
                           "nationality_overlap":nat_ok,"compatible_position":pos_ok,
                           "tm_position_family":tf,"bzzoiro_position_family":bf}
            # The only requested mercato output is the arrival date at the
            # Transfermarkt club. Keep uncertain/placeholder dates NULL.
            if name_ok and dob_ok and nat_ok and pos_ok:
                time.sleep(PAUSE)
                transfer_payload=api(f"players/{pid}/transfers/")
                transfer_rows, transfer_pages, transfer_complete=collect_all_transfers(transfer_payload)
                row["transfer_pages_read"]=transfer_pages
                row["transfer_history_complete"]=transfer_complete
                club_aliases={
                    "Olympiacos Piraeus":["Olympiacos Piraeus","Olympiacos FC"],
                    "AC Milan":["AC Milan"],
                    "Vissel Kobe":["Vissel Kobe"],
                    "Erzurumspor FK":["Erzurumspor FK"],
                    "AEK Athens":["AEK Athens"],
                    "Albirex Niigata":["Albirex Niigata"],
                    "Adanaspor":["Adanaspor"],
                }.get(tm["club"],[tm["club"]])
                target_names={norm(x) for x in club_aliases}
                arrivals=[]
                diagnostic_rows=[]
                if isinstance(transfer_rows,list):
                    for tr in transfer_rows:
                        if not isinstance(tr,dict): continue
                        to_name=tr.get("to_team_name") or ""
                        date=str(tr.get("transfer_date") or "")[:10]
                        raw_type=tr.get("transfer_type")
                        type_key=str(raw_type) if raw_type is not None else "MISSING"
                        report["transfer_type_code_counts"][type_key]=report["transfer_type_code_counts"].get(type_key,0)+1
                        if tm["name"] in ("Stefano Turati","David de Gea","Nurullah Aslan","Metin Uçar"):
                            diagnostic_rows.append({"date":date or None,"to_team_id":tr.get("to_team_id"),"to_team_name":to_name,"transfer_type_code":raw_type})
                        if norm(to_name) in target_names and re.fullmatch(r"\d{4}-\d{2}-\d{2}",date):
                            arrivals.append({"date":date,"to_team_id":tr.get("to_team_id"),"to_team_name":to_name})
                dates=sorted({x["date"] for x in arrivals})
                reference_date=tm["tm_joined"]
                matching_reference=[x for x in arrivals if x["date"]==reference_date and not x["date"].endswith("-01")]
                if diagnostic_rows:
                    row["arrival_audit_rows"] = diagnostic_rows
                row["arrival_date"] = None
                row["arrival_date_match_count"]=len(dates)
                row["arrival_date_evidence"]=[x for x in arrivals if x["date"]==reference_date]
                row["transfermarkt_joined_date"]=reference_date
                row["arrival_date_matches_transfermarkt"]=bool(matching_reference)
                if not transfer_complete:
                    row["arrival_date_status"]="NULL_transfer_history_incomplete"
                elif len(matching_reference)==1:
                    row["arrival_date"]=reference_date
                    row["arrival_date_status"]="cross_source_date_match_candidate"
                elif len(matching_reference)>1:
                    row["arrival_date_status"]="NULL_duplicate_records_for_reference_date_need_review"
                elif len(dates)==1 and dates[0].endswith("-01"):
                    row["arrival_date_status"]="NULL_suspected_first_day_placeholder"
                elif len(dates)>1:
                    row["arrival_date_status"]="NULL_multiple_dates_no_reference_match"
                else:
                    row["arrival_date_status"]="NULL_no_matching_club_transfer_found"
            if name_ok and dob_ok and nat_ok and pos_ok:
                row["decision"]="AUTO_MATCH_STRONG"
                row["reason"]="all_identity_checks_passed"
            else:
                row["decision"]="MANUAL_REVIEW"
                failed=[k for k,v in row["checks"].items() if k in ("exact_name","exact_date_of_birth","nationality_overlap","compatible_position") and not v]
                row["reason"]="failed_or_missing_identity_checks:"+",".join(failed)
        except RuntimeError as e:
            row["decision"]="UNVERIFIED"; row["reason"]=str(e)
        report["results"].append(row)
        time.sleep(PAUSE)
    report["summary"]={"players_tested":len(report["results"]),
        "strong_identity_matches":sum(x["decision"]=="AUTO_MATCH_STRONG" for x in report["results"]),
        "manual_review":sum(x["decision"]=="MANUAL_REVIEW" for x in report["results"]),
        "unverified":sum(x["decision"]=="UNVERIFIED" for x in report["results"]),
        "arrival_dates_cross_source_matched":sum(bool(x.get("arrival_date")) for x in report["results"]),
        "arrival_dates_null":sum(not x.get("arrival_date") for x in report["results"])}
    report["by_competition"]={}
    for competition in sorted({x["competition"] for x in report["results"]}):
        subset=[x for x in report["results"] if x["competition"]==competition]
        report["by_competition"][competition]={"tested":len(subset),
            "strong_identity_matches":sum(x["decision"]=="AUTO_MATCH_STRONG" for x in subset),
            "manual_review":sum(x["decision"]=="MANUAL_REVIEW" for x in subset),
            "arrival_dates_cross_source_matched":sum(bool(x.get("arrival_date")) for x in subset),
            "arrival_dates_null":sum(not x.get("arrival_date") for x in subset)}
    report["transfer_type_interpretation"]="raw codes only; no semantic mapping assumed"
    report["overall_status"]="identity_pilot_completed"
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report["summary"]["unverified"]==0 else 1

if __name__=="__main__": raise SystemExit(main())
