# Classement du jeu de données maître — Serie A Italie

Date : 2026-12-17. Périmètre historique : 2023/24, 2024/25, 2025/26. 2026/27 reste une mémoire de suivi distincte.

## Livrables créés

- [Manifeste machine-readable](CLASSEMENT_DATASET_MAITRE_SERIE_A.json) : catégories, volumes, provenance, états temporels et verrou d'entraînement.
- [Registre mercato classé](mercato_global/transfer_occurrences_classified.csv) : 12 052 occurrences séparées en 9 247 candidats de transfert et 2 805 snapshots/profils d'effectif. Le champ JSON imbriqué a été retiré de ce dérivé pour ne pas transporter de montants financiers en texte libre.
- Archive de récupération classée : file Italie filtrée, inventaire des 1 140 matchs, inventaire typé de 158 840 lignes métriques équipe-match, couverture métrique et sous-ensemble de compositions/journaux joueurs de 27 matchs.

## Classification des données

| Famille | Volume | Classement | Décision moteur |
|---|---:|---|---|
| Matchs Serie A | 1 140 | RAW_MATCH | Résultat/cible, jamais prédicteur du même match |
| Métriques équipe-match | 158 840 | TEAM_MATCH_POST | Post-match, exclu du pré-match |
| Journaux joueur-match | 53 177 | PLAYER_MATCH | Référencés dans le maître, archive brute non récupérée dans cette session |
| Agrégats joueur-équipe-saison | 2 403 | PLAYER_TEAM_SEASON | Rétrospectif, archive brute non récupérée dans cette session |
| Candidats transfert | 9 247 | TRANSFER_EVENT_CANDIDATE | Date effective et H-3 non certifiés |
| Snapshots/profils d'effectif | 2 805 | SQUAD_SNAPSHOT | Ne pas convertir en mouvements de mercato |
| Vue technique dédoublonnée | 11 777 | PROVISIONAL_DEDUP_VIEW | Contrôle seulement ; 275 regroupements non prouvés comme doublons métier |
| Compositions ciblées | 27 matchs | LINEUP_TACTICAL | Sous-ensemble 2023/24 ; première publication H-3 non prouvée |
| Blessures/suspensions | 0 registre certifié | PLAYER_AVAILABILITY | Ne jamais inférer depuis la non-apparition |
| Identifiants entraîneur | 1 694 / 2 280 slots | COACH_METADATA | Dates de prise/fin de fonction non prouvées |
| Agrégats équipe rétrospectifs | 40 | TEAM_SEASON_RETRO | Exclu des prédicteurs pré-match |
| Archives sources | 210 | SOURCE_ARCHIVE_RECORD | Provenance uniquement |
| Audits dérivés | 160 202 | DERIVED_AUDIT_RECORD | Ne sont pas des observations sportives originales |

## File de données Italie

La file source 17094639327 a été filtrée par égalité stricte sur le champ supérieur league == Italy.

- 164 066 lignes conservées sans déduplication.
- 160 202 lignes sont des audits dérivés, pas des événements sportifs.
- 160 523 lignes n'ont pas de saison au niveau supérieur ; aucune saison n'est inférée.
- 2 351 observations sont explicitement post-match.
- Certification H-3 : 0.

## Données séparées et réserves

Le registre mercato classé est un fichier distinct dans mercato_global/. Les données d'effectif restent des snapshots ; elles ne sont pas des transferts. Les 275 regroupements de la vue technique ne sont pas des doublons métier confirmés.

Le paquet de compositions récupéré contient 27 matchs, 54 feuilles d'équipe, 54 formations, 594 titulaires et 680 entrées de remplaçants. Les tableaux unavailable_players vides ne prouvent pas l'absence de blessures.

Les 53 177 lignes joueur-match et 2 403 agrégats joueur-équipe-saison sont mentionnés dans le maître, mais leurs archives brutes référencées n'ont pas été récupérées dans cette session. Ils ne sont ni reconstruits ni remplacés par des suppositions.

## Verrou d'entraînement

**Aucune donnée n'est actuellement certifiée H-3.** Le classement ne vaut pas certification et ne constitue pas un feu vert pour entraîner KTE.

Avant export d'entraînement, chaque prédicteur devra être relié à son match cible et disposer d'une preuve indépendante : source_available_at_utc <= target_fixture_kickoff_utc - 3 hours.

Les données post-match, agrégats rétrospectifs, dates de transfert non qualifiées et éléments sans preuve restent exclus ou en quarantaine. Valeurs manquantes distinctes, aucune imputation, aucune cote, bookmaker, H2H, amical, coupe ou champ financier. Aucun entraînement, aucune écriture Neon et aucun déploiement n'ont été effectués.