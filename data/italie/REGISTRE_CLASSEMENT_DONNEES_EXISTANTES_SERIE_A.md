# Registre de récupération et de classement des données existantes — Serie A

Date de référence : 2026-12-17  
Branche : `audit/italy-serie-a-2023-2026-consolidation`  
Périmètre : Serie A, saisons 2023/24, 2024/25 et 2025/26.  
Mode : inventaire documentaire et classement des sources existantes. Aucune donnée source modifiée.

## 1. Règles de classement

Chaque ressource est classée dans une seule famille principale et reçoit des attributs secondaires :
- **RAW_MATCH** : événement, identité du match, équipes, date et résultat.
- **TEAM_MATCH_POST** : statistiques observées après le match.
- **PLAYER_MATCH** : journal individuel par joueur et match.
- **PLAYER_TEAM_SEASON** : statistiques agrégées joueur-équipe-saison.
- **TRANSFER** : observations de mouvements entre clubs.
- **SQUAD_SNAPSHOT** : instantané d'effectif/profils et rattachement au club.
- **LINEUP_TACTICAL** : composition, formation, positions et éléments tactiques.
- **TEAM_SEASON_RETRO** : agrégats descriptifs rétrospectifs d'équipe.
- **EXTERNAL_RESULT** : résultats externes secondaires.
- **AUDIT_DERIVED** : rapports, index, contrôles, couvertures et données dérivées.
- **TEMPORAL_EVIDENCE** : preuves indépendantes de publication/disponibilité avant le coup d'envoi.

Statut de qualité obligatoire pour chaque champ : `VALUE`, `NULL_EXPLICIT`, `KEY_ABSENT`, `INVALID`, `NOT_APPLICABLE`, `NOT_CHECKED`.  
Statut temporel séparé : `H3_PROVEN`, `POST_MATCH_ONLY`, `RETROSPECTIVE_ONLY`, `PENDING_EVIDENCE`, `UNKNOWN`.

Une copie dérivée ou un second format du même jeu de données n'est pas une source indépendante. Les archives brutes restent immuables. Aucune fusion destructive, suppression de doublons, imputation ou écriture Neon.

## 2. Inventaire des données disponibles

### A. Matchs et résultats — RAW_MATCH

- **1 140 événements JSON** : 380 par saison.
- Référence principale : artefact GitHub Actions `17029916498`, archive `kte-italy-bzzoiro-historical-collection`.
- Copie de récupération : artefact `17084998349`; ses 3 436 chemins JSON communs à l'archive historique ont des contenus identiques après normalisation du préfixe.
- Champs : identifiants d'événement, équipes, métadonnées du match, date, score/résultat et sous-objets associés.
- Classement : données sportives observées; score final classé comme résultat/cible, jamais comme prédicteur du même match.
- Contrôle : les 1 140 événements sont présents, mais l'audit précédent signale un problème de rapprochement d'identifiants entre listes et détails pour 1 137 événements. Ce point doit rester dans le registre des anomalies.

### B. Statistiques collectives par match — TEAM_MATCH_POST

- **2 280 observations équipe-match** : 760 par saison.
- **158 840 lignes typées** dans `team_match_field_inventory.csv`, artefact `17045287054`.
- Clés statistiques distinctes : 67 en 2023/24, 69 en 2024/25 et 73 en 2025/26.
- Métriques recensées : tirs, tirs cadrés/bloqués, possession, passes, passes clés, duels, tacles, interceptions, récupérations, dégagements, grosses occasions, erreurs, gardien, xG et autres métriques selon la saison.
- xG : `xg.actual` présent sur 760/760 observations en 2023/24 et 2024/25, 759/760 en 2025/26. `xg.estimated` est un indicateur booléen et ne doit pas être interprété comme une valeur xG numérique.
- Le CSV typé confirme les valeurs des JSON; il ne constitue pas une collecte indépendante.
- Classement temporel actuel : `POST_MATCH_ONLY`. Les statistiques de fin de match ne sont pas des variables pré-match certifiées.

### C. Journaux individuels — PLAYER_MATCH

- **2 290 fichiers** et **53 177 lignes joueur-match** :
  - 2023/24 : 753 fichiers, 17 698 lignes;
  - 2024/25 : 765 fichiers, 17 704 lignes;
  - 2025/26 : 772 fichiers, 17 775 lignes.
