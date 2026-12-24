# Audit des agrégats saisonniers joueurs — Serie A 2024/25 et 2025/26

**Statut :** READ_ONLY_ARTIFACT_AUDIT — EXPERIMENTAL_RAW_CAPTURE.
**Artifact :** `kte-italy-team-player-stats-recovery`, ID `17039559991`, workflow run `49889088657`.
**SHA-256 annoncé par GitHub :** `54d4c67cfad5e910be8a9e1a4d67429eb88491a91ce968db2e9bcad207f5a1ce`.

## Résultats vérifiés

| Saison | Fichiers | IDs équipes distincts | Lignes joueurs saison | Fichiers vides | Count conforme au tableau |
|---|---:|---:|---:|---:|---:|
| 2024/25 | 20/20 | 20/20 | 812 | 0 | 20/20 |
| 2025/26 | 20/20 | 20/20 | 803 | 0 | 20/20 |
| **Total** | **40/40** | **40/40** | **1 615** | **0** | **40/40** |

Les 40 fichiers sont des JSON lisibles. Chaque fichier contient un tableau `player_season_stats`, un `team_id`, un `season_id`, un champ `count` cohérent avec le nombre de lignes et le statut `experimental_raw_capture`. Les 20 IDs d'équipe sont uniques dans chaque saison.

## Limite 2023/24

L'artifact inspecté ne contient aucun fichier d'agrégat saisonnier 2023/24. Le rapport de collecte historique évoquait 20 réponses déjà enregistrées, mais elles ne sont pas présentes dans cet artifact de reprise. Il faut retrouver leur emplacement ou leur artifact d'origine avant tout nouvel appel Bzzoiro. Aucune collecte API n'a été lancée pendant cet audit.

## Garde-fous

Cet audit vérifie l'intégrité structurelle, pas la validité sémantique de chaque métrique, la complétude des joueurs ni la certification des postes. Ces données saisonnières ne remplacent pas les 53 177 lignes joueur-match et ne prouvent pas la disponibilité pré-match H-3. Aucun odds/cote, H2H, imputation, entraînement prédictif, écriture Neon ou déploiement.
