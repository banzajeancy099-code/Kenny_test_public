# Italie — récupération des saisons et contrôle match/équipe

Date de vérification : 2026-12-17  
Dépôt : `banzajeancy099-code/Kenny_test_public`  
Branche : `audit/italy-serie-a-2023-2026-consolidation`

## 1. Sources GitHub vérifiées

La vérification a été menée depuis les artefacts GitHub Actions, sans utiliser la copie de la Bibliothèque ChatGPT.

| Élément | Valeur |
|---|---|
| Artefact consolidé | `kte-h3-pending-data-queue` |
| Artefact ID | `17094639327` |
| Workflow run | `50011002561` |
| SHA-256 ZIP | `934345fd8f4c0ef054156e10ffcf4debff5d50515b0d2ba90745933bb07aa50` |
| Artefact d'audit des métriques | `kte-italy-club-stat-coverage-audit` |
| Artefact ID source | `17045287054` |
| Workflow run source | `49896488398` |
| Fichier contrôlé | `artifacts/italy_club_stat_typed_audit/team_match_field_inventory.csv` |
| SHA-256 du membre source | `ffcf4b1386a49018b8330dd655ca860255b2fb83b292586d14e274540d355e10` |

Le SHA-256 du fichier CSV extrait de l'artefact source correspond exactement au `source_member_sha256` des enregistrements consolidés. Le contrôle ne repose donc pas uniquement sur une copie dérivée de l'archive italienne.

## 2. Résultat principal : saison présente dans le payload

Parmi les 160 194 `DERIVED_AUDIT_RECORD` dont le champ supérieur `season` était nul, **160 189 contiennent une saison explicite dans `payload.season`**.

| Fichier source référencé | Lignes | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|---:|
| `team_match_field_inventory.csv` | 158 840 | 50 920 | 52 440 | 55 480 |
| `match_inventory.csv` | 1 140 | 380 | 380 | 380 |
| `typed_metric_coverage.csv` | 209 | 67 | 69 | 73 |
| **Total récupérable** | **160 189** | **51 367** | **52 889** | **55 933** |

Règle appliquée : la saison est lue dans le champ structuré `payload.season` de chaque ligne. Aucune saison n'est déduite d'un nom de fichier, d'un chemin, d'une date, d'un nom de club ou d'une supposition.

Les cinq autres `DERIVED_AUDIT_RECORD` sont des rapports/pilotes qui ne contiennent pas de saison structurée exploitable. Ils restent non classés.

## 3. Contrôles du registre match/équipe

Le fichier source `team_match_field_inventory.csv` a été relu directement depuis l'artefact GitHub.

- 158 840 lignes.
- 1 140 identifiants de match distincts.
- 380 matchs par saison.
- Chaque match possède exactement deux identifiants d'équipe dans l'inventaire.
- Chaque couple saison/identifiant de match correspond à une entrée de `match_inventory.csv`.
- 0 clé composite dupliquée sur `season + event_id + team_id + metric`.
- 0 ligne d'inventaire d'équipe sans correspondance dans l'inventaire des matchs.
- Nombre de métriques distinctes : 67 en 2023/24, 69 en 2024/25, 73 en 2025/26.

Le registre match contient aussi les dates UTC, les identifiants d'équipes domicile/extérieur et leurs noms. Ces champs servent à établir la relation de registre ; ils ne constituent pas une preuve de disponibilité pré-match.

## 4. Ce qui reste sans saison exploitable

Après la récupération des 160 189 saisons explicites, **334 enregistrements initialement sans saison supérieure restent non classés** :

| Type | Lignes restantes |
|---|---:|
| `DERIVED_AUDIT_RECORD` sans saison dans le payload | 5 |
| `SOURCE_ARCHIVE_RECORD` | 208 |
| `SQUAD_SNAPSHOT` | 60 |
| `TRANSFER_OBSERVATION` | 60 |
| `POST_MATCH_OBSERVATION` | 1 |
| **Total** | **334** |

Les champs numériques d'année présents dans certains payloads d'archives, d'effectifs ou de transferts ne sont pas convertis automatiquement en saisons. Ils restent à examiner avec une preuve de périmètre explicite. Les 145 archives sources sans année structurée restent également non classées.

## 5. Statut d'admissibilité et limites

- Cette opération rétablit une correspondance de saison dans un registre dérivé ; elle ne modifie pas les enregistrements originaux de l'artefact.
- Les 158 840 lignes sont un inventaire typé des valeurs/champs par match et équipe, pas une nouvelle collecte de données fournisseurs.
- Les données post-match, agrégats rétrospectifs et inventaires d'audit ne deviennent pas des prédicteurs parce qu'une saison ou un match est maintenant identifié.
- Les horodatages H-3 et références de preuve restent absents des enregistrements concernés.
- **Certification H-3 : 0.**
- Aucun entraînement KTE, aucune écriture Neon, aucun déploiement, aucun appel Bzzoiro et aucune fusion de PR.

