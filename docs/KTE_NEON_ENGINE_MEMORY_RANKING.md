# Connexion Neon des moteurs KTE — mémoire, classement et histoire

## Portée et garde-fous
Cette couche est destinée exclusivement à la branche Neon KTE dédiée et à la branche GitHub `kte-training-engines-test`. Elle ne modifie ni la production, ni le dépôt privé. Elle ne lance aucun entraînement et ne collecte aucune API.

Les moteurs restent indépendants par championnat. Un moteur ne peut pas enregistrer une observation provenant d'un autre championnat. Les cotes sont interdites. Les données non certifiées restent explicitement non certifiées.

## Stockage Neon
La migration `migrations/20261216_kte_engine_memory_ranking.sql` crée :
- `kte_engine_registry` : identité et périmètre d'un Kenny ;
- `kte_engine_snapshots` : instantanés versionnés et manifeste des preuves ;
- `kte_engine_scores` : métriques d'évaluation traçables ;
- `kte_engine_rankings` : classement par championnat et période ;
- `kte_engine_story_events` : chronologie narrative liée aux preuves ;
- `kte_engine_ranking_board` : vue qui ne montre que les classements certifiés.

Le schéma a été appliqué à la branche Neon `kte-training-writes-only-20261215`. Aucune ligne métier n'a été insérée.

## Adaptateur
`src/kenny/kte/neon_memory_store.py` reçoit une connexion DB-API déjà authentifiée. Il n'ouvre pas lui-même de connexion et ne lit aucun secret. Il permet d'enregistrer explicitement un moteur, de persister un snapshot et ses événements d'histoire, et de lire le classement certifié ou la chronologie.

L'appelant reste responsable de fournir une connexion à la branche dédiée. L'enregistrement d'un snapshot vérifie le périmètre championnat et le manifeste d'observations admissibles avant écriture.

## Classement
Aucun score composite arbitraire n'est calculé. Le classement public exige des lignes certifiées dans `kte_engine_rankings` et un moteur au statut `certified`. Les métriques sont conservées séparément dans `kte_engine_scores`, avec méthode, période, taille d'échantillon et références de preuves.

Tant qu'une évaluation hors-échantillon certifiée n'existe pas, le Kenny reste « en attente de certification » et n'apparaît pas comme premier ou dernier.

## Histoire
Les événements racontent la création de mémoire, les nouvelles preuves, les corrections, les tendances, les évaluations et les changements de classement. Chaque événement porte une date et des références de preuve. Une proximité avec un changement d'entraîneur ou d'effectif n'est jamais présentée comme une causalité.

## État d'activation
Le schéma Neon est prêt. L'adaptateur est un composant logiciel, pas un déclencheur automatique : aucun moteur n'a encore été enregistré, aucun snapshot n'a été envoyé, et aucune évaluation ni entraînement n'a été lancé. La connexion applicative devra être configurée avec une chaîne dédiée à la branche KTE, jamais la production.
