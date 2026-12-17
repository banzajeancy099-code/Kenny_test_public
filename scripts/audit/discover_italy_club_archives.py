#!/usr/bin/env python3
"""Discover public sitemap URLs on official-club domain candidates; read-only."""
import csv, re, time, urllib.request, urllib.error, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path("data/italie")
INPUT=ROOT/"REGISTRE_CANDIDATS_DOMAINES_CLUBS_ITALIE.csv"
OUTPUT=ROOT/"DISCOVERY_URLS_ARCHIVES_CLUBS_ITALIE.csv"
REPORT=ROOT/"DISCOVERY_ARCHIVES_CLUBS_ITALIE_RAPPORT.md"
KEYWORDS=("squad","roster","team","prima-squadra","prima_squadra","archive","archivio","transfer","calciomercato","mercato","news","player","giocatori","rosa","2023","2024","2025","2026")
UA="KennyFootballArchiveDiscovery/1.0 (read-only; contact: repository audit)"
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":UA})
 with urllib.request.urlopen(req,timeout=20) as r:
  if r.status != 200: raise RuntimeError(f"HTTP_{r.status}")
  return r.read()
def locs(data):
 try:
  root=ET.fromstring(data)
  return [x.text.strip() for x in root.iter() if x.tag.endswith("}loc") and x.text]
 except ET.ParseError: return []
def sitemap_candidates(domain):
 base=f"https://{domain}"
 found=[]
 robots=f"{base}/robots.txt"
 try:
  body=fetch(robots).decode("utf-8","replace")
  for line in body.splitlines():
   m=re.match(r"(?i)\s*sitemap:\s*(\S+)",line)
   if m: found.append(m.group(1))
 except Exception: pass
 found += [f"{base}/sitemap.xml",f"{base}/sitemap_index.xml"]
 return list(dict.fromkeys(found))
def main():
 with INPUT.open(encoding="utf-8-sig",newline="") as f: targets=list(csv.DictReader(f))
 domains=list(dict.fromkeys(r["official_domain_candidate"] for r in targets))
 out=[]; host_summary=[]
 for domain in domains:
  queue=sitemap_candidates(domain); seen=set(); sitemap_ok=0; page_urls=set(); errors=[]
  while queue and len(seen)<12:
   sm=queue.pop(0)
   if sm in seen: continue
   seen.add(sm)
   try:
    values=locs(fetch(sm)); sitemap_ok+=1
    for value in values:
     if value.endswith(".xml") and len(seen)+len(queue)<12 and (urlparse(value).hostname or "").lower() == domain or (urlparse(value).hostname or "").lower().endswith("." + domain):
      queue.append(value)
     elif (urlparse(value).hostname or "").lower() == domain or (urlparse(value).hostname or "").lower().endswith("." + domain):
      page_urls.add(value)
   except Exception as e: errors.append(f"{sm}: {type(e).__name__}")
   time.sleep(0.15)
  relevant=sorted(u for u in page_urls if any(k in u.lower() for k in KEYWORDS))
  for url in relevant:
   out.append({"domain":domain,"url":url,"url_keyword_match":"true","source_type":"OFFICIAL_DOMAIN_SITEMAP_URL_CANDIDATE","verified_content":"false"})
  host_summary.append({"domain":domain,"sitemaps_checked":len(seen),"sitemaps_read":sitemap_ok,"urls_seen":len(page_urls),"candidate_urls":len(relevant),"status":"SITEMAP_READ" if sitemap_ok else "NO_SITEMAP_READ","errors":";".join(errors[:4])})
 with OUTPUT.open("w",encoding="utf-8",newline="") as f:
  fields=["domain","url","url_keyword_match","source_type","verified_content"]
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(out)
 with (ROOT/"DISCOVERY_DOMAINES_CLUBS_ITALIE.csv").open("w",encoding="utf-8",newline="") as f:
  fields=list(host_summary[0]) if host_summary else ["domain"]
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(host_summary)
 lines=["# Découverte des archives officielles des clubs — Italie","",
 "Collecte en lecture seule des fichiers robots.txt et sitemaps sur les domaines candidats du registre. Les URL extraites sont des candidates à vérifier ; leur présence dans un sitemap ne prouve ni le contenu, ni l'affiliation historique, ni une date de transfert.","",
 f"- Domaines candidats inspectés : {len(domains)}.",
 f"- URL candidates extraites : {len(out)}.",
 f"- Domaines avec au moins un sitemap lisible : {sum(x['sitemaps_read']>0 for x in host_summary)}.",
 "- Les erreurs réseau et domaines sans sitemap restent explicitement visibles dans le registre.",
 "- Aucun contenu de page n'est interprété comme preuve de transfert dans cette phase.",
 "- Aucun appel API payant, aucun Bzzoiro, aucune écriture Neon, aucun entraînement, aucun déploiement.",
 "- Fichiers : DISCOVERY_URLS_ARCHIVES_CLUBS_ITALIE.csv et DISCOVERY_DOMAINES_CLUBS_ITALIE.csv."]
 REPORT.write_text("\n".join(lines)+"\n",encoding="utf-8")
 print("\n".join(lines))
if __name__=="__main__": main()
