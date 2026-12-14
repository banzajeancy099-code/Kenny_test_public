# Kenny KTE — registre de récupération des audits temporels

Date de vérification : 2026-12-14

## Résultat de récupération

Les sources vérifiées sont le dépôt privé `Kenny_football_v4` (branche `main`), le dépôt public `Kenny_test_public`, les quatre runs publics cités et les artefacts Actions disponibles dans la première page de l'API.

### Preuves effectivement retrouvées

1. Dans `Kenny_football_v4`, `kenny_training/validation/temporal_split.py` sépare les lignes par dates distinctes, conserve les lignes d'un même match ensemble et vérifie l'absence de match partagé entre train et test.
2. `kenny_training/validation/dataset_checks.py` vérifie les identifiants, les dates sans heure, les dates invalides et les dates incohérentes d'un même match.
3. `kenny_training/validation/pipeline.py` impose le contrôle qualité avant le split.
4. Ces modules ne contrôlent pas l'heure exacte du coup d'envoi, l'heure de disponibilité de chaque feature, ni une marge de trois heures. Ils ne prouvent donc pas la disponibilité pré-match de chaque variable.

### Runs publics vérifiés

| Run | Commit | Résultat observé |
|---|---|---|
| 49133626250 | `a459d5fb616ccf4f9361fd1db5113ce13efdaee8` | Échec : CSV Grèce absent du dépôt public au moment du run. |
| 49139555532 | `2e82c826630d211eaa9667e366fe19f704eca8ec` | Échec : téléchargement des artefacts privés du dépôt source renvoyait HTTP 404. Aucun entraînement démontré. |
| 49267143070 | `8d81ebd36dbb21d4946a3f21b8d23e0a989c05ef` | Échec : archive ZIP attendue absente au chemin référencé. |
| 49270615038 | `03b9e1892bb14bfbee1afc3ba3da81c9210d1cb0` | Succès de validation structurelle de l'archive 931 lignes ; pas de certification temporelle et pas d'entraînement. |

### Règle des trois heures

Le contexte de travail antérieur rapporte qu'une marge de trois heures avant le coup d'envoi a été utilisée dans un audit. Cependant, aucun rapport, identifiant de run, commit, artefact ou matrice de features démontrant cette règle n'a été retrouvé dans les fichiers et artefacts examinés ici. Cette règle est donc consignée comme décision historique à retrouver, pas comme preuve de certification applicable aux 931 lignes.

## Applicabilité aux 931 matchs 2023/24

| Élément | État |
|---|---|
| Volume et périmètre : Grèce 240, Italie 380, Turquie 311 | Vérifié par le validateur du lot public |
| Absence de colonnes H2H et de cotes dans l'archive | Vérifiée par le validateur du lot public |
| Séparation chronologique par date dans le code historique | Code retrouvé, mais aucune preuve d'exécution sur ces 931 lignes |
| Marge de 3 heures appliquée à chaque variable | Non démontrée par les artefacts récupérés |
| Timestamp pré-match par feature et par match | Non démontré |
| Certification temporelle des 931 lignes | NON CERTIFIÉE |

## Décision

Ne pas répéter le contrôle structurel déjà réussi au run `49270615038`. Réutiliser les contrôles historiques de dates/splits comme éléments de méthode, mais ne pas les confondre avec une preuve de disponibilité des features avant coup d'envoi.

Le prochain travail doit être ciblé sur la récupération du rapport exact de l'audit « trois heures » (run, commit ou fichier source d'origine). Si cette preuve est retrouvée, vérifier sa portée par source, champ, transformation et saison avant de la rattacher aux 931 matchs. Les champs non couverts seulement seront marqués à certifier.

**Statut : HISTORICAL_AUDIT_PARTIALLY_RECOVERED — TEMPORAL_CERTIFICATION_NOT_ESTABLISHED.**
