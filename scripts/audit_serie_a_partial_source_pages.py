#!/usr/bin/env python3
"""Audit the 137 Serie A 2023/24 partial rows against their mapped source pages.
This is evidence collection only: it never certifies identity/date or releases rows to training.
"""
import csv, json, re, sys, time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser
from datetime import date

SOURCE_MAP = Path("data/research/serie_a_2023_24_partial_sources.json")
INPUT = Path("input-artifact")
OUT = Path("reports")
PLAYER_KEYS = ("transfermarkt_player_name", "player_name")
DIRECTION_KEYS = ("movement_direction", "direction")
CLUB_KEYS = ("transfermarkt_club", "club")
OTHER_KEYS = ("other_club", "counterparty")

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.meta={}; self.in_title=False
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag.lower()=="meta":
            k=(a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if k and a.get("content"): self.meta[k]=a["content"]
        if tag.lower()=="title": self.in_title=True
    def handle_endtag(self, tag):
        if tag.lower()=="title": self.in_title=False
    def handle_data(self, data):
        if data.strip(): self.parts.append(data.strip())

def norm(s):
    return re.sub(r"[^a-z0-9]+"," ",(s or "").lower()).strip()

def first(row, keys):
    for k in keys:
        if row.get(k): return row[k]
    return ""

def load_rows():
    candidates=list(INPUT.rglob("*.csv"))
    if not candidates: raise SystemExit("Original audit CSV not found in downloaded artifact")
    for p in candidates:
        with p.open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        if rows and any("bzzoiro_audit_status" in r for r in rows): return rows
    raise SystemExit("No original audit CSV with bzzoiro_audit_status found")

def page_fetch(url):
    req=Request(url,headers={"User-Agent":"KennyResearchAudit/1.0 (+read-only; contact repository maintainer)"})
    try:
        with urlopen(req,timeout=18) as r:
            raw=r.read(2_000_000)
            charset=r.headers.get_content_charset() or "utf-8"
            html=raw.decode(charset,errors="replace")
            p=PageParser(); p.feed(html)
            text=" ".join(p.parts)
            meta=p.meta
            published=next((meta[k] for k in (
                "article:published_time","datepublished","date","pubdate",
                "parsely-pub-date","og:updated_time") if meta.get(k)), "")
            return {"http_status":r.status,"final_url":r.geturl(),"title":next((x for x in p.parts[:3]),""),
                    "published_at":published,"page_text":text[:120000],"error":""}
    except HTTPError as e: return {"http_status":e.code,"final_url":url,"title":"","published_at":"","page_text":"","error":"HTTP_ERROR"}
    except (URLError,TimeoutError,ValueError) as e: return {"http_status":0,"final_url":url,"title":"","published_at":"","page_text":"","error":type(e).__name__}

def parse_date(s):
    if not s: return ""
    m=re.search(r"(20\\d{2})[-/](\\d{1,2})[-/](\\d{1,2})",s)
    if not m: return ""
    try: return date(int(m.group(1)),int(m.group(2)),int(m.group(3))).isoformat()
    except ValueError: return ""

def movement_type(note, source, direction):
    n=(note+" "+source).lower()
    if any(x in n for x in ("academy","primavera","youth","under-20","under 20","first-team debut","internal progression","promoted")): return "INTERNAL_PROMOTION"
    if any(x in n for x in ("renewal","renewed","re-sign","resigned","returned and signed","new contract")): return "RENEWAL_OR_RESIGNING"
    if any(x in n for x in ("return from","returned from","return after","back from","loan return","returned after loan")): return "LOAN_RETURN"
    if any(x in n for x in ("early termination","loan ended early","terminated the loan","termination of")): return "LOAN_TERMINATION"
    if "loan" in n or "prestito" in n or "temporarily" in n: return "LOAN"
    if any(x in n for x in ("permanent","permanently","transfer to","acquisition","signing","joins")): return "PERMANENT_TRANSFER"
    return "UNRESOLVED"

def main():
    sources=json.loads(SOURCE_MAP.read_text(encoding="utf-8"))
    rows=[r for r in load_rows() if r.get("bzzoiro_audit_status")=="PARTIAL"]
    if len(rows)!=137: raise SystemExit(f"Expected 137 PARTIAL rows; found {len(rows)}")
    out=[]; cache={}
    for i,r in enumerate(rows,1):
        player=first(r,PLAYER_KEYS); direction=first(r,DIRECTION_KEYS)
        club=first(r,CLUB_KEYS); other=first(r,OTHER_KEYS)
        key="|".join([player,direction,club,other])
        ev=sources.get(key)
        item={**r,"research_row_number":i,"movement_type_candidate":"UNRESOLVED",
              "previous_club_candidate":"","destination_club_candidate":"",
              "source_http_status":"","source_final_url":"","source_page_title":"",
              "source_page_published_at":"","source_page_date":"","source_page_mentions_player":"NOT_CHECKED",
              "source_page_mentions_club":"NOT_CHECKED","source_domain":"","primary_source_candidate":"NO",
              "date_evidence_status":"NOT_VERIFIED","identity_evidence_status":"NOT_VERIFIED",
              "review_decision":"QUARANTINE","quarantine_reason":"No usable source evidence"}
        if not ev:
            item["external_research_status"]="NO_SOURCE_MAPPING"; out.append(item); continue
        src_date,src_name,url,note=ev
        item.update({"external_research_status":"SOURCE_MAPPED",
          "external_source_date":src_date,"external_source_name":src_name,
          "external_source_url":url,"external_source_note":note})
        item["movement_type_candidate"]=movement_type(note,src_name,direction)
        host=urlparse(url).netloc.lower()
        item["source_domain"]=host
        # The map's row orientation is retained separately; do not infer a corrected club direction.
        if direction.lower()=="arrival":
            item["destination_club_candidate"]=club
            item["previous_club_candidate"]=other
        elif direction.lower()=="departure":
            item["previous_club_candidate"]=club
            item["destination_club_candidate"]=other
        if url not in cache: cache[url]=page_fetch(url); time.sleep(0.25)
        page=cache[url]
        item.update({"source_http_status":page["http_status"],"source_final_url":page["final_url"],
          "source_page_title":page["title"],"source_page_published_at":page["published_at"],
          "source_page_date":parse_date(page["published_at"])})
        body=norm(page["title"]+" "+page["page_text"])
        pnorm=norm(player); cnorm=norm(other); clnorm=norm(club)
        item["source_page_mentions_player"]="YES" if pnorm and pnorm in body else "NO"
        item["source_page_mentions_club"]="YES" if ((cnorm and cnorm in body) or (clnorm and clnorm in body)) else "NO"
        source_label=src_name.lower()
        secondary=any(x in source_label for x in ("ansa","repubblica","profile","historical","secondary","reported by","reproduced","roundup","akfc"))
        official_hint=("official" in source_label or "figc" in source_label or "federation" in source_label)
        item["primary_source_candidate"]="YES" if official_hint and not secondary else "NO"
        page_ok=page["http_status"]==200 and item["source_page_mentions_player"]=="YES"
        date_ok=bool(item["source_page_date"]) and item["source_page_date"]==parse_date(src_date)
        club_ok=item["source_page_mentions_club"]=="YES"
        item["date_evidence_status"]="PAGE_DATE_MATCHES_MAP" if date_ok else ("PAGE_DATE_FOUND_BUT_DIFFERS" if item["source_page_date"] else "NO_MACHINE_READABLE_PUBLICATION_DATE")
        item["identity_evidence_status"]="PLAYER_AND_CLUB_TEXT_MATCH" if page_ok and club_ok else "NOT_VERIFIED"
        if item["primary_source_candidate"]=="YES" and page_ok and club_ok and date_ok and item["movement_type_candidate"]!="UNRESOLVED":
            item["review_decision"]="MANUAL_CONFIRMATION_REQUIRED"
            item["quarantine_reason"]="Automated page checks passed; human review still required for movement direction and legal form"
        else:
            item["quarantine_reason"]="Primary source/date/player/club evidence incomplete or conflicting"
        out.append(item)
        print(f"[{i}/137] {player}: {item['review_decision']}",flush=True)
    OUT.mkdir(exist_ok=True)
    fields=list(dict.fromkeys(k for x in out for k in x))
    with (OUT/"serie_a_2023_24_partial_137_source_page_audit.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(out)
    from collections import Counter
    summary={
      "input_partial_rows":len(out),
      "source_urls_checked":len(cache),
      "http_200_rows":sum(x["source_http_status"]==200 for x in out),
      "primary_source_candidates":sum(x["primary_source_candidate"]=="YES" for x in out),
      "page_player_and_club_text_matches":sum(x["identity_evidence_status"]=="PLAYER_AND_CLUB_TEXT_MATCH" for x in out),
      "publication_date_matches_map":sum(x["date_evidence_status"]=="PAGE_DATE_MATCHES_MAP" for x in out),
      "movement_type_candidate_counts":dict(Counter(x["movement_type_candidate"] for x in out)),
      "review_decision_counts":dict(Counter(x["review_decision"] for x in out)),
      "quarantined_rows":sum(x["review_decision"]=="QUARANTINE" for x in out),
      "certified_dates":0,"certified_identities":0,"training_eligible_rows":0,
      "neon_writes":False,"bzzoiro_calls":False,"odds":False,
      "status":"READ_ONLY_SOURCE_PAGE_AUDIT_HUMAN_REVIEW_AND_QUARANTINE_REQUIRED"}
    (OUT/"serie_a_2023_24_partial_137_source_page_audit_summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
