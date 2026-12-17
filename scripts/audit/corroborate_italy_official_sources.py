#!/usr/bin/env python3
"""Read-only corroboration of Italy roster snapshots against public FIGC/Inter sources.
FIGC mandate dates are never relabelled as effective transfer dates.
"""
import csv, io, re, unicodedata, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from pypdf import PdfReader
from bs4 import BeautifulSoup

ROOT=Path("data/italie")
ROOT.mkdir(parents=True, exist_ok=True)
PDFS={
 "2023":"https://www.figc.it/media/229562/serie-a-transazioni-2023.pdf",
 "2024":"https://www.figc.it/media/264852/serie-a-transazioni-2024.pdf",
 "2025":"https://files.figc.it/view/acePublic/alias/contentid/1q5s2szszdhjjn2nb5a/0/TRANSAZIONI%20SERIE%20A%20MASCHILE%202025.pdf",
}
INTER={
 "2023/24":"https://www.inter.it/en/archive/2023-2024?category=transfer-news",
 "2024/25":"https://www.inter.it/en/archive/2024-2025?category=transfer-news",
 "2025/26":"https://www.inter.it/en/archive/2025-2026?category=transfer-news",
}
def norm(s):
 s=unicodedata.normalize("NFKD",str(s or "")).encode("ascii","ignore").decode().lower()
 return re.sub(r"[^a-z0-9]+"," ",s).strip()
def get(url):
 req=urllib.request.Request(url,headers={"User-Agent":"KennyFootballResearch/1.0 (read-only source audit)"})
 with urllib.request.urlopen(req,timeout=18) as r:return r.read()
# Roster snapshot names are used only to attach source IDs to exact name candidates.
roster=[]
with open(ROOT/"AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv",encoding="utf-8-sig",newline="") as f:
 for r in csv.DictReader(f):
  roster.append(r)
names=defaultdict(list)
for r in roster:
 n=norm(r["player_name"])
 if n:names[n].append(r)
CLUB_ALIASES={
 "ATALANTA":"Atalanta BC","AC MILAN":"AC Milan","MONZA":"AC Monza",
 "FIORENTINA":"ACF Fiorentina","ROMA":"AS Roma","BOLOGNA":"Bologna FC 1909",
 "CAGLIARI":"Cagliari Calcio","COMO":"Como 1907","EMPOLI":"FC Empoli",
 "FROSINONE":"Frosinone Calcio","GENOA":"Genoa CFC","HELLAS VERONA":"Hellas Verona",
 "INTER":"Inter Milan","JUVENTUS":"Juventus FC","PARMA":"Parma Calcio 1913",
 "PISA":"Pisa Sporting Club","LAZIO":"SS Lazio","NAPOLI":"SSC Napoli",
 "TORINO":"Torino FC","CREMONESE":"US Cremonese","LECCE":"US Lecce",
 "SALERNITANA":"US Salernitana 1919","SASSUOLO":"US Sassuolo",
 "UDINESE":"Udinese Calcio","VENEZIA":"Venezia FC"
}
alias_norm=sorted(((norm(k),v) for k,v in CLUB_ALIASES.items()),key=lambda x:len(x[0]),reverse=True)
figc_rows=[]
summary=[]
for year,url in PDFS.items():
 data=get(url)
 pdf=PdfReader(io.BytesIO(data))
 text_lines=[]
 for pno,page in enumerate(pdf.pages,1):
  for line in (page.extract_text() or "").splitlines():
   if line.strip(): text_lines.append((pno,line.strip()))
  # keep the full extracted source text as an auditable artifact
 raw_path=ROOT/f"FIGC_SERIE_A_TRANSAZIONI_{year}_EXTRACTED.txt"
 raw_path.write_text("\n".join(f"[p.{p}] {line}" for p,line in text_lines)+"\n",encoding="utf-8")
 for pno,line in text_lines:
  m=re.match(r"^\s*(\d{2}/\d{2}/\d{2})\s+(.+?)\s*$",line)
  if not m:continue
  date=m.group(1); rest=m.group(2); club=""; tail=rest
  nr=norm(rest)
  for cn,display in alias_norm:
   if nr.startswith(cn+" "):
    toks=rest.split()
    take=len(cn.split())
    club=display; tail=" ".join(toks[take:]); break
  candidates=[]
  tail_tokens=norm(tail).split()
  # Exact unordered token equality on the player-name prefix only; no fuzzy guesses.
  for n,records in names.items():
   nt=n.split()
   if len(nt)<=len(tail_tokens) and len(nt)>=2 and set(tail_tokens[:len(nt)])==set(nt):
    for rr in records:candidates.append(rr)
  # Multiple identical player records across seasons are retained.
  unique={(x["player_id"],x["season"],x["snapshot_club"]) for x in candidates}
  figc_rows.append({
   "source_year":year,"source_url":url,"pdf_page":pno,
   "mandate_signature_date":date,"club_text":club,
   "player_and_agent_text_after_club":tail,
   "matched_roster_player_ids":";".join(sorted({x["player_id"] for x in candidates if x["player_id"]})),
   "matched_roster_seasons":";".join(sorted({x["season"] for x in candidates})),
   "matched_roster_clubs":";".join(sorted({x["snapshot_club"] for x in candidates})),
   "exact_roster_name_match":str(bool(unique)).lower(),
   "exact_name_and_club_snapshot_match":str(any(x["snapshot_club"]==club for x in candidates)).lower(),
   "raw_pdf_line":line.strip(),
   "semantic_type":"FIGC_AGENT_MANDATE_SIGNATURE_DATE_NOT_TRANSFER_EFFECTIVE_DATE"
  })
 summary.append((year,len(pdf.pages),len(text_lines),len(figc_rows)))
