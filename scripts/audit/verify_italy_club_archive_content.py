#!/usr/bin/env python3
"""Read-only HTTP content validation for a deterministic sample of club sitemap URLs."""
import csv, hashlib, html, json, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT=Path("data/italie")
INPUT=ROOT/"DISCOVERY_URLS_ARCHIVES_CLUBS_ITALIE.csv"
OUTPUT=ROOT/"VERIFICATION_CONTENU_URLS_CLUBS_ITALIE.csv"
REPORT=ROOT/"VERIFICATION_CONTENU_URLS_CLUBS_ITALIE_RAPPORT.md"
MAX_PER_DOMAIN=250
MAX_BYTES=1_000_000
TIMEOUT=18
UA="KennyFootballArchiveContentAudit/1.0 (read-only; public page metadata only)"
ARCHIVE=re.compile(r"roster|squad|team|prima.?squadra|rosa|giocatori|player|archive|archivio|transfer|calciomercato|mercato",re.I)
DATE_META=("article:published_time","datepublished","date","pubdate","article:modified_time")
def clean(s):
 return re.sub(r"\\s+"," ",html.unescape(s or "")).strip()[:1200]
def sample_rows(rows):
 by={}
 for row in rows: by.setdefault(row["domain"],[]).append(row)
 chosen=[]
 for domain,items in sorted(by.items()):
  # Prefer paths that explicitly resemble roster/player/transfer/archive pages.
  priority=[r for r in items if ARCHIVE.search(urlparse(r["url"]).path)]
  other=[r for r in items if r not in priority]
  priority=sorted(priority,key=lambda r:hashlib.sha256(r["url"].encode()).hexdigest())
  other=sorted(other,key=lambda r:hashlib.sha256(r["url"].encode()).hexdigest())
  selected=(priority+other)[:MAX_PER_DOMAIN]
  for r in selected: chosen.append(r)
 return chosen
def fetch(row):
 url=row["url"]; host=urlparse(url).hostname or ""
 try:
  req=Request(url,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml"})
  with urlopen(req,timeout=TIMEOUT) as resp:
   status=resp.status; final=resp.geturl(); ctype=resp.headers.get("Content-Type","")
   data=resp.read(MAX_BYTES+1)
  truncated=len(data)>MAX_BYTES; data=data[:MAX_BYTES]
  if "html" not in ctype.lower():
   return result(row,status,final,ctype,"NON_HTML", "", "", "", "", truncated)
  text=data.decode("utf-8","replace")
  title=clean((re.search(r"<title[^>]*>(.*?)</title>",text,re.I|re.S) or [None,""])[1])
  h1=clean((re.search(r"<h1[^>]*>(.*?)</h1>",text,re.I|re.S) or [None,""])[1])
  desc=""
  m=re.search(r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\']([^"\']*)',text,re.I)
  if m: desc=clean(m.group(1))
  canonical=""
  m=re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)',text,re.I)
  if m: canonical=html.unescape(m.group(1))[:1000]
  dates=[]
  for key in DATE_META:
   for m in re.finditer(r'<meta[^>]+(?:name|property)=["\']'+re.escape(key)+r'["\'][^>]+content=["\']([^"\']+)',text,re.I):
    dates.append(key+"="+m.group(1)[:80])
  # Classification is a triage label based on visible URL/title/H1/description, not proof.
  hay=" ".join((url,title,h1,desc))
  if re.search(r"404|not found|pagina non trovata|page not found",hay,re.I): category="ERROR_PAGE_SUSPECTED"
  elif re.search(r"roster|squad|prima squadra|first team|rosa|giocatori|players",hay,re.I): category="ROSTER_PAGE_CANDIDATE"
  elif re.search(r"transfer|calciomercato|mercato|signs|signed|joins|arrives|departure|leaves|acquisto|cessione",hay,re.I): category="TRANSFER_NEWS_CANDIDATE"
  elif re.search(r"archive|archivio|2023.?24|2024.?25|2025.?26",hay,re.I): category="SEASON_ARCHIVE_CANDIDATE"
  elif re.search(r"news|notizie|comunicato",hay,re.I): category="GENERAL_NEWS"
  else: category="OTHER_HTML"
  return result(row,status,final,ctype,category,title,h1,desc,canonical,truncated,";".join(dates))
 except HTTPError as e:
  return result(row,e.code,e.geturl(),e.headers.get("Content-Type",""),"HTTP_ERROR","","","","",False,str(e.reason)[:200])
 except Exception as e:
  return result(row,"",url,"","FETCH_ERROR","","","","",False,type(e).__name__+":"+str(e)[:180])
