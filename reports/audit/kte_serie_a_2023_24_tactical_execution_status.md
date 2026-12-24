# KTE — Exécution tactique Serie A 2023/24 : état réel et plan de complétion

**Branche :** `kte-training-engines-test`  
**Périmètre prioritaire :** 20 clubs, 380 matchs, Serie A 2023/24.  
**Comparaison :** 2024/25 et 2025/26, gardées séparées par saison.  
**Statut :** `EXISTING_DATA_REUSED — EVENT_COVERAGE_INCOMPLETE — NO_TRAINING`.

## 1. Compositions, formations et positions : déjà exploitées

Les audits archivés établissent les éléments suivants :

- 380/380 matchs de Serie A 2023/24 ont une disponibilité de composition confirmée et une réponse de composition sauvegardée.
- Sur les trois saisons 2023/24–2025/26 : 1 140/1 140 statuts de composition confirmés, 53 102 entrées joueurs rapprochées sans ID non résolu après crosswalk, et une anomalie du XI de Monza 2024/25 corrigée dans un registre séparé à partir du bulletin officiel.
- Le pont des positions moyennes couvre 11 865/11 910 apparitions avec minutes en 2023/24 (99,62 %). Les positions restent des observations moyennes post-match.
- Le classificateur KPE a produit des profils de sous-rôles sur les trois saisons. La confiance et les limites des remplaçants sont corrigées dans la revue externe ; les rôles inférés ne sont pas des positions officielles.
- Les profils statistiques de club et les profils par phase existent déjà pour les 20 clubs de 2023/24. Ils sont descriptifs post-match, pas des variables pré-match certifiées.

**Décision :** ne pas relancer la collecte des compositions ni des positions moyennes pour 2023/24. Réutiliser les artefacts existants et garder les cas non classés / faibles explicitement visibles.

## 2. Événements horodatés : couverture réelle

L'archive événementielle Bzzoiro contient actuellement 10 fichiers match par saison, pas 380 :

| Saison | Matchs avec fichier événementiel | Matchs à compléter |
|---|---:|---:|
| 2023/24 | 10/380 | 370 |
| 2024/25 | 10/380 | 370 |
| 2025/26 | 10/380 | 370 |

Pour les 10 matchs déjà capturés de 2023/24 : 202 incidents et 434 entrées de commentaire. Les rapports 2024/25 et 2025/26 indiquent respectivement 206/458 et 194/440. Ces volumes ne prouvent pas que chaque type d'événement ou chaque minute est présent dans chaque match.

Le collecteur versionné demande les sous-ressources historiques `event_detail`, `incidents`, `commentary`, `heatmaps` et `availability`. La capture est incrémentale : les fichiers déjà présents sont sautés, sauf option `--force`.

## 3. Coordonnées : ne pas confondre heatmaps et actions

L'audit et le collecteur précisent explicitement :

- Les heatmaps représentent des positions de touches / zones d'activité des joueurs ; elles ne sont pas des coordonnées de passes.
- Elles ne sont pas non plus des coordonnées d'événements de récupération.
- Les coordonnées individuelles de passes et de récupérations ne sont pas collectées par les sous-ressources REST historiques documentées.
- `websocket_plus` est seulement un indicateur de disponibilité ; les rapports actuels comptent 0 match websocket_plus sur les 10 capturés dans chacune des trois saisons.

**Décision :** les passes et récupérations géolocalisées ne peuvent pas être fabriquées à partir des heatmaps. Il faut un flux d'actions dédié et une preuve de disponibilité par match, ou conserver ces mesures comme indisponibles.

## 4. Ce que KTE peut reconstruire maintenant

| Analyse | Données actuelles | Statut |
|---|---|---|
| Formation de départ et profils de rôle | Compositions + positions moyennes | Exploratoire, exploitable descriptivement |
| Profil statistique des 20 clubs | Stats équipe, joueurs, phases | Déjà produit, post-match |
| Timeline buts/cartons/changements | Incidents/commentaires | Seulement 10 matchs par saison actuellement |
| Réaction au score | Timeline + statistiques par état de score | Partielle ; dépend de la couverture événementielle et des champs réels |
| Transitions récupération → progression → tir | Coordonnées/actions horodatées | Non démontrées |
| Pressing / PPDA | Séquences de passes adverses et actions défensives | Non calculable de façon fiable actuellement |
| Hauteur / compacité du bloc | Tracking ou positions événementielles synchronisées | Non démontrées |

Les agrégats de tirs, passes, tacles, interceptions, récupérations, dégagements, possession, xG et positions moyennes permettent de décrire les tendances. Ils ne suffisent pas à prouver un pressing, une hauteur de bloc ou une transition.

## 5. Ordre d'exécution recommandé

1. **Réutilisation offline :** joindre les 380 compositions, 760 observations d'équipe, positions moyennes et profils KPE 2023/24 aux 380 identifiants de match ; vérifier les identités domicile/extérieur, les doublons et les dénominateurs.
2. **Profils des 20 clubs :** publier une matrice club × formation × phase, avec minutes / apparitions couvertes, confiance du rôle, possession, tirs, xG, passes, interceptions et récupérations. Ne pas transformer des volumes en étiquettes de style sans preuve.
3. **Complétion des timelines :** collecter les 370 matchs événementiels manquants de 2023/24 via le collecteur incrémental. Avant toute exécution live : contrôler le quota Bzzoiro et faire un test borné ; arrêt immédiat sur HTTP 429. Puis étendre aux deux autres saisons.
4. **Validation sémantique :** inspecter les schémas réels des incidents/commentaires ; distinguer buts, cartons, substitutions, périodes, événements sans minute et doublons ; conserver la source et le texte brut.
5. **Transitions et pressing :** ne calculer ces métriques que si un fournisseur confirme des actions individuelles horodatées et coordonnées, avec équipes/joueurs et orientation de terrain cohérentes. Sinon produire un statut `NOT_AVAILABLE`, pas une estimation présentée comme observée.
6. **Adaptations au score :** après complétion des timelines, segmenter les statistiques disponibles par état du score et avant/après événements, en signalant les limites d'échantillon et sans prétendre à une causalité.

## 6. Garde-fous

- Aucune cote, aucun H2H, aucun match amical ou match de coupe.
- Aucune imputation des valeurs manquantes à zéro.
- Données post-match séparées des variables pré-match ; aucun contournement du cutoff H-3.
- Aucun entraînement prédictif, aucune écriture Neon, aucun déploiement.
- La collecte API live n'est pas déclarée exécutée dans ce rapport. Les 370 événements manquants par saison restent à récupérer.
- La priorité est la Serie A 2023/24 ; les saisons ultérieures restent des partitions séparées.

## Sources internes

- `reports/audit/italy_serie_a_aggregates_lineups_role_bridge_2023_2026.md`
- `reports/audit/italy_serie_a_tactical_event_coverage_2023_2026.md`
- `reports/kpe/serie_a_tactical_external_validation_2023_2026.md`
- `reports/kpe/serie_a_tactical_subroles_2023_2026.md`
- `reports/kte/serie_a_club_statistical_profiles_2023_2026.md`
- `reports/kte/serie_a_club_phase_statistics_2023_2026.md`
- `scripts/collect_bzzoiro_event_level_data.py`
- `data/raw/bzzoiro_event_level/italy_serie_a/*/season_report.json`
