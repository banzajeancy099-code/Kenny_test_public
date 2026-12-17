# Paquet de données Italie — inventaire classé pour KTE

Date de constitution : 2026-12-17  
Source maîtresse : `data/italie/marque_italienne.md`  
Périmètre : Serie A, saisons 2023/24, 2024/25 et 2025/26. La saison 2026/27 reste une mémoire de suivi distincte.

> **Statut : INVENTAIRE CLASSÉ — NON AUTORISÉ POUR L'ENTRAÎNEMENT.**  
> Le maître déclare zéro donnée certifiée H-3. Ce fichier organise les données disponibles et leurs références ; il ne transforme pas les données post-match, rétrospectives ou non datées en variables pré-match.

## 1. Règles impératives du paquet

- Garder les sources originales intactes, leurs répétitions, les valeurs nulles et les payloads bruts.
- Ne jamais ajouter de cotes, bookmakers, H2H, amicaux, coupes, frais ou valeurs financières de mercato.
- Ne jamais inférer une blessure, une suspension, une titularisation, une affiliation ou une date effective à partir d'une absence de statistique ou d'une simple présence dans un effectif.
- Distinguer disponibilité de l'information, date de publication, date de collecte et date effective d'un événement.
- Une variable historique n'est admissible comme prédicteur que si une preuve indépendante établit :
  `source_available_at_utc <= target_fixture_kickoff_utc - 3 hours`.
- Aucune imputation, aucun mélange de sources métriques non équivalentes et aucun profil de championnat mélangé.
- Pas d'entraînement KTE, d'écriture Neon, de déploiement ou de promotion en production par la création de ce paquet.

## 2. Index des ensembles de données

| Code | Classe | Données recensées | Volume déclaré par le maître | Usage autorisé à ce stade |
|---|---|---|---:|---|
| MATCH | Référentiel des matchs | Identifiants d'événement, saison, date, équipes, journée, scores FT/HT, statut | 1 140 matchs ; 380 par saison | Référentiel et contrôle d'identité. Scores du match cible interdits comme prédicteurs pré-match. |
| TEAM_MATCH | Statistiques collectives | Valeurs métriques par match/équipe, clé métrique, unité, état et provenance | 158 840 lignes métriques ; 2 280 observations équipe-match | Audit de schéma et de complétude seulement ; post-match non admissible pour prédire le même match. |
| PLAYER_MATCH | Statistiques individuelles | Joueur-match, minutes, titularisation/remplacement, rating, xG/xA et autres champs disponibles | 53 177 lignes | Archive descriptive post-match ; jamais prédicteur du match correspondant. |
| PLAYER_SEASON | Agrégats joueur-équipe-saison | Agrégats rétrospectifs et relations avec journaux individuels | 2 403 paires joueur-équipe-saison | Mémoire rétrospective ; exclue des prédicteurs historiques tant que l'instant de disponibilité n'est pas prouvé. |
| LINEUP | Compositions | Feuilles d'équipe, formations, titulaires et remplaçants récupérés sur un sous-échantillon | 27 matchs ; 54 feuilles d'équipe ; 594 titulaires ; 680 entrées de remplaçants | Validation descriptive uniquement. Les documents post-match et les champs updated_at ne prouvent pas H-3. |
| ABSENCE | Blessures et suspensions | Registres explicites d'indisponibilité, décisions disciplinaires et communiqués médicaux à établir | Aucun registre historique certifié | Ne rien inférer. Une absence de champ ou de joueur n'est pas une preuve de blessure/suspension. |
| COACH | Entraîneurs | Identifiants d'entraîneurs observés dans les métadonnées des matchs | 1 694/2 280 côtés match avec identifiant (74,30 %) | Indice d'identité seulement ; dates d'entrée/sortie, intérim et période effective non certifiés. |
| TRANSFER_EVENT | Mouvements candidats | Occurrences de transferts Bzzoiro, dates fournisseur déclarées, joueurs et clubs source/destination | 9 247 occurrences Bzzoiro | Archive candidate ; pas de date effective certifiée. |
| SQUAD_SNAPSHOT | Instantanés d'effectifs | Joueurs rattachés à des fichiers squad/profil | 2 805 occurrences | Snapshot/profil uniquement ; ne pas les convertir en mouvements de transfert. |
| TRANSFER_EVIDENCE | Justificatifs mercato | Documents filtrés et références d'archives | 2 469 documents ; 5 372 265 octets compressés | Preuves à examiner individuellement ; nature et date de chaque preuve doivent rester distinctes. |
| SOURCE_ARCHIVE | Archives sources | Fiches de clubs/compétitions et archives source | 210 dans l'extraction initiale ; 208 non classées dans un contrôle ultérieur | Provenance et découverte ; pas une variable sportive. |
| RETROSPECTIVE | Agrégats rétrospectifs | Synthèses et agrégats historiques | 40 dans l'extraction initiale | Référence descriptive ; aucune utilisation pré-match sans reconstruction temporelle validée. |
| H3_PROOF | Preuves de disponibilité | Horodatages indépendants, référence de publication, match cible et cutoff | 0 certifiée | Porte bloquante pour l'entraînement historique. |
| ANOMALY | Anomalies et qualité | Clés absentes, nulls, identifiants incohérents, différences de schéma et conflits | Selon rapports d'audit | À conserver comme couche qualité séparée ; jamais convertir automatiquement en valeur sportive. |

