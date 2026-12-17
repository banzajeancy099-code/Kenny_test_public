#!/usr/bin/env python3
import csv, gzip, json, os
from collections import Counter
SOURCE="source/kte_h3_pending_data_queue.jsonl.gz"
OUT="data/italie/INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv"
MASTER="data/italie/marque_italienne.md"
def norm(p):
    label=str(p.get("season_label") or "").strip()
    m={"23/24":"2023/24","24/25":"2024/25","25/26":"2025/26","2023/24":"2023/24","2024/25":"2024/25","2025/26":"2025/26"}
    if label in m: return m[label]
    try: y=int(p.get("season"))
    except (TypeError,ValueError): return None
    return {2023:"2023/24",2024:"2024/25",2025:"2025/26"}.get(y)
def esc(v): return str(v or "").replace("|","\\|").replace("\n"," ").strip()
records=[]
with gzip.open(SOURCE,"rt",encoding="utf-8") as fh:
    for line in fh:
        r=json.loads(line)
        if r.get("league")!="Italy" or r.get("season") is not None: continue
        typ=r.get("record_type"); p=r.get("payload") or {}; season=norm(p)
        if typ not in {"SQUAD_SNAPSHOT","TRANSFER_OBSERVATION","SOURCE_ARCHIVE_RECORD"} or not season: continue
        if typ=="SOURCE_ARCHIVE_RECORD" and p.get("season") is None: continue
        club=p.get("club") or p.get("club_name") or ""; club_id=p.get("club_id") or ""
        members=[]; kind="archive_metadata"
        if typ=="SQUAD_SNAPSHOT":
            kind="squad"
            for x in p.get("items") or []:
                n=(x.get("name") or "").strip(); pid=str(x.get("player_id") or "").strip()
                if n: members.append(f"{n} [{pid}]" if pid else n)
        elif typ=="TRANSFER_OBSERVATION":
            kind="arrivals+departures"
            for direction,key in (("Arrivée","arrivals"),("Départ","departures")):
                for x in p.get(key) or []:
                    n=(x.get("name") or "").strip(); pid=str(x.get("player_id") or "").strip()
                    if n: members.append(f"{direction}: {n} [{pid}]" if pid else f"{direction}: {n}")
        records.append({"season":season,"record_type":typ,"club":club,"club_id":club_id,
          "member_kind":kind,"member_count":len(members) if members else (p.get("count") if typ=="SOURCE_ARCHIVE_RECORD" else ""),
          "members":members,"record_id":r.get("record_id",""),"source_repository":r.get("source_repository",""),
          "source_artifact_id":r.get("source_artifact_id",""),"source_workflow_run_id":r.get("source_workflow_run_id",""),
          "source_archive_path":r.get("source_archive_path",""),"source_member_sha256":r.get("source_member_sha256",""),
          "h3_validation_status":r.get("h3_validation_status",""),"temporal_eligibility":r.get("temporal_eligibility","")})
records.sort(key=lambda x:(x["season"],x["record_type"],x["club"],x["record_id"]))
assert len(records)==183, f"Expected 183 rows, got {len(records)}"
c=Counter((r["season"],r["record_type"]) for r in records)
for s in ("2023/24","2024/25","2025/26"):
    assert c[(s,"SQUAD_SNAPSHOT")]==20 and c[(s,"TRANSFER_OBSERVATION")]==20 and c[(s,"SOURCE_ARCHIVE_RECORD")]==21
os.makedirs(os.path.dirname(OUT),exist_ok=True)
fields=["season","record_type","club","club_id","member_kind","member_count","members","record_id","source_repository","source_artifact_id","source_workflow_run_id","source_archive_path","source_member_sha256","h3_validation_status","temporal_eligibility"]
with open(OUT,"w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
    for r in records:
        z={k:r.get(k,"") for k in fields}; z["members"]=" ; ".join(r["members"]); w.writerow(z)
lines=["","## 13. Index de rattachement — 183 enregistrements, saisons, clubs et joueurs","",
"L'index rattache les 183 enregistrements dont la saison est explicitement présente dans le payload : 60 snapshots d'effectifs, 60 observations de transferts et 63 archives de club/compétition. Les noms de joueurs sont associés à leur identifiant source lorsqu'il est disponible. Pour les transferts, le sens arrivée/départ est conservé. Les montants et valeurs financières ne sont pas repris.","",
"Fichier structuré complet : [INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv](INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv).","",
"| Saison | Type | Club | ID club | Nombre de joueurs/mouvements | Joueurs / mouvements (nom [ID]) | Record source |","|---|---|---|---|---:|---|---|"]
for r in records:
    members=" ; ".join(r["members"])
    if len(members)>2200: members=members[:2197]+"..."
    count=len(r["members"]) if r["members"] else (r["member_count"] or "")
    vals=[r["season"],r["record_type"],r["club"],r["club_id"],count,members,r["record_id"]]
    lines.append("| "+" | ".join(esc(x) for x in vals)+" |")
lines += ["","### Contrôles et limites","",
"- 183 lignes : 21 SOURCE_ARCHIVE_RECORD, 20 SQUAD_SNAPSHOT et 20 TRANSFER_OBSERVATION par saison.",
"- Les identifiants de joueur sont ceux des payloads sources ; ils ne constituent pas à eux seuls une validation d'identité externe.",
"- Les mouvements de mercato décrivent des arrivées/départs enregistrés, pas l'impact sportif ultérieur.",
"- Les snapshots et mouvements restent NOT_CERTIFIED pour un usage pré-match : aucune date indépendante de disponibilité H-3 n'a été démontrée.",
"- Les 151 enregistrements sans saison structurée restent exclus de cet index et ne sont pas forcés dans une saison.",
"- Aucun montant de transfert, valeur marchande, budget ou solde financier n'est inclus.",
"- Index dérivé en lecture seule : archives sources inchangées ; aucun entraînement, aucune écriture Neon, aucun appel Bzzoiro et aucun déploiement."]
with open(MASTER,"a",encoding="utf-8") as f: f.write("\n".join(lines)+"\n")
print(f"INDEX_OK rows={len(records)} seasons={dict(Counter(r['season'] for r in records))}")
