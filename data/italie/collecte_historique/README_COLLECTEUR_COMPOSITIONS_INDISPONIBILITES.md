# Collecteur historique Serie A — compositions et indisponibilités

Script : scripts/italie/collecter_compositions_indisponibilites.py

## Objectif
Traiter les 1 140 matchs de Serie A 2023/24, 2024/25 et 2025/26 :
- récupérer et archiver la réponse brute des feuilles de match ;
- repérer des candidats blessures dans les communiqués médicaux officiels des clubs ;
- repérer des candidats suspensions dans les décisions officielles du Giudice Sportivo / FIGC / Lega.

Aucune clé privée, aucun quota Bzzoiro, aucun service payant, aucune écriture Neon et aucun entraînement KTE.

## Endpoint de compositions : validation obligatoire
L'inventaire prouve 27 compositions archivées, mais pas l'existence d'une route publique Lega SDP qui expose les lineups historiques. La documentation publique retrouvée décrit l'API SDP et son endpoint de matchs, mais ne documente pas de route de compositions. Le script n'invente donc pas cette route : il exige un modèle d'URL public testé manuellement avec {match_id}. Variables facultatives : {season}, {date}.

## Entrées
- fixtures JSON/CSV : identifiant (match_id, event_id, id, fixture_id ou providerId) et saison (2023/24, 2024/25, 2025/26 ; ou 2023, 2024, 2025).
- roster CSV : player_id,player_name,club_id,season.
- sources CSV : url,source_type ; source_type vaut club_medical ou official_disciplinary. Colonnes facultatives : season,club_id. Un premier exemple officiel de décision disciplinaire est fourni dans data/italie/collecte_historique/sources_initiales.csv ; il ne couvre qu'une journée de 2025/26.

Le fichier fixtures doit représenter 1 140 identifiants uniques. Le script avertit si ce n'est pas le cas ; il ne fabrique aucun match manquant. Les sources doivent être des pages/documents publics officiels, pas des rumeurs ou des agrégateurs non sourcés.

## Exemple d'exécution
Commande à adapter avec les chemins réels et une URL de lineup validée :

    python scripts/italie/collecter_compositions_indisponibilites.py --fixtures data/italie/fixtures_serie_a_2023_2026.json --lineup-url-template 'https://HOST-PUBLIC-VALIDE/matches/{match_id}/lineups' --sources-csv data/italie/collecte_historique/sources_initiales.csv --roster-csv data/italie/roster_2023_2026.csv --out data/italie/collecte_historique/run

Faire d'abord un test limité (--limit 5 --delay 2), vérifier le JSON reçu, puis seulement lancer le lot complet. Pour les PDF, installer pypdf : pip install pypdf.

## Sorties
- raw/lineups/{match_id}.json : réponse brute par match.
- compositions_sources_raw.jsonl : hash SHA-256, URL et métadonnées de collecte.
- compositions_fetch_status.jsonl/csv : statut par match.
- raw/absence_sources/{sha256}.bin : documents originaux.
- indisponibilites_sources_raw.jsonl : manifeste des documents.
- indisponibilites_candidates.jsonl/csv : rapprochements joueur + mots-clés avec extrait à vérifier.
- collection_errors.jsonl : erreurs.

## Garanties
- Les candidats sont au statut REQUIRES_HUMAN_REVIEW ; aucun diagnostic, intervalle d'absence ou date de retour n'est inféré.
- Une mention de retour reste un candidat distinct, pas une preuve de disponibilité pour un match.
- HTTP Date et Last-Modified ne prouvent pas la première disponibilité.
- published_at_utc et source_available_at_utc restent nuls si non vérifiés indépendamment.
- Toutes les compositions restent NOT_CERTIFIED_H3 jusqu'à preuve que la source était disponible au plus tard trois heures avant le coup d'envoi.
- Les données brutes sont conservées avec SHA-256.