def result(row,status,final,ctype,category,title,h1,desc,canonical,truncated,dates=""):
 return {"domain":row["domain"],"url":row["url"],"http_status":status,"final_url":final,"content_type":ctype,
 "content_category":category,"page_title":title,"h1":h1,"meta_description":desc,"canonical_url":canonical,
 "date_metadata":dates,"body_truncated":str(bool(truncated)).lower(),"content_verified":"false"}
def main():
 with INPUT.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 selected=sample_rows(rows)
 results=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(fetch,r) for r in selected]
  for future in as_completed(futures): results.append(future.result())
 results.sort(key=lambda r:(r["domain"],r["url"]))
 fields=list(results[0]) if results else ["domain","url"]
 with OUTPUT.open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(results)
 by={}
 for r in results: by.setdefault(r["domain"],[]).append(r)
 lines=["# Vérification du contenu réel des URL candidates — Italie","",
 "Contrôle HTTP/HTML en lecture seule sur un échantillon déterministe stratifié par domaine. Les libellés de catégorie sont des aides de triage fondées sur URL/titre/H1/description ; ils ne certifient ni affiliation, ni transfert, ni disponibilité H-3.","",
 f"- URL candidates dans le registre source : {len(rows)}.",
 f"- Domaines effectivement représentés : {len(by)}.",
 f"- Pages testées : {len(results)} (plafond {MAX_PER_DOMAIN} par domaine).",
 f"- Méthode : GET HTML, réponse limitée à {MAX_BYTES} octets/page, timeout {TIMEOUT}s, 4 requêtes concurrentes maximum.",
 "- Aucun formulaire soumis, aucune connexion, aucun téléchargement de document, aucune écriture de données source.",
 "- Les statuts 403/429/5xx et erreurs réseau sont conservés ; aucun contournement ni rotation de proxy.",
 "", "## Résultats par domaine","",
 "| Domaine | Testées | HTTP 2xx | 403 | 404 | 429 | Erreurs/fetch | Roster | Transferts | News générales | Autres |",
 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for d,items in sorted(by.items()):
  count=lambda fn:sum(1 for x in items if fn(x))
  lines.append("| "+d+" | "+str(len(items))+" | "+str(count(lambda x:str(x["http_status"]).startswith("2")))+" | "+str(count(lambda x:x["http_status"]==403))+" | "+str(count(lambda x:x["http_status"]==404))+" | "+str(count(lambda x:x["http_status"]==429))+" | "+str(count(lambda x:x["content_category"]=="FETCH_ERROR"))+" | "+str(count(lambda x:x["content_category"]=="ROSTER_PAGE_CANDIDATE"))+" | "+str(count(lambda x:x["content_category"]=="TRANSFER_NEWS_CANDIDATE"))+" | "+str(count(lambda x:x["content_category"]=="GENERAL_NEWS"))+" | "+str(count(lambda x:x["content_category"]=="OTHER_HTML"))+" |")
 lines += ["","## Interprétation","",
 "Un HTTP 2xx confirme seulement qu'une réponse a été obtenue. Une page classée ROSTER_PAGE_CANDIDATE ou TRANSFER_NEWS_CANDIDATE reste à examiner sémantiquement ; les dates extraites des métadonnées ne sont pas réputées effectives sans vérification de leur sens.",
 "L'échantillon ne permet pas de conclure sur les URL non testées ni sur les clubs absents du registre URL initial. Aucun statut H-3 n'est attribué.",
 "","- Fichier détaillé : VERIFICATION_CONTENU_URLS_CLUBS_ITALIE.csv."]
 REPORT.write_text("\n".join(lines)+"\n",encoding="utf-8")
 print("\n".join(lines))
if __name__=="__main__": main()
