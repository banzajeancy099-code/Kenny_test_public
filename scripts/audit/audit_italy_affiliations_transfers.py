#!/usr/bin/env python3
import csv,json,os,re,zipfile
from collections import Counter
ZIP="source/italy-source-archive.zip"; OUT="data/italie"
SEASONS={"2023":"2023/24","2024":"2024/25","2025":"2025/26"}
DATE_KEY=re.compile(r"(date|time|joined|left|effective|announce|registered|valid_from|valid_to)",re.I)
CANDIDATE=re.compile(r"(transfer_date|effective_date|date_of_joining|date_of_leaving|announcement_date)",re.I)
def scalar(v):
    if v is None:return ""
    if isinstance(v,(str,int,float,bool)):return str(v)
    return json.dumps(v,ensure_ascii=False,sort_keys=True)
def nested(obj,prefix=""):
    out=[]
    if isinstance(obj,dict):
        for k,v in obj.items():
            p=f"{prefix}.{k}" if prefix else k
            if DATE_KEY.search(k):out.append((p,scalar(v)))
            out.extend(nested(v,p))
    elif isinstance(obj,list):
        for i,v in enumerate(obj):out.extend(nested(v,f"{prefix}[{i}]"))
    return out
def club(v):
    if isinstance(v,dict):return str(v.get("id") or ""),str(v.get("name") or "")
    return str(v or ""),""
aff=[]; transfers=[]; field_counts=Counter()
with zipfile.ZipFile(ZIP) as z:
    for name in z.namelist():
        if not name.startswith("clubs/lot7_italy_serie_a/") or not name.endswith(("/squad.json","/transfers.json")):continue
        parts=name.split("/"); season=SEASONS.get(parts[2])
        if not season:continue
        d=json.loads(z.read(name)); parent_id=str(d.get("club_id") or ""); parent=str(d.get("club") or d.get("club_name") or "")
        if name.endswith("/squad.json"):
            for p in d.get("items") or []:
                cid,cname=club(p.get("current_club"))
                aff.append({"season":season,"snapshot_club":parent,"snapshot_club_id":parent_id,"player_name":p.get("name",""),"player_id":p.get("player_id",""),"current_club_name":cname,"current_club_id":cid,"matches_parent":str(bool(parent_id and cid and parent_id==cid)).lower(),"joined_profile_field":scalar(p.get("joined")),"source_member":name})
        else:
            for direction in ("arrivals","departures"):
                for p in d.get(direction) or []:
                    fields=nested(p)
                    for k,v in fields:field_counts[k]+=1
                    transfers.append({"season":season,"snapshot_club":parent,"snapshot_club_id":parent_id,"direction":direction,"player_name":p.get("name",""),"player_id":p.get("player_id",""),"date_like_fields":json.dumps(fields,ensure_ascii=False),"source_member":name})
os.makedirs(OUT,exist_ok=True)
def save(path,rows,fields):
    with open(path,"w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
save(OUT+"/AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv",aff,["season","snapshot_club","snapshot_club_id","player_name","player_id","current_club_name","current_club_id","matches_parent","joined_profile_field","source_member"])
save(OUT+"/AUDIT_DATES_TRANSFERTS_ITALIE.csv",transfers,["season","snapshot_club","snapshot_club_id","direction","player_name","player_id","date_like_fields","source_member"])
c=Counter(x["matches_parent"] for x in aff); joined=sum(bool(x["joined_profile_field"]) for x in aff)
date_rows=sum(bool(json.loads(x["date_like_fields"])) for x in transfers)
candidate_rows=sum(any(CANDIDATE.search(k) and v for k,v in json.loads(x["date_like_fields"])) for x in transfers)
lines=["# Audit affiliations historiques et dates de transfert — Serie A","","## Méthode","",
"Audit exécuté dans GitHub Actions depuis l'archive source originale du dépôt privé Kenny_football_v4, artefact 16603426733. Lecture seule : les fichiers JSON sources ne sont pas modifiés.",
"Les identifiants current_club sont comparés au club parent du snapshot. Le champ joined de profil n'est pas assimilé automatiquement à une date effective de transfert.",
"Les champs temporels des objets transfert sont inventoriés sans confondre dates de profil, dates de mouvement et horodatages techniques.","",
"## Affiliations","",f"- Joueurs examinés : **{len(aff)}**.",f"- current_club égal au club parent : **{c['true']}**.",f"- current_club différent : **{c['false']}**.",f"- Identifiant current_club absent : **{c['']}**.",f"- Champ joined de profil non vide : **{joined}**.","",
"Une divergence de current_club indique seulement que le profil courant ne correspond pas au club du snapshot ; elle ne valide pas l'affiliation historique exacte. Les associations restent des liens de provenance.","",
"## Dates des transferts","",f"- Objets arrivée/départ examinés : **{len(transfers)}**.",f"- Objets avec un champ date-like : **{date_rows}**.",f"- Objets avec un nom de champ candidat à une date effective/annonce : **{candidate_rows}**.","",
"Un champ candidat doit encore être validé par son format, sa sémantique et sa preuve source. Aucune date n'est complétée par inférence.","",
"## Champs temporels détectés","","| Chemin | Occurrences |","|---|---:|"]
for k,v in sorted(field_counts.items()):lines.append(f"| {k} | {v} |")
lines += ["","## Fichiers détaillés","","- [AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv](AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv)","- [AUDIT_DATES_TRANSFERTS_ITALIE.csv](AUDIT_DATES_TRANSFERTS_ITALIE.csv)","","## Décision","","- Le club du snapshot est conservé comme provenance, pas comme affiliation historique certifiée.","- joined n'est pas considéré comme date effective de transfert sans définition de source.","- Aucun montant ni aucune valeur marchande n'est utilisé.","- H-3 certifié : **0**.","- Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement."]
with open(OUT+"/AUDIT_AFFILIATIONS_ET_DATES_TRANSFERTS_ITALIE.md","w",encoding="utf-8") as f:f.write("\n".join(lines)+"\n")
with open(OUT+"/marque_italienne.md","a",encoding="utf-8") as f:
    f.write("\n\n## 15. Audit GitHub des affiliations et dates de transfert\n\n")
    f.write(f"- {len(aff)} lignes joueur examinées : {c['true']} current_club identiques au club parent, {c['false']} différents, {c['']} absents.\n")
    f.write(f"- {joined} profils contiennent joined ; ce champ n'est pas assimilé à une date effective de transfert.\n")
    f.write(f"- {len(transfers)} objets arrivée/départ : {date_rows} avec champ date-like, {candidate_rows} avec un nom de champ candidat à une date de mouvement/annonce.\n")
    f.write("- Les affiliations historiques restent non certifiées ; les candidats temporels exigent une validation sémantique et une preuve de publication. H-3 certifié : 0.\n")
    f.write("- Rapports : [AUDIT_AFFILIATIONS_ET_DATES_TRANSFERTS_ITALIE.md](AUDIT_AFFILIATIONS_ET_DATES_TRANSFERTS_ITALIE.md), [AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv](AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv), [AUDIT_DATES_TRANSFERTS_ITALIE.csv](AUDIT_DATES_TRANSFERTS_ITALIE.csv).\n")
    f.write("- Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement.\n")
print(f"AFFILIATION_ROWS={len(aff)} MATCH={c['true']} MISMATCH={c['false']} MISSING={c['']}")
print(f"TRANSFER_OBJECTS={len(transfers)} DATE_LIKE={date_rows} CANDIDATE_DATE_FIELDS={candidate_rows}")
