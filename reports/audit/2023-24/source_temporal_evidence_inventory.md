# KTE — inventaire des preuves temporelles sources 2023/24

**Date de vérification : 2026-12-15**  
**Statut : SOURCES RETROUVÉES — DISPONIBILITÉ PAR MATCH NON CERTIFIÉE**

## Sources primaires récupérées

Les trois archives originales ont été récupérées en lecture seule depuis les artefacts GitHub Actions du dépôt privé `banzajeancy099-code/Kenny_football_v4`. Aucun fichier source n'a été modifié.

| Championnat | Artifact ID | Saison ciblée | Matchs | Saisons présentes dans l'archive |
|---|---:|---:|---:|---|
| Grèce — Stoiximan Super League | 16506505694 | 362 | 240 | 362: 240 ; 363: 236 ; 364: 236 |
| Italie — Serie A | 16505049568 | 356 | 380 | 356: 380 ; 357: 380 ; 358: 380 |
| Turquie — Trendyol 1. Lig | 16505505500 | 2204 | 311 | 2204: 311 ; 2203: 384 ; 2202: 385 |

Chaque archive contient `training_dataset.csv`, `training_dataset_model.csv`, `training_dataset_summary.json`, `imputation_parameters.json` et `excluded_events.json`. L'analyse KTE utilise le CSV brut et conserve ses valeurs nulles ; la matrice pré-imputée n'est pas une preuve de disponibilité.

## Empreintes SHA-256 des originaux téléchargés

| Championnat | ZIP source SHA-256 | CSV brut SHA-256 |
|---|---|---|
| Grèce | `ef916c2db7cb5723b9cf75247639db9d4d526674426f27cbb4540d53e0c8bb05` | `b04b143af024ad798102a9efb751f38f053e759d28ac3019551b113de67e6fea` |
| Italie | `02f000f8ad0edb9e817bac820f8eb312ebd7150406ae37b353666dc21a9d3f0a` | `05e76f500b9b2235cd024e587c8295dd275d2834d7da5ca7b11e9ade3571b02b` |
| Turquie | `68cf850c1bb643bf1dcbadf4e330fbf3c9ccfef4e9b58647d485370564dcb974` | `80ba65c7ddcbd67e40023f8fcd5fa3eee47151a66a38617401aee6571a49c19d` |

## Examen des horodatages

- Les trois CSV bruts ont chacun 73 colonnes.
- Aucun nom de colonne ne correspond à un horodatage de publication, d'observation, de disponibilité, de collecte, de création ou de mise à jour.
- Le champ `temporal_cutoff` vaut partout `prior_results_available_at_least_3h_before_kickoff`. C'est une chaîne déclarative et non une date ISO ou une preuve attachée à un événement.
- Le résumé source indique `historical_result_availability_buffer_hours = 3`, `features_rebuilt_from_prior_finished_matches_only = true`, `same_kickoff_results_excluded = true`, `post_match_fields_used = false`, `odds_used = false`, `database_written = false` et `training_started = false`.
- Ces drapeaux documentent la méthode déclarée de construction ; ils ne fournissent pas le journal de publication ni le journal d'observation de chaque valeur.

Les métadonnées de création des artefacts privés (created_at/updated_at de GitHub Actions) n'ont pas été récupérées dans cette inspection. Même si elles l'étaient, elles dateraient la production de l'archive, pas la publication de chaque feature avant chaque match.

## Décision par type de preuve

| Élément | Décision | Motif |
|---|---|---|
| Archives originales et empreintes | Vérifiées comme fichiers récupérés | ZIP et CSV lisibles, SHA-256 calculés |
| Identité des lots et volumes de saison | Vérifiés | Saisons et effectifs conformes |
| Règle de buffer de 3 heures | Déclarée par la source | Pas un horodatage événementiel |
| Historique des matchs antérieurs | Décrit par le résumé de génération | À rapprocher des événements sources et transformations |
| Publication/availability par match-variable | Absente | Aucun timestamp ni log probant |
| Observation par match-variable | Absente | Aucun timestamp ni log probant |
| Certification des variables pré-match | Refusée | Preuve temporelle primaire manquante |

## Conséquence sur les registres

Les registres par match restent au format canonique v1, avec 240, 380 et 311 événements respectivement. Aucun `available_at` ou `observed_at` n'a été inventé. Les variables candidates restent en quarantaine tant que les journaux sources originaux ou des captures horodatées vérifiables ne sont pas retrouvés.

**Aucune variable n'est actuellement admissible à l'entraînement. Aucun entraînement, aucune écriture Neon, aucun déploiement ni aucune collecte API supplémentaire n'ont été effectués.**
