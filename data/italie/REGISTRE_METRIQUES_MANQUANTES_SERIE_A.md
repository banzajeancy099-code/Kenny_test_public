# Registre des métriques manquantes — Serie A 2023/24 à 2025/26

- **35 métriques distinctes**
- **67 situations métrique-saison** avec une clé absente ou une valeur explicitement nulle
- **760 observations équipe-match par saison**
- Source : audit exhaustif read-only, workflow run #50064800600, artefact #17120574920.
- Statut : inventaire uniquement ; aucune collecte massive n'a été lancée.

## Résumé par saison

| Saison | Situations métrique-saison | Clés absentes | Null explicites |
|---|---:|---:|---:|
| 2023/24 | 24 | 9 182 | 46 |
| 2024/25 | 19 | 4 610 | 36 |
| 2025/26 | 24 | 7 302 | 52 |

## Priorités

- **P1** : menace offensive, création/conversion d'occasions, progression et erreurs menant à un tir ou un but.
- **P2** : gardiens et événements défensifs.
- **P3** : données physiques, volumes d'attaque et indicateurs territoriaux/secondaires.

## Liste des 35 métriques

| Priorité | Métrique | Saisons avec lacune |
|---|---|---|
| P3 | `attack` | 2025/26 |
| P3 | `attack_pct` | 2025/26 |
| P3 | `ball_safe` | 2025/26 |
| P3 | `ball_safe_pct` | 2025/26 |
| P1 | `big_chances` | 2023/24;2024/25;2025/26 |
| P1 | `big_chances_missed` | 2023/24;2024/25;2025/26 |
| P1 | `big_chances_scored` | 2023/24;2024/25;2025/26 |
| P2 | `big_saves` | 2023/24;2024/25;2025/26 |
| P2 | `blocked_shots` | 2023/24 |
| P3 | `dangerous_attack` | 2025/26 |
| P3 | `dangerous_attack_pct` | 2025/26 |
| P3 | `distance_covered` | 2025/26 |
| P3 | `distance_covered_by_outfield_players` | 2023/24;2024/25 |
| P1 | `errors_lead_to_a_goal` | 2023/24;2024/25;2025/26 |
| P1 | `errors_lead_to_a_shot` | 2023/24;2024/25;2025/26 |
| P1 | `expected_goals_on_target` | 2023/24;2025/26 |
| P1 | `final_third_phase.pct` | 2023/24 |
| P1 | `final_third_phase.total` | 2023/24 |
| P1 | `final_third_phase.value` | 2023/24 |
| P3 | `fouled_in_final_third` | 2023/24;2024/25;2025/26 |
| P2 | `goalkeeper_saves` | 2023/24;2024/25 |
| P2 | `goals_prevented` | 2023/24 |
| P2 | `high_claims` | 2023/24;2024/25;2025/26 |
| P3 | `high_speed_running` | 2024/25 |
| P1 | `hit_woodwork` | 2023/24;2024/25;2025/26 |
| P3 | `number_of_sprints` | 2023/24;2024/25;2025/26 |
| P2 | `offsides` | 2023/24;2024/25;2025/26 |
| P2 | `penalty_saves` | 2023/24;2024/25;2025/26 |
| P2 | `punches` | 2023/24;2024/25;2025/26 |
| P3 | `sprinting` | 2024/25 |
| P1 | `through_balls` | 2023/24;2024/25;2025/26 |
| P2 | `total_saves` | 2023/24;2024/25 |
| P1 | `touches_in_penalty_area` | 2023/24 |
| P1 | `xg.actual` | 2025/26 |
| P1 | `xg.estimated` | 2025/26 |

## Règles impératives

1. Les archives originales restent intactes ; toute réponse récupérée est enregistrée dans un artefact séparé.
2. Clé absente, null explicite, zéro, valeur invalide et non applicable restent des états distincts.
3. Vérifier l'identité du match et de l'équipe avant rattachement.
4. Une statistique post-match ne prouve pas sa disponibilité avant le coup d'envoi.
5. Aucune preuve H-3 n'est établie par cet inventaire.
6. Exclure cotes, bookmakers et H2H.
7. Aucun entraînement, écriture Neon, déploiement ou fusion de PR.

## Limite

La présence d'une lacune dans l'archive ne prouve pas que Bzzoiro dispose de la métrique. La disponibilité réelle doit être confirmée sur un lot contrôlé avant d'engager la collecte à grande échelle.


## Précisions sur les types de données

- `xg.actual` est une valeur numérique de xG ; son unique lacune identifiée est dans la saison 2025/26.
- `xg.estimated` est un indicateur booléen dans l'archive auditée, et non une deuxième mesure numérique de xG. Ne pas le convertir en valeur de xG.
- `distance_covered` et `distance_covered_by_outfield_players` sont conservées comme deux noms de champs distincts tant qu'une preuve de correspondance de schéma n'est pas établie.
