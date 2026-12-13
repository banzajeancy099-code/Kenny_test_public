# Kenny — entraînement exploratoire 2023/24

Ce workflow est hébergé dans le dépôt public `Kenny_test_public`.

## Archive de données attendue

Déposer l'archive contrôlée à cet emplacement :

`data/training/2023-24/kte_2023_24_curated_no_h2h.zip`

Le workflow extrait l'archive et vérifie le manifeste avant les jobs d'entraînement. Elle contient uniquement les matrices `training_dataset_model.csv` et leurs résumés pour :
- Grèce, saison_id 362 : 240 matchs ;
- Italie, saison_id 356 : 380 matchs ;
- Turquie, saison_id 2204 : 311 matchs.

Les variables H2H ont été retirées. Le Japon est volontairement exclu tant que la correspondance de sa saison civile 2023 avec 2023/24 n'est pas certifiée.

Ne pas publier les archives brutes, les clés, tokens, secrets, URLs de connexion ou fichiers d'environnement.

## Exécution

GitHub Actions → **Kenny 2023-24 First Season Exploratory Training** → Run workflow.

Les rapports portent le statut `EXPLORATORY_NOT_CERTIFIED`. La disponibilité historique pré-coup d'envoi n'est pas certifiée : le tampon de trois heures utilisé par le constructeur ne prouve pas l'heure réelle de publication des données. Les scores calculés sur l'échantillon d'entraînement sont uniquement des diagnostics *in-sample*, pas une performance de validation ou de production.

Aucun appel Bzzoiro, aucune cote, aucun accès Neon ni aucune écriture Neon ne sont effectués.