with open(ROOT/"FIGC_MANDATE_CORROBORATION_CANDIDATES.csv","w",encoding="utf-8",newline="") as f:
 fields=list(figc_rows[0]) if figc_rows else ["source_year"]
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(figc_rows)
# Official Inter transfer-news index; pages are dated announcements, not transfer-effective dates.
inter_rows=[]
inter_names=defaultdict(list)
for rr in roster:
 if norm(rr["snapshot_club"])=="inter milan":
  nn=norm(rr["player_name"])
  if nn: inter_names[nn].append(rr)
for season,base in INTER.items():
 for page_no in range(1,3):
  url=base+(f"&page={page_no}" if "?" in base else f"?page={page_no}")
  try: html=get(url)
  except Exception as e:
   inter_rows.append({"season":season,"page":page_no,"url":url,"title":"","published_date":"","matched_roster_player_ids":"","match_status":"FETCH_ERROR","detail":str(e)})
   continue
  soup=BeautifulSoup(html,"html.parser")
  for a in soup.find_all("a",href=True):
   title=" ".join(a.get_text(" ",strip=True).split())
   if not title or len(title)<8:continue
   parent=a.parent
   context=" ".join(parent.get_text(" ",strip=True).split()) if parent else title
   date_m=re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\s+\d{4}",context,re.I)
   if not date_m: continue
   full=" "+norm(title)+" "
   matches=[]
   for n,records in inter_names.items():
    if len(n)>=6 and (" "+n+" ") in full:
     matches.extend(records)
   ids=sorted({x["player_id"] for x in matches if x["player_id"]})
   inter_rows.append({"season":season,"page":page_no,"url":url,"title":title,
    "published_date":date_m.group(0) if date_m else "",
    "matched_roster_player_ids":";".join(ids),
    "match_status":"EXACT_TITLE_NAME_MATCH" if ids else "NO_EXACT_TITLE_MATCH",
    "detail":"official club news date is announcement/publication evidence only"})
# Deduplicate identical link+title rows, preserving deterministic first occurrence.
seen=set(); cleaned=[]
for r in inter_rows:
 k=(r["season"],r["url"],r["title"])
 if k not in seen:seen.add(k);cleaned.append(r)
