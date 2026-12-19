# KPE — Kenny Player Evaluation

## Objectif
Évaluer chaque joueur selon les tâches de son rôle réel, match par match. Le moteur sépare l'exécution des tâches, l'efficacité, la régularité descriptive et le contexte. Il ne réduit pas la performance à un total de statistiques ni à une note globale.

## Architecture v0.2.0 — branche d'amélioration isolée
Le moteur lit un contrat de données normalisé :
- `players.csv` : `player_id,name,position`
- `appearances.csv` : `player_id,match_id,date,competition,opponent,minutes,started,role,team_id,source_url,observed_at`
- `player_match_stats.csv` : `player_id,match_id` et métriques disponibles.

Le rôle match-level (`role`, `role_override` ou `tactical_role`) est prioritaire. À défaut, la position générale du fournisseur est conservée comme approximation et le rapport exige une revue du rôle. Une position fournisseur ne devient jamais silencieusement une fonction tactique confirmée.

## Familles de rôles
- Gardien.
- Défenseur central, central gauche/droit.
- Latéral et piston.
- Milieu défensif.
- Milieu relayeur/central.
- Milieu offensif.
- Ailier.
- Second attaquant.
- Avant-centre.

Les indicateurs affichés sont propres à la famille de rôle. Les profils sont des tableaux d'indicateurs, pas un score composite. Les comparaisons et percentiles ne seront ajoutés qu'avec une population de référence homogène (même rôle, compétition, saison et définition de métrique).

## Dimensions de l'évaluation
1. **Exécution** : présence et volume des actions qui correspondent aux tâches du rôle.
2. **Efficacité** : taux de réussite calculés uniquement si numérateur et dénominateur sont présents et valides.
3. **Régularité** : dispersion match par match, uniquement à partir d'au moins cinq observations. Cette régularité descriptive n'est pas une mesure de fiabilité test-retest.
4. **Contexte** : possession, état du score, formation, domicile/extérieur et force adverse, uniquement si les champs sont fournis et traçables.

Les volumes, les taux et les statistiques par 90 minutes sont séparés. Les métriques de comptage peuvent être normalisées par 90 minutes ; les taux ne sont pas multipliés par 90.

## Qualité et règles de calcul
- Une donnée absente reste absente/null ; elle n'est jamais convertie en zéro.
- La couverture de chaque métrique indique le nombre de matchs observés et le pourcentage de couverture.
- Les lignes à 0 minute, minutes manquantes ou minutes invalides ne participent pas aux échantillons de performance ; elles sont signalées dans le rapport.
- Les doublons de joueurs, d'apparitions ou de statistiques sont signalés et bloquent le statut de qualité propre.
- Les statistiques sans apparition correspondante et les apparitions sans identité connue sont signalées.
- Les taux ne sont pas calculés lorsque le dénominateur est absent ou nul.
- Aucun score global, classement inter-postes ou percentile n'est produit sans groupe de comparaison valide.

## Limite d'intégration API-Football
La collecte brute API-Football est stockée dans `data/player_evaluation/external/apifootball_genoa_2023_24/`. Son schéma brut (`player_match_stats_raw.json`) n'est pas encore le contrat CSV normalisé attendu par ce moteur. Un adaptateur explicite et testé doit transformer les payloads bruts vers les trois CSV ci-dessus, en conservant les IDs source, la date d'observation, la provenance et les nulls. Ne pas lancer le moteur directement sur le JSON brut ni assimiler automatiquement `games.position` à un rôle tactique.

## Périmètre et garde-fous
- API-Football uniquement pour la phase actuelle ; Bzzoiro n'est pas une source active de KPE.
- Serie A 2023/24 de Genoa : 38 matchs dans le pilote, championnat seulement ; les coupes restent séparées.
- Amicaux exclus.
- Aucun odds/cotes, aucun H2H.
- Aucun remplissage de métriques absentes.
- Aucune écriture Neon, aucun entraînement KTE, aucun déploiement dans cette branche d'audit.

## Statut
Cette branche améliore la logique descriptive et ajoute des tests unitaires. Elle ne certifie pas encore le moteur sur l'archive API-Football brute. La certification attend l'adaptateur, les contrôles de provenance et de rôle match par match, les rapprochements lineups/events et les tests sur les données réelles.
