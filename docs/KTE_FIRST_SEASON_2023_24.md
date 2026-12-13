# Kenny — entraînement exploratoire 2023/24

Ce workflow est hébergé dans le dépôt public `Kenny_test_public`.

## Récupération des données

Le workflow récupère automatiquement trois archives d'Actions du dépôt privé `Kenny_football_v4`, avec le secret `OLD_REPO_READ_TOKEN` configuré dans les secrets Actions du dépôt public. Le token doit être limité au dépôt source et à la permission **Actions: Read-only**.

Les archives sources sont filtrées pour ne conserver que la première saison d'entraînement de chaque championnat :
- Grèce, season_id 362 : 240 matchs ;
- Italie, season_id 356 : 380 matchs ;
- Turquie, season_id 2204 : 311 matchs.

Le Japon est volontairement exclu tant que la correspondance de sa saison civile 2023 avec 2023/24 n'est pas certifiée.

Le script `scripts/prepare_first_season_inputs.py` vérifie les volumes, les identifiants uniques, les six phases et les trois classes 1X2, puis retire toutes les colonnes H2H avant la modélisation. L'archive est créée temporairement dans le runner : les données brutes et l'archive source privée ne sont pas copiées dans l'historique Git public.

## Exécution

GitHub Actions → **Kenny 2023-24 First Season Exploratory Training** → Run workflow.

Les rapports portent le statut `EXPLORATORY_NOT_CERTIFIED`. La disponibilité historique pré-coup d'envoi n'est pas certifiée : le tampon de trois heures utilisé par le constructeur ne prouve pas l'heure réelle de publication des données. Les scores calculés sur l'échantillon d'entraînement sont uniquement des diagnostics *in-sample*, pas une performance de validation ou de production.

Aucun appel Bzzoiro, aucune cote, aucun accès Neon ni aucune écriture Neon ne sont effectués. Ne jamais publier de token, secret, URL de connexion ou fichier d'environnement.
