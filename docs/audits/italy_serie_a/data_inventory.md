# Inventaire des fichiers de données – Italie, Serie A (2023/24–2025/26)

## Conclusion de la recherche GitHub

Deux artefacts GitHub Actions contiennent les données italiennes historiques. Ils sont téléchargeables depuis les runs sources indiqués ci-dessous. L'archive de récupération équipe-saison reprend 3 436 fichiers JSON déjà présents dans l'archive historique avec des contenus identiques (comparaison SHA-256), puis ajoute les fichiers équipe-saison et les rapports de récupération. Il ne faut donc pas additionner les deux archives comme s'il s'agissait de jeux de données indépendants.

## Artefacts sources

| Run | Artefact | ID | Taille ZIP | Créé le |
|---|---|---:|---:|---|
| [49833693697](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49833693697) | `kte-italy-bzzoiro-historical-collection` | `17029916498` | 21 404 565 octets | 2026-12-16 |
| [49986012644](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49986012644) | `kte-italy-player-season-recovery` | `17084998349` | 21 535 601 octets | 2026-12-17 |

Les deux artefacts sont encore disponibles au moment de l'inventaire. Les ZIP ont été testés : aucune erreur d'intégrité ZIP.

## Inventaire consolidé par saison

| Catégorie | 2023/24 | 2024/25 | 2025/26 | Total |
|---|---:|---:|---:|---:|
| Événements / matchs JSON | 380 | 380 | 380 | **1 140** |
| Journaux de match par joueur JSON | 753 | 765 | 772 | **2 290** |
| Fichiers statistiques équipe-saison JSON | 20 | 20 | 20 | **60** |
| Enregistrements de transferts | 2 889 | 2 930 | 3 428 | **9 247** |
| Lignes de joueurs dans les rapports équipe-saison | 788 | 812 | 803 | **2 403** |

### Chemins exacts dans les ZIP

**Artefact historique** `kte-italy-bzzoiro-historical-collection` :

- `data/raw/bzzoiro_historical/collection_report.json`
- `data/raw/bzzoiro_historical/italy_serie_a/2023_24/events/*.json` — 380 fichiers
- `data/raw/bzzoiro_historical/italy_serie_a/2023_24/players/*_match_log.json` — 753 fichiers
- `data/raw/bzzoiro_historical/italy_serie_a/2023_24/season_collection_report.json`
- `data/raw/bzzoiro_historical/italy_serie_a/2023_24/transfers.json`
- mêmes sous-dossiers pour `2024_25` — 380 événements, 765 journaux joueurs, rapport de saison, transferts et journal d'erreurs de collecte
- mêmes sous-dossiers pour `2025_26` — 380 événements, 772 journaux joueurs, rapport de saison, transferts et journal d'erreurs de collecte
- `italy_historical_collection.log`

**Artefact de récupération équipe-saison** `kte-italy-player-season-recovery` :

Pour chacune des saisons `2023_24`, `2024_25`, `2025_26` :
- `{season}/events/*.json` — 380 fichiers
- `{season}/players/*_match_log.json` — 753, 765 et 772 fichiers respectivement
- `{season}/teams/*_player_season_stats.json` — 20 fichiers
- `{season}/season_collection_report.json`
- `{season}/team_player_stats_recovery_report.json`
- `{season}/transfers.json`

Fichiers supplémentaires :
- `2023_24/team_player_stats_recovery_manifest.json`
- `2024_25/collection_errors.jsonl`
- `2025_26/collection_errors.jsonl`

## Nature des données présentes

- **Matchs** : objets événement avec métadonnées de collecte, liste d'événement, détails du match, statistiques équipes et joueurs, et champ d'exclusion.
- **Joueurs** : journaux de matchs par joueur.
- **Équipes** : statistiques saisonnières de joueurs par équipe.
- **Mercato** : enregistrements bruts avec date, joueur, clubs de départ et d'arrivée, frais et type de transfert lorsque fournis.
- **Contrôle** : rapports de collecte, manifestes, journaux d'erreurs.

## Contrôles et limites

- Les 1 140 fichiers événement correspondent à 380 matchs par saison.
- Les 3 436 chemins JSON communs aux deux ZIP ont des contenus identiques après normalisation du préfixe de chemin.
- La collecte historique globale indique `completed_with_errors`. Les événements et journaux joueurs sont tous enregistrés dans les rapports de saison, mais des échecs d'enrichissement équipe-saison étaient signalés dans la première collecte pour 2024/25 et 2025/26.
- La récupération ultérieure contient 60 fichiers équipe-saison et des rapports `COLLECTED_EXPLORATORY_NOT_CERTIFIED`. La certification temporelle des agrégats rétrospectifs n'est pas établie.
- Les transferts bruts sont conservés tels quels : les dates de transfert ne prouvent pas à elles seules la date légale d'enregistrement.
- Les données brutes restent préservées. Les groupes de doublons de transferts restent candidats à vérification, sans suppression automatique.

