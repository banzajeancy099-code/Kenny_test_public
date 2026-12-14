# Kenny — données historiques 2023/24 (validation uniquement)

Le dossier contient une archive préparée à partir des artefacts originaux de `Kenny_football_v4`.

## Périmètre exact

- Grèce — season_id `362` — 240 matchs.
- Italie — season_id `356` — 380 matchs.
- Turquie — season_id `2204` — 311 matchs.
- Total : **931 matchs**, avec identifiants d'événement uniques dans chaque championnat.

L'archive `kte_2023_24_curated_no_h2h_no_odds.zip` contient, pour chaque championnat :
- `training_dataset_model.csv` filtré sur la saison exacte ;
- `training_dataset_summary.json` avec volumes, phases, cibles, empreinte SHA-256 et garde-fous ;
- un `manifest.json` global.

## Nettoyage et contrôles

Toutes les colonnes contenant `h2h` ont été retirées, y compris `source_h2h_used`. Les archives sources ne contenaient aucune colonne de cote, bookmaker ou marché ; le validateur vérifie aussi leur absence dans les fichiers reconstruits.

Les valeurs cibles sportives restent présentes comme labels. Elles ne sont pas des variables d'entrée. Les fichiers conservent la cible `target_over_2_5` ainsi que les champs de résultat d'origine.

## Workflow attendu

Le workflow **Kenny 2023-24 Curated Data Validation (No Training)** :
1. vérifie l'intégrité du ZIP ;
2. vérifie exactement les trois CSV et trois résumés JSON ;
3. vérifie les 931 lignes, les IDs uniques, les six phases et les labels ;
4. vérifie l'absence de H2H et de cotes ;
5. publie un rapport JSON comme artefact Actions.

**Il ne lance aucun entraînement.** Le document maître garde les blocages avant entraînement actifs : disponibilité temporelle pré-coup d'envoi non certifiée, et audit complet des features/splits requis. Le statut reste `EXPLORATORY_NOT_CERTIFIED`.

Aucun appel Bzzoiro, aucune cote, aucun accès ou écriture Neon, aucun déploiement.