## 3. Répartition temporelle connue

### Matchs canoniques

| Saison | Matchs |
|---|---:|
| 2023/24 | 380 |
| 2024/25 | 380 |
| 2025/26 | 380 |
| **Total** | **1 140** |

### Statistiques individuelles

| Saison | Lignes joueur-match | Joueurs distincts signalés | Lignes à 0 minute |
|---|---:|---:|---:|
| 2023/24 | 17 698 | 753 | 5 788 |
| 2024/25 | 17 704 | 765 | 5 817 |
| 2025/26 | 17 775 | 772 | 5 855 |
| **Total** | **53 177** | — | **17 460** |

Valeurs manquantes rapportées : rating 18 070 ; xG individuel 35 627 ; xA individuel 18 154 ; bsd_rating 19 156. Les définitions et fournisseurs ne doivent pas être fusionnés sans audit.

### Statistiques collectives

Les compteurs d'états par saison dans le maître sont conservés comme audit de schéma : valeurs numériques, clés absentes, nulls explicites, booléens, textes et états non renseignés. Les métriques changent entre saisons ; aucune équivalence de métrique n'est présumée.

## 4. Sous-registres et fichiers sources à préserver

### Registres structurés existants

- `data/italie/mercato_global/transfer_occurrences.csv` — occurrences mercato avec provenance ; nettoyage financier des chaînes libres non certifié.
- `data/italie/mercato_global/transfers_unique.csv` — vue de regroupement technique provisoire ; ne remplace pas les occurrences.
- `data/italie/mercato_global/source_manifest.csv` — manifeste des 65 archives récupérées.
- `data/italie/mercato_global/italy_mercato_evidence.jsonl.gz` — justificatifs compressés.
- `data/italie/mercato_global/summary.json` — résumé de récupération.
- `data/italie/mercato_global/recovery_errors.csv` — journal d'erreurs.
- `data/italie/INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv` — index de rattachement des 183 enregistrements avec saison explicite dans leur payload.
- `data/italie/collecte_historique/REGISTRE_SOURCES_OFFICIELLES_2023_2026.csv` — registre de sources officielles à examiner.
- `data/italie/collecte_historique/sources_initiales.csv` — première liste de sources.
- `data/italie/collecte_historique/INVENTAIRE_ARCHIVES_EXISTANTES.md` — inventaire des archives.
- `data/italie/collecte_historique/PLAN_COLLECTE_QUATRE_DOMAINES.md` — protocole de collecte.
- `data/italie/collecte_historique/VALIDATION_SOURCES_ET_COMPOSITIONS.md` — contrôles compositions/sources.
- `data/italie/collecte_historique/EVALUATION_SOURCES_TIERCES_ET_REGLES_VALIDATION.md` — règles d'acceptation des sources.
- `data/italie/RECUPERATION_SAISONS_MATCHS_EQUIPES.md` — réconciliation des saisons et relations.
- `data/italie/AUDIT_334_ENREGISTREMENTS_SANS_SAISON.md` — analyse des enregistrements sans saison.
- `data/italie/SEGMENTATION_REGISTRES_ITALIE.md` — rapport de segmentation des 164 066 enregistrements.

