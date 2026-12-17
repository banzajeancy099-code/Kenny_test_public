# Italie — classement des 334 enregistrements sans saison supérieure

Source : run 50011002561, artifact 17094639327 (SHA-256 : 934345fd8f4c0ef054156e10ffcf4debff5d50515b0d2ba90745933bb07aa50).

334 lignes italiennes dont la saison supérieure était nulle ont été examinées. Les 160 189 enregistrements avec payload.season déjà explicite ont été exclus de ce lot.

| Classement | Nombre |
|---|---:|
| Saison unique attribuée avec preuve | 323 |
| Métadonnées couvrant plusieurs saisons | 5 |
| Métadonnées sans saison propre | 6 |
| Non classés | 0 |

| Saison | Lignes attribuées |
|---|---:|
| 2023/24 | 201 |
| 2024/25 | 61 |
| 2025/26 | 61 |

Les 323 attributions reposent sur :
- 180 objets d'archives, effectifs et transferts : payload.season, payload.season_label et répertoire d'archive concordants.
- 3 fichiers de compétition : saison numérique du payload, chemin annuel Serie A et identité de compétition concordants.
- 140 lignes collectives : le rapport source du run 49342066826 / artifact 16784802194 indique explicitement Italy Serie A, saison 2023/24, 380 matchs.

Les 5 métadonnées multi-saisons sont les journaux de collecte historique (2023/24–2025/26), de récupération équipe-joueur (2024/25–2025/26), le rapport d'audit typé (trois saisons), le rapport Football Charts (trois saisons) et son journal.

Les 6 métadonnées sans saison propre sont deux rapports DataFC, deux réponses de recherche HTTP 403 et deux signatures de fonctions. Elles documentent une tentative de découverte de compétition/saisons, pas une saison de données récupérée.

Limites : l'année de dossier d'un snapshot ou d'un fichier transferts ne prouve pas la date effective d'un transfert. Les 140 lignes collectives sont rétrospectives et descriptives. Aucune de ces attributions ne certifie la disponibilité H-3. Certification H-3 : 0. Aucun entraînement, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement. Les données brutes sont inchangées.

Le détail ligne par ligne est dans REGISTRE_CLASSEMENT_334_SAISONS_ITALIE.csv ; les volumes de contrôle sont dans REGISTRE_CLASSEMENT_334_SAISONS_ITALIE_SUMMARY.json.