## Admissibilité KTE

Cet inventaire est un inventaire de présence, pas une certification de variables pré-match. Chaque champ candidat doit disposer d'une preuve de disponibilité au moins trois heures avant le coup d'envoi de chaque match concerné. Les agrégats de fin de saison, statistiques rétrospectives et données sans horodatage probant restent exclus des prédicteurs jusqu'à validation.

Règles conservées : pas de données de cotes, pas de H2H, pas de matchs amicaux, pas de mélange coupe/championnat, pas de fuite temporelle. Aucune écriture Neon, aucun entraînement et aucun déploiement n'ont été effectués pendant cet inventaire.


## Artefacts complémentaires retrouvés dans GitHub Actions

### Audit typé de couverture des statistiques de match par club

- Run : [49896488398](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49896488398)
- Artefact : `kte-italy-club-stat-coverage-audit`
- ID : `17045287054`
- Contient :
  - `artifacts/italy_club_stat_typed_audit/match_inventory.csv` — inventaire des 1 140 matchs
  - `artifacts/italy_club_stat_typed_audit/team_match_field_inventory.csv` — inventaire détaillé des champs observés pour chaque équipe et match (environ 16 Mo décompressés)
  - `artifacts/italy_club_stat_typed_audit/typed_metric_coverage.csv` — couverture par métrique et par saison
  - `artifacts/italy_club_stat_typed_audit/typed_audit_report.json` et `coverage_audit.log`
- Résultat : 760 observations équipe-match par saison ; 67, 69 et 73 clés statistiques distinctes selon la saison.
- Contrôle d'intégrité non entièrement réussi : les champs `xg.estimated` et `xg.actual` ont chacun 759 observations sur 760 en 2025/26. Le rapport marque `integrity_checks_passed: false`.
- Aucun appel API, entraînement, écriture Neon ou déploiement n'a été effectué par cet audit. La certification temporelle reste non établie.

### Découverte DataFC / SofaScore

Deux artefacts issus du run [49897710313](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49897710313) :
- `kte-datafc-italy-discovery-pilot`, ID `17045228366`
- `kte-datafc-italy-discovery-pilot`, ID `17046341561`

Chaque ZIP contient :
- `artifacts/datafc_italy_pilot/pilot_report.json`
- `artifacts/datafc_italy_pilot/search_results.json`
- `artifacts/datafc_italy_pilot/search_signature.json`
- `datafc_pilot.log`

Résultat : découverte bloquée par une réponse HTTP 403 du point d'accès de recherche SofaScore. Aucun catalogue de saisons exploitable n'a été récupéré. Le pilote était limité à la découverte de compétition/saisons, sans entraînement, écriture Neon ni déploiement.

### Audit Football Charts

- Run : [49907539030](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49907539030)
- Artefact : `football-charts-italy-historical-audit`
- ID : `17049769296`
- Fichiers :
  - `artifacts/football_charts_italy/audit.json`
  - `football_charts_italy_audit.log`

Le fichier source public référencé dans le rapport contient 1 140 résultats de Serie A (380 par saison), mais pas d'identifiant de match, de mi-temps, de temps de but, de colonnes statistiques ni d'horodatage de publication. Le rapport bloque explicitement la certification temporelle. Il peut servir de source secondaire de résultats FT après rapprochement prudent, pas de preuve pré-match ni de source de statistiques d'équipe.

### Périmètre des artefacts vérifiés

À cette étape, les artefacts de données Italie retrouvés et téléchargés depuis GitHub Actions sont :
1. collecte historique Bzzoiro — ID `17029916498`
2. récupération statistiques équipe-saison — ID `17084998349`
3. couverture typée statistiques équipe-match — ID `17045287054`
4. pilote DataFC — IDs `17045228366` et `17046341561`
5. audit Football Charts — ID `17049769296`

Les deux ZIP DataFC sont des versions du même pilote, pas deux sources indépendantes. Les artefacts complémentaires sont des rapports et inventaires d'audit ; ils ne doivent pas être fusionnés aux données de matchs comme s'il s'agissait d'observations sportives supplémentaires.