### Archives conservées hors des fichiers CSV/MD

Le maître référence notamment :
- `marque_italienne_archive.zip` : extraction italienne de 164 066 enregistrements, avec JSONL.GZ, manifeste et README.
- `marque_italienne_registres_par_saison.zip` : partitions JSONL.GZ par type et saison.
- Artefacts GitHub Actions d'origine, notamment les archives de file H-3, les lots source et les audits mercato. Le manifeste de sources et les identifiants d'artefacts restent les clés de récupération ; ne pas substituer un fichier dérivé à son archive brute.

## 5. Réserves bloquantes déjà identifiées

1. **Aucune preuve H-3 certifiée** dans l'inventaire décrit par le maître.
2. Les statistiques individuelles et collectives sont principalement post-match ; elles ne prédisent pas le match qui les a produites.
3. Les compositions disponibles couvrent 27 matchs ciblés de 2023/24 seulement ; les objets `unavailable_players` vides ne prouvent aucune absence.
4. Les identifiants d'entraîneur ne démontrent pas les dates d'effet des nominations.
5. Les 9 247 occurrences Bzzoiro ne sont pas 9 247 mouvements certifiés ; les 2 805 lignes squad sont des snapshots/profils.
6. Les 11 777 lignes de la vue dédoublonnée sont une vue technique ; les 275 regroupements ne sont pas des doublons métier prouvés.
7. Les dates `joined` et dates fournisseur ne prouvent pas l'affiliation effective.
8. Une valeur financière subsiste dans une chaîne libre imbriquée `signed_from.detail` des dérivés mercato actuellement décrits. Le nettoyage doit être régénéré et vérifié avant tout export.
9. 160 523 enregistrements de l'extraction initiale n'avaient pas de saison supérieure explicite ; les saisons retrouvées dans les payloads doivent garder leur provenance et ne pas être inférées depuis un chemin.
10. Les métriques et sources xG/rating ne sont pas interchangeables sans dictionnaire de schéma et validation.

## 6. Contrat de préparation avant toute transmission au moteur

Le paquet destiné à l'entraînement devra être construit dans une étape séparée, avec les contrôles suivants :

- Filtrer uniquement Serie A et saisons 2023/24–2025/26 ; exclure amicaux et coupes.
- Relier chaque observation à un identifiant canonique de match, équipe ou joueur ; rejeter ou mettre en quarantaine les orphelins.
- Conserver les valeurs brutes et leur état : `VALUE`, `NULL_EXPLICIT`, `KEY_ABSENT`, `INVALID`, `NOT_APPLICABLE`, `NOT_CHECKED`.
- Conserver fournisseur, fichier, chemin membre, artifact ID, workflow run ID et SHA-256.
- Séparer strictement pré-match, post-match, rétrospectif et données de suivi 2026/27.
- Exiger la preuve H-3 indépendante pour chaque variable et chaque match cible.
- Exclure les cotes, données financières, H2H, amicaux et coupes jusque dans les champs imbriqués et chaînes libres.
- Maintenir les sources métriques distinctes ; aucune conversion ou imputation non documentée.
- Générer un rapport de quarantaine et un manifeste de fichiers avant tout entraînement.
- Le moteur doit refuser le paquet si une variable prédictive ne satisfait pas le contrat H-3.

## 7. Décision

Ce document est un **index classé et un contrat de préparation**, pas le dataset final de features. Il peut être remis au moteur pour qu'il connaisse le schéma, les volumes, les sources et les exclusions, mais il ne doit pas déclencher l'entraînement. Le prochain livrable nécessaire est un paquet machine-readable reconstruit depuis les archives brutes, financièrement assaini, relié aux matchs et filtré selon les preuves H-3. À la date de ce document, le nombre de variables historiques certifiées H-3 est zéro.

Aucun entraînement KTE, aucune écriture Neon, aucun déploiement ni appel API sportive n'est effectué par ce document.
