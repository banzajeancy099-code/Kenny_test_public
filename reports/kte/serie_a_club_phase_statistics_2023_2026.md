# Profils statistiques par phase — Serie A 2023/24–2025/26

**Statut :** EXPERIMENTAL_DESCRIPTIVE_POST_MATCH_NOT_CERTIFIED  
**Source :** archive Bzzoiro `kte-italy-bzzoiro-historical-collection`, run `49833693697`, artifact `17029916498`.  
**Périmètre :** 1 140 matchs, 60 couples club-saison, 360 couples club-saison-phase, 2 280 observations équipe domicile/extérieur.  
**Aucune collecte API supplémentaire effectuée.**

## 1. Méthode

Chaque match est rattaché à sa journée de championnat et chaque équipe à une phase :

| Phase | Journées | Matchs par club |
|---|---:|---:|
| P1 | J1–J3 | 3 |
| P2 | J4–J9 | 6 |
| P3 | J10–J19 | 10 |
| P4 | J20–J24 | 5 |
| P5 | J25–J34 | 10 |
| P6 | J35–J38 | 4 |

Les moyennes sont calculées à partir des statistiques équipe du match, séparément pour domicile et extérieur puis regroupées par club. Les 13 indicateurs contrôlés sont possession, tirs, tirs cadrés, xG, passes, précision des passes, tacles, interceptions, récupérations, dégagements, entrées dans le dernier tiers, corners et fautes. Les 360 groupes ont des valeurs non nulles pour ces 13 métriques dans les enveloppes analysées.

Les petits échantillons P1 (3 matchs) et P6 (4 matchs) imposent de ne pas surinterpréter les variations. Les phases ne sont pas toutes de même longueur. Les changements d'adversaires, les matchs à domicile/extérieur et l'état du score ne sont pas neutralisés.

## 2. Évolutions observées entre P1 et P6

Les écarts ci-dessous sont des variations de moyennes par match entre les trois premières et les quatre dernières journées, et non des tendances causales.

### 2023/24

| Indicateur | Plus fortes hausses | Plus fortes baisses |
|---|---|---|
| Possession | Inter +12,83 pts ; Genoa +9,50 ; Milan +8,92 | Salernitana −12,58 ; Udinese −7,58 ; Juventus −6,58 |
| Tirs | Milan +8,83 ; Frosinone +8,08 ; Verona +5,58 | Napoli −5,25 ; Bologna −5,08 ; Lecce −4,83 |
| xG | Verona +1,13 ; Cagliari +0,96 ; Milan +0,90 | Napoli −0,83 ; Inter −0,77 ; Juventus −0,51 |
| Dégagements | Roma +14,08 ; Sassuolo +7,83 ; Udinese +7,75 | Verona −15,08 ; Genoa −8,42 ; Lazio −5,92 |

### 2024/25

| Indicateur | Plus fortes hausses | Plus fortes baisses |
|---|---|---|
| Possession | Empoli +13,92 pts ; Udinese +11,50 ; Napoli +9,92 | Roma −12,00 ; Cagliari −11,92 ; Bologna −8,17 |
| Tirs | Udinese +5,42 ; Lazio +4,17 ; Torino +3,58 | Lecce −6,25 ; Napoli −5,92 ; Cagliari −4,75 |
| xG | Monza +0,61 ; Fiorentina +0,42 ; Juventus +0,35 | Empoli −0,68 ; Bologna −0,68 ; Napoli −0,58 |
| Dégagements | Juventus +15,92 ; Lecce +14,75 ; Verona +12,67 | Empoli −5,58 ; Torino −4,67 ; Parma −3,83 |

### 2025/26

| Indicateur | Plus fortes hausses | Plus fortes baisses |
|---|---|---|
| Possession | Sassuolo +12,33 pts ; Torino +10,92 ; Juventus +10,33 | Fiorentina −9,83 ; Lecce −9,25 ; Verona −7,92 |
| Tirs | Juventus +5,08 ; Cagliari +5,00 ; Torino +3,25 | Milan −4,58 ; Inter −4,50 ; Napoli −4,17 |
| xG | Roma +1,20 ; Juventus +0,84 ; Sassuolo +0,84 | Napoli −0,94 ; Lazio −0,91 ; Fiorentina −0,84 |
| Dégagements | Verona +13,33 ; Parma +7,50 ; Lecce +7,00 | Pisa −15,17 ; Atalanta −12,92 ; Juventus −11,75 |

## 3. Ce que ces profils permettent — et ne permettent pas

- Ils permettent de repérer les changements de volume offensif, de possession et de charge défensive entre les phases.
- Une hausse des dégagements n'est pas une preuve suffisante de bloc bas ; une hausse de possession ne prouve pas à elle seule un contrôle du match.
- Pour interpréter un changement tactique, il faudra croiser ces moyennes avec les positions moyennes, shotmaps, momentum, compositions et score au moment des séquences.
- Les différences P1/P6 sont fragiles en raison des 3 et 4 matchs seulement. Il faut aussi examiner P2–P5 avant de classer un club comme régulier ou changeant.
- Les moyennes de phase sont post-match et ne constituent pas des variables pré-match H-3.

## 4. Récupération des agrégats saisonniers 2023/24 : constat exact

Le rapport historique de collecte marque 20 réponses 2023/24 comme `team_player_season_stats_already_saved`. Toutefois, l'archive ZIP effectivement inspectée ne contient aucun fichier `*_player_season_stats.json` pour cette saison. L'artefact de reprise `17039559991` contient uniquement les 40 fichiers des saisons 2024/25 et 2025/26.

Conclusion : les 20 réponses 2023/24 sont signalées dans le journal, mais leurs payloads ne sont pas récupérables depuis les deux artefacts inspectés. Il faut retrouver un autre artefact ou une archive de workflow antérieure. Le script `scripts/recover_italy_team_player_stats_all_seasons.py` prévoit désormais une récupération ciblée 2023/24, mais elle nécessite le token Bzzoiro et 20 appels. Elle n'a pas été lancée ici.

## 5. Compositions et postes : source disponible, couverture à vérifier

La documentation officielle Bzzoiro décrit le sous-endpoint `GET /api/v2/events/{id}/lineups/`, avec `lineup_status` indiquant `confirmed`, `predicted` ou `unavailable`. Elle documente également `GET /api/v2/events/{id}/availability/`, qui permet de vérifier si les lineups sont disponibles avant de payer le coût d'un appel dédié. Il faut retenir uniquement les compositions confirmées pour les analyses historiques KPE ; les lineups prédites doivent être exclues.

Référence : https://sports.bzzoiro.com/docs/football/events/

Le prochain lot doit commencer par une vérification de disponibilité sur les 1 140 événements, puis ne récupérer que les lineups confirmées. Avant cela, vérifier le quota/solde Bzzoiro et la disponibilité des identifiants d'événements. Aucun appel de lineup n'a été effectué pendant cet audit.

## 6. Garde-fous

Aucun odds/cote, H2H, match amical ou coupe n'a été utilisé. Aucune valeur manquante n'a été imputée à zéro. Aucun entraînement prédictif, aucune écriture Neon et aucun déploiement. La certification H-3 n'est pas obtenue.
