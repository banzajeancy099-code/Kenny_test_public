# Kenny — entraînement exploratoire 2023/24

Ce workflow est hébergé dans le dépôt public `Kenny_test_public`.

## Jeux de données requis
Déposer les fichiers certifiés dans les chemins suivants :
- `data/training/2023-24/greece/training_dataset_model.csv`
- `data/training/2023-24/greece/training_dataset_summary.json`
- `data/training/2023-24/italy/training_dataset_model.csv`
- `data/training/2023-24/italy/training_dataset_summary.json`
- `data/training/2023-24/turkey/training_dataset_model.csv`
- `data/training/2023-24/turkey/training_dataset_summary.json`

Ces données ne sont pas encore présentes dans ce dépôt public. Elles doivent être transférées depuis les artefacts existants après contrôle des données et de leur provenance. Ne pas publier de clés, tokens, secrets, URLs de connexion ou fichiers d'environnement.

## Exécution
GitHub Actions → **Kenny 2023-24 First Season Exploratory Training** → Run workflow.

Le Japon est volontairement exclu tant que la correspondance de sa saison civile 2023 avec 2023/24 n'est pas certifiée.

Les rapports portent le statut `EXPLORATORY_NOT_CERTIFIED`. Les scores sont calculés sur l'échantillon d'entraînement lui-même : ils ne représentent pas une performance de validation ou de production. Aucun appel Bzzoiro, odds, accès Neon ou écriture Neon n'est effectué.