- Chaque journal contient 83 champs. Les paires `(player_id, event_id)` concordent avec les lignes individuelles des 1 140 événements; aucun doublon de paire n'a été signalé.
- Champs présents selon les cas : minutes, apparitions, buts, passes décisives, tirs, tirs cadrés, passes, passes clés, duels, tacles, interceptions, dégagements, récupérations, fautes, cartons, grosses occasions, xG, xA et notes.
- Lacunes documentées : `expected_goals` nul sur 10 794/17 698 lignes en 2023/24, 12 407/17 704 en 2024/25 et 12 426/17 775 en 2025/26. `expected_assists` nul sur 5 999, 6 032 et 6 123 lignes respectivement.
- Classement temporel : observations de match/post-match tant que la disponibilité pré-match n'est pas prouvée.

### D. Agrégats joueur-équipe-saison — PLAYER_TEAM_SEASON

- **60 fichiers JSON**, 20 clubs par saison.
- **2 403 paires joueur-équipe** : 788 en 2023/24, 812 en 2024/25, 803 en 2025/26.
- Agrégats concordants avec les journaux sur les compteurs entiers contrôlés; les métriques décimales peuvent différer par arrondi.
- `avg_rating` nul sur 179 lignes en 2023/24, 186 en 2024/25 et 200 en 2025/26.
- Classement : `RETROSPECTIVE_ONLY`; ces totaux de saison ne doivent pas être rétro-projetés avant chaque match.

### E. Transferts — TRANSFER

- **9 247 lignes brutes** : 2 889 / 2 930 / 3 428 par saison.
- IDs uniques dans le corpus contrôlé.
- 389 groupes de répétitions candidates et 411 lignes excédentaires candidates; toutes les lignes et tous les groupes sont conservés en attente de décision.
- Champs parfois disponibles : joueur, date déclarée, club source/destination, type de mouvement. Des IDs de clubs sont manquants sur certaines lignes.
- Un audit distinct a examiné **4 214 objets arrivée/départ** et n'a détecté aucun champ date-like dans ce sous-ensemble. Ce résultat ne doit pas être généralisé aux 9 247 lignes du corpus transfert : les deux inventaires n'ont pas le même objet ni nécessairement la même représentation.
- Les dates présentes doivent être qualifiées (annonce, enregistrement, date effective). Une date ISO ou un champ `joined` ne prouve pas à lui seul la date effective.
- Classement : `TRANSFER_DATE_SEMANTICS_PENDING`; montants, valeurs marchandes et finances exclus.

### F. Effectifs et affiliations — SQUAD_SNAPSHOT

- **60 snapshots équipe-saison** et **2 531 profils/joueurs examinés** dans l'audit d'affiliation.
- `current_club` concorde avec le club parent du snapshot pour 749 profils; diverge pour 1 782; aucun identifiant `current_club` absent.
- Champ `joined` non vide pour 2 200 profils, mais il s'agit d'un champ de profil courant et non d'une preuve de date effective.
- Les snapshots sont conservés comme provenance d'effectif; ils ne reconstituent pas automatiquement l'affiliation exacte à chaque date historique.

### G. Compositions et tactiques — LINEUP_TACTICAL

- Inventaire antérieur : composition disponible/recensée pour 1 140 événements; contrôle ciblé sur 27 matchs.
- Champs potentiels : titulaires, remplaçants, positions, formation et éléments de position moyenne lorsqu'ils existent dans les payloads.
- La présence d'une composition ne prouve ni sa première heure de publication ni sa confirmation avant le coup d'envoi.
- Classement : données de composition à inventorier champ par champ; `PENDING_EVIDENCE` pour l'heure de première publication. Les systèmes tactiques et changements d'entraîneur ne sont pas encore une chronologie exhaustive.

### H. Statistiques équipe-saison — TEAM_SEASON_RETRO

- **60 fichiers descriptifs club-saison**, 20 clubs par saison, 760 observations équipe-match récapitulées par saison.
- Deux artefacts de runs différents sont des répétitions du même type de collecte, pas deux sources indépendantes.
- Utiles pour contrôles et trajectoires rétrospectives; statut `RETROSPECTIVE_ONLY`.

### I. Résultats externes secondaires — EXTERNAL_RESULT

- Football Charts : 1 140 résultats finaux recensés.
- Pas d'identifiants de match fiables, pas de statistiques détaillées, pas de mi-temps ni d'horodatages de publication.
- Utilisable seulement comme source secondaire à rapprocher prudemment; pas de preuve temporelle.
- DataFC/SofaScore : pilote bloqué HTTP 403, aucune saison exploitable obtenue.

