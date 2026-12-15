# KTE — audit temporel des données historiques

**Statut : mécanisme d'audit implémenté ; aucune certification automatique des sources et aucun entraînement activé.**

## Règle opérationnelle

Pour chaque match cible :

`cutoff_utc = kickoff_utc - 3 heures`

Une variable d'entrée pré-match est admissible à l'audit si sa preuve est certifiée et si `available_at <= cutoff_utc`. La borne exacte des trois heures est acceptée. Toute date inconnue, non timezone-aware, incohérente ou tardive est mise en quarantaine. Le moteur ne déduit jamais un timestamp depuis la date du match et ne transforme pas une marge théorique en preuve de publication.

## Trois rôles distincts

- `pre_match_feature` : donnée utilisée comme variable d'entrée ; preuve de disponibilité au plus tard au cutoff obligatoire.
- `retrospective_fact` : statistique issue d'un match antérieur, utilisable pour le match cible uniquement si le match source est antérieur au match cible et si la statistique était disponible au cutoff. Cela couvre les formes et agrégats historiques sans fuite temporelle.
- `target_label` : résultat du match cible, disponible après le match. Il reste exclusivement une étiquette d'apprentissage/évaluation et n'est jamais une variable d'entrée.

Les résultats finaux d'un match ne peuvent donc pas être utilisés pour prédire ce même match. Ils peuvent alimenter les statistiques rétrospectives des matchs suivants après leur disponibilité documentée.

## Preuves requises

Chaque preuve est attachée à un match cible, une variable et une source, avec :
- `source` et `evidence_ref` non vides ;
- `observed_at` et `available_at` timezone-aware ;
- `certified=true` ;
- pour une statistique historique : `source_match_id` et `source_match_kickoff_utc`.

Le mécanisme refuse les identifiants de match inconnus, les doublons de preuve sur un même match/variable/rôle/source, les matchs source futurs, les timestamps manquants et les timestamps incohérents.

## Rapport d'audit

`audit_historical_data()` produit :
- une décision par match, variable, rôle et source ;
- le cutoff calculé pour chaque match ;
- les statuts `ACCEPTED_FOR_REVIEW`, `LABEL_ONLY` ou `QUARANTINED` ;
- les motifs explicites de quarantaine ;
- des totaux par variable et par motif ;
- une empreinte SHA-256 du rapport.

Le rapport garde `source_references_independently_verified=false` : l'existence d'une référence n'est pas, à elle seule, une vérification indépendante de son contenu. Le statut de passage à l'audit ne vaut donc pas autorisation d'entraînement.

## Sécurité et limites

- Pas d'imputation des dates ou valeurs manquantes.
- Pas de cotes, H2H, amicaux ou coupes dans les lots de championnat.
- Pas de collecte API, réseau, écriture Neon, déploiement ou entraînement dans ce module.
- Le rapport est descriptif et traçable ; la validation indépendante des références sources reste nécessaire.