## 6. Suite

1. Garder les originaux intacts.
2. Produire et vérifier l'index dérivé saison/match/équipe via le workflow GitHub.
3. Examiner séparément les 334 enregistrements restants ; ne pas les classer automatiquement.
4. Auditer les métriques et leurs états (valeur numérique, booléen, texte, null ou clé absente) sans remplacer les absences par zéro.
5. Rechercher les preuves H-3 indépendantes avant toute proposition de variable utilisable par KTE.

## 7. Automatisation GitHub de l'index ligne-par-ligne

- Script ajouté : [build_italy_season_match_team_index.py](../../scripts/audit/build_italy_season_match_team_index.py).
- Workflow ajouté : [Build Italy season match team index](../../.github/workflows/build-italy-season-match-team-index.yml).
- Le workflow télécharge l'artefact source immuable `17094639327`, vérifie les volumes attendus et publie un artefact dérivé avec le JSONL.GZ et son manifeste.
- Première exécution observée : [run 50021877134](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50021877134), échouée parce que cette exécution a utilisé l'ancienne option `--zip` alors que le script avait déjà été corrigé pour accepter le dossier extrait.
- Le script et le workflow présents sur la branche ont depuis été corrigés pour utiliser `--source input`. Aucun artefact d'index issu d'une exécution réussie n'est encore confirmé ; ne pas le considérer comme produit.
- Le workflow est également déclenchable manuellement depuis l'onglet Actions avec `workflow_dispatch`.

## 8. Résultat du classement détaillé des 334 lignes

Le décompte de la section 4 décrivait l'état avant le classement individuel. L'audit ultérieur du lot source (run 50011002561, artifact 17094639327) a examiné les 334 lignes et a obtenu :
- 323 saisons uniques attribuées avec preuves ;
- 5 métadonnées multi-saisons ;
- 6 métadonnées sans saison propre ;
- 0 ligne non classée.

Répartition des 323 attributions : 201 en 2023/24, 61 en 2024/25, 61 en 2025/26. Les 140 lignes collectives ont été rattachées à 2023/24 grâce au rapport du run 49342066826 / artifact 16784802194. Les 180 snapshots, transferts et archives de clubs ont été classés par concordance du champ season, du season_label et du chemin d'archive ; les trois fichiers de compétition par leur saison et leur chemin Serie A.

Les 11 autres lignes sont des métadonnées, pas des observations sportives à forcer dans une saison : 5 éléments multi-saisons et 6 éléments DataFC de découverte non saisonnière. Voir REGISTRE_CLASSEMENT_334_SAISONS_ITALIE.csv pour le détail ligne par ligne.

Le classement de saison ne prouve ni une affiliation effective à une date donnée, ni une date légale de transfert, ni une disponibilité pré-match H-3. Certification H-3 : 0. Aucun entraînement, aucune écriture Neon, aucun appel Bzzoiro et aucun déploiement.


## 9. Audit complémentaire des 11 métadonnées restantes

Les 11 lignes sans saison unique ont été examinées dans les artefacts sources :
- 5 sont des métadonnées multi-saisons documentées (journal de collecte historique sur trois saisons ; journal équipe-joueur sur 2024/25 et 2025/26 ; audit typé sur trois saisons ; rapport Football Charts et son journal sur trois saisons).
- 6 sont des traces DataFC non saisonnières : deux copies d'artefacts du même pilote de découverte Serie A, bloqué par HTTP 403, sans jeu de saison récupéré.

Les 5 métadonnées multi-saisons ne doivent pas être dupliquées en fausses observations par saison. Les 6 traces DataFC ne doivent pas recevoir une saison à partir du seul périmètre « Italy / Serie A ». Le rapport Football Charts reste rétrospectif et sans preuve H-3 ; le contrôle typé présente une anomalie de couverture xG 2025/26 (759/760) ; les agrégats équipe-joueur restent exploratoires et rétrospectifs.

Rapport détaillé : AUDIT_COMPLEMENTAIRE_11_METADONNEES_ITALIE.md. Le lot de 334 est maintenant documenté en totalité : 323 attributions à une saison unique + 11 métadonnées qualifiées, 0 ligne non examinée. H-3 reste à zéro ; aucun entraînement, aucune écriture Neon, aucun appel fournisseur supplémentaire ni déploiement.