with open(ROOT/"INTER_OFFICIAL_TRANSFER_NEWS_INDEX.csv","w",encoding="utf-8",newline="") as f:
 fields=["season","page","url","title","published_date","matched_roster_player_ids","match_status","detail"]
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(cleaned)
figc_matched=sum(r["exact_roster_name_match"]=="true" for r in figc_rows)
figc_club_matched=sum(r["exact_name_and_club_snapshot_match"]=="true" for r in figc_rows)
figc_unique_ids={pid for r in figc_rows for pid in r["matched_roster_player_ids"].split(";") if pid}
figc_club_unique_ids={pid for r in figc_rows if r["exact_name_and_club_snapshot_match"]=="true" for pid in r["matched_roster_player_ids"].split(";") if pid}
inter_unique_ids={pid for r in cleaned for pid in r["matched_roster_player_ids"].split(";") if pid}
inter_matched=sum(r["match_status"]=="EXACT_TITLE_NAME_MATCH" for r in cleaned)
lines=[
 "# Corroboration externe Italie — extraction FIGC et annonces officielles Inter","",
 "## Périmètre et prudence sémantique","",
 "Extraction automatisée en lecture seule depuis les PDF publics FIGC 2023, 2024 et 2025 et les archives d'actualités mercato officielles de l'Inter. Pour Inter, seules les deux premières pages de résultats de chaque saison 2023/24, 2024/25 et 2025/26 ont été indexées : l'index est partiel et non exhaustif.",
 "Les dates FIGC sont explicitement des dates de souscription de mandat d'agent sportif. Elles ne sont ni des dates effectives de transfert ni des dates d'inscription fédérale.",
 "Les dates des actualités Inter sont des dates de publication/annonce. Elles ne prouvent pas à elles seules la date effective du mouvement.",
 "Aucun montant, salaire, valeur marchande, frais, dépense ou recette n'est extrait ni intégré.","",
 "## Extraction FIGC","",
 f"- Lignes datées extraites : **{len(figc_rows)}**.",
 f"- Lignes avec correspondance exacte de nom à un ou plusieurs joueurs des snapshots : **{figc_matched}**.",
 f"- Lignes avec correspondance exacte du nom et du club FIGC avec un snapshot : **{figc_club_matched}**.",
 f"- Identifiants de joueurs distincts reliés par nom exact : **{len(figc_unique_ids)}** ; par nom + club : **{len(figc_club_unique_ids)}**.",
 "- Ces nombres comptent des lignes PDF, pas des joueurs distincts ni des transferts uniques ; les répétitions sont conservées.",
 "- La correspondance exacte de nom + club est un indice de corroboration, pas une certification d'affiliation historique ou de date effective de mouvement.",
 "- Fichier détaillé : [FIGC_MANDATE_CORROBORATION_CANDIDATES.csv](FIGC_MANDATE_CORROBORATION_CANDIDATES.csv).",
 "- Textes PDF extraits : FIGC_SERIE_A_TRANSAZIONI_2023_EXTRACTED.txt, FIGC_SERIE_A_TRANSAZIONI_2024_EXTRACTED.txt, FIGC_SERIE_A_TRANSAZIONI_2025_EXTRACTED.txt.","",
 "## Annonces officielles Inter","",
 f"- Entrées de l'index après dédoublonnage strict URL/titre : **{len(cleaned)}**.",
 f"- Titres avec correspondance exacte d'un nom du registre joueur : **{inter_matched}**.",
 f"- Identifiants de joueurs Inter distincts retrouvés dans ces titres : **{len(inter_unique_ids)}**.",
 "- Les résultats sont des annonces de club et ne couvrent que l'Inter ; ils ne sont pas extrapolés aux autres clubs. L'index reste limité aux deux premières pages de chaque archive.",
 "- Fichier détaillé : [INTER_OFFICIAL_TRANSFER_NEWS_INDEX.csv](INTER_OFFICIAL_TRANSFER_NEWS_INDEX.csv).","",
 "## Décision de qualité","",
 "- Les lignes FIGC sont conservées comme preuves secondaires d'une relation joueur/club/mandat à une date donnée.",
 "- Les annonces Inter sont conservées comme preuves primaires de publication du club.",
 "- Aucune date n'est convertie en date effective de transfert.",
 "- Les correspondances de noms doivent être revues lorsque plusieurs identifiants/saisons sont possibles.",
 "- Les affiliations historiques des 2 531 joueurs ne sont pas certifiées par cette opération.",
 "- H-3 certifié : **0** ; cette opération n'autorise aucun prédicteur pré-match.",
 "- Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement et aucune fusion de PR."
]
(ROOT/"CORROBORATION_EXTERNE_ITALIE_RAPPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(f"FIGC_ROWS={len(figc_rows)} FIGC_EXACT_ROSTER_MATCHES={figc_matched} FIGC_NAME_AND_CLUB_MATCHES={figc_club_matched} FIGC_UNIQUE_IDS={len(figc_unique_ids)} FIGC_CLUB_UNIQUE_IDS={len(figc_club_unique_ids)}")
print(f"INTER_INDEX_ROWS={len(cleaned)} INTER_EXACT_TITLE_MATCHES={inter_matched} INTER_UNIQUE_IDS={len(inter_unique_ids)}")
