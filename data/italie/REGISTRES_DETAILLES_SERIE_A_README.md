# Registres détaillés Serie A — inventaire et mode d'emploi

Périmètre : saisons 2023/24, 2024/25 et 2025/26.
Sources d'archive : artefacts GitHub Actions 17029916498, 17084998349 et 17045287054.

Le paquet CSV associé contient les extractions normalisées suivantes :

| Fichier | Contenu | Volume |
|---|---|---:|
| `match_inventory.csv` | Inventaire canonique des événements | 1 140 matchs |
| `team_match_field_inventory.csv` | Matrice typée match-équipe-métrique avec état de champ | 158 840 lignes |
| `typed_metric_coverage.csv` | Couverture des métriques par saison | 209 lignes métrique-saison |
| `player_match_index.csv` | Journaux individuels match par match | 53 177 lignes |
| `player_team_season.csv` | Agrégats joueur-équipe-saison | 2 403 lignes |
| `transfers_sanitized.csv` | Mouvements de joueurs, sans champs financiers | 9 247 lignes |
| `matches_index.csv` | Index secondaire depuis les enveloppes JSON brutes | 1 140 fichiers source |
| `register_summary.csv` | Synthèse par saison | 3 lignes |

## Règles

- Les valeurs nulles explicites, les clés absentes et les zéros restent distincts.
- Les journaux joueur-match et les statistiques équipe-match sont post-match.
- Les agrégats joueur-équipe-saison sont rétrospectifs.
- Les dates de transfert sont des dates déclarées, non certifiées comme dates effectives.
- Les champs financiers sont exclus des registres dérivés.
- Les copies des mêmes événements entre archives ne sont pas additionnées.
- Aucun H-3 n'est certifié par ces archives.
- Aucun odds/cote, bookmaker, H2H, match amical ou coupe n'est inclus.
- Ce travail n'entraîne aucun modèle et n'écrit rien dans Neon.

Les CSV constituent une couche d'indexation dérivée. Les JSON sources et leurs archives restent les données brutes de référence.