### J. Rapports, index et données dérivées — AUDIT_DERIVED

Le fichier maître `marque_italienne.md` est une extraction documentaire de 164 066 enregistrements étiquetés Italie, et non 164 066 matchs ou observations sportives indépendantes.

Manifest associé :
- 210 `SOURCE_ARCHIVE_RECORD`;
- 1 140 `MATCH_SOURCE_RECORD`;
- 2 351 `POST_MATCH_OBSERVATION`;
- 160 202 `DERIVED_AUDIT_RECORD`;
- 63 `TRANSFER_OBSERVATION`;
- 40 `RETROSPECTIVE_AGGREGATE`;
- 60 `SQUAD_SNAPSHOT`.

Les 160 202 lignes dérivées ne doivent pas être comptées comme données sportives originales. 160 523 enregistrements ont un champ saison nul : ne pas leur attribuer une saison par supposition.

## 3. Artefacts de référence — ne pas additionner les copies

| Ressource | Artefact | Utilité | Traitement |
|---|---:|---|---|
| Collecte historique Bzzoiro | 17029916498 | Matchs, journaux joueurs, transferts | Référence brute |
| Récupération joueur-équipe | 17084998349 | 60 fichiers joueur-équipe et copie de données match | Complément; ne pas compter les copies communes |
| Inventaire typé équipe-match | 17045287054 | Couverture champ par champ | Dérivé de contrôle |
| Agrégats club-saison | 17043497175 / 17043851384 | Descriptif club-saison | Runs répétés, non indépendants |
| Football Charts | 17049769296 | Résultats secondaires | Rapprochement prudent |
| DataFC/SofaScore | 17045228366 / 17046341561 | Tentative de découverte | Échec HTTP 403, non exploitable |

## 4. Ordre de récupération et de classement

1. Préserver et inventorier les archives sources et leurs SHA-256.
2. Extraire un index unique des 1 140 matchs, avec identifiants source, équipes et saison sans inférence.
3. Normaliser l'inventaire équipe-match en états `VALUE/NULL_EXPLICIT/KEY_ABSENT/INVALID/NOT_APPLICABLE`, par saison, match, équipe et métrique.
4. Construire le même registre pour les 53 177 lignes joueur-match, les 83 champs et les clés joueur-match-équipe-saison.
5. Rapprocher les 2 403 paires joueur-équipe et les 60 snapshots sans écraser les divergences.
6. Classer les 9 247 mouvements en dates présentes/absentes et distinguer date annoncée, date d'enregistrement et date effective; maintenir les 389 groupes candidats en quarantaine.
7. Extraire séparément compositions, formations, positions et informations d'entraîneur; ne pas confondre collecte et première publication.
8. Créer un inventaire distinct des blessures, suspensions et absences. Si aucune donnée source n'existe, enregistrer `NOT_FOUND_IN_ARCHIVES_CHECKED`, pas zéro.
9. Produire un registre de provenance et de couverture avec SHA-256, fichier source, chemin JSON/CSV, identifiants, statut de valeur et statut temporel.

## 5. Collecte massive des métriques équipe — opération en cours

Le workflow `kte-italy-serie-a-mass-metric-collection.yml`, run **50081765565**, était encore en cours lors du dernier contrôle. Le préflight a réussi; l'étape de collecte des 1 116 matchs restants était en cours; aucun artefact final n'était encore disponible. Cette collecte est un enrichissement post-match distinct. Ne pas la considérer comme terminée avant disponibilité de l'artefact et contrôle de son rapport.

## 6. Limites et interdictions maintenues

- H-3 certifié : **0**.
- Les données post-match et agrégats rétrospectifs restent exclus des prédicteurs pré-match.
- Les données manquantes restent nulles/absentes selon leur état réel; aucune imputation.
- Aucun odds/cote, bookmaker, H2H, amical, coupe ou donnée financière de mercato.
- Aucune suppression ou fusion destructive des données sources.
- Aucun entraînement KTE, aucune écriture Neon, aucun déploiement et aucune promotion en production.

## 7. Livrable attendu de la phase suivante

Un registre machine-readable CSV/JSON contenant une ligne par entité et métrique avec au minimum :
`season,event_id,team_id,player_id,metric,source_artifact,source_path,value_state,temporal_state,source_hash,duplicate_group,notes`.

Ce registre sera construit depuis les archives réellement récupérées, pas à partir des seuls totaux documentaires. Les doublons inter-artefacts seront reliés par provenance, jamais additionnés comme nouvelles observations.
