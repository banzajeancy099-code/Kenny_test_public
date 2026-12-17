# Résultats — récupération xG event 1428 et audit exhaustif équipe-match

Date : 2026-12-17  
Workflow : [KTE Italy event 1428 xG and exhaustive team-stat audit](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50064800600)  
Artefact : [kte-italy-event-1428-and-team-stat-audit](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50064800600/artifacts/17120574920)  
Artefact ID : 17120574920

## 1. Récupération ciblée de event_id 1428

Le script a retrouvé exactement un événement dans l'archive 2025/26 et a effectué deux appels Bzzoiro : `/events/1428/` et `/events/1428/stats/`.

- Identité archive/live : concordante (1428).
- Réponse HTTP : succès pour les deux appels.
- xG équipe domicile : disponible.
- xG équipe extérieure : `stats.away.xg.actual = null` et `stats.away.xg.estimated = null` dans l'archive ET dans la réponse live.
- Même absence pour les sous-périodes first_half et second_half.
- Aucune nouvelle valeur xG extérieure récupérée.
- Pas d'erreur ni HTTP 429.

**Décision :** anomalie confirmée, non résolue par l'endpoint actuel. Ne pas remplacer null par zéro, par une estimation maison ou par la donnée d'une autre source. Le payload est une observation post-match ; il ne prouve pas H-3.

## 2. Audit exhaustif des métriques équipe-match

L'audit a relu les 1 140 fichiers match originaux, 380 par saison, et généré 2 280 observations équipe-match. Aucun doublon d'identifiant match ni erreur d'intégrité n'a été signalé par le script.

| Saison | Matchs | Observations équipe-match | Métriques distinctes | Métriques avec null ou clé absente |
|---|---:|---:|---:|---:|
| 2023/24 | 380 | 760 | 67 | 24 |
| 2024/25 | 380 | 760 | 69 | 19 |
| 2025/26 | 380 | 760 | 73 | 24 |
| **Total** | **1 140** | **2 280** | **209 lignes saison-métrique** | — |

États agrégés, sur les cellules métrique-observation :
- 2023/24 : 9 182 clés absentes et 46 nulls explicites.
- 2024/25 : 4 610 clés absentes et 36 nulls explicites.
- 2025/26 : 7 302 clés absentes et 52 nulls explicites.

Ces absences ne signifient pas toutes qu'une donnée existe chez le fournisseur : elles sont des candidates à investigation, pas des valeurs garanties récupérables.

## 3. Métriques les moins couvertes

### 2023/24

| Métrique | Valeurs | Clés absentes | Couverture |
|---|---:|---:|---:|
| distance_covered_by_outfield_players | 2 | 758 | 0,263 % |
| number_of_sprints | 2 | 758 | 0,263 % |
| penalty_saves | 8 | 752 | 1,053 % |
| errors_lead_to_a_goal | 30 | 730 | 3,947 % |
| errors_lead_to_a_shot | 34 | 726 | 4,474 % |
| punches | 72 | 688 | 9,474 % |
| high_claims | 100 | 660 | 13,158 % |
| big_saves | 120 | 640 | 15,789 % |

### 2024/25

| Métrique | Valeurs | Clés absentes | Couverture |
|---|---:|---:|---:|
| penalty_saves | 34 | 726 | 4,474 % |
| errors_lead_to_a_goal | 200 | 560 | 26,316 % |
| high_speed_running | 200 | 560 | 26,316 % |
| sprinting | 200 | 560 | 26,316 % |
| hit_woodwork | 356 | 404 | 46,842 % |
| errors_lead_to_a_shot | 402 | 358 | 52,895 % |
| punches | 418 | 342 | 55,000 % |
| through_balls | 480 | 280 | 63,158 % |

### 2025/26

| Métrique | Valeurs | Clés absentes | Couverture |
|---|---:|---:|---:|
| penalty_saves | 44 | 716 | 5,789 % |
| attack | 100 | 660 | 13,158 % |
| attack_pct | 100 | 660 | 13,158 % |
| ball_safe | 100 | 660 | 13,158 % |
| ball_safe_pct | 100 | 660 | 13,158 % |
| dangerous_attack | 100 | 660 | 13,158 % |
| dangerous_attack_pct | 100 | 660 | 13,158 % |
| errors_lead_to_a_goal | 210 | 550 | 27,632 % |
| punches | 402 | 358 | 52,895 % |
| through_balls | 410 | 350 | 53,947 % |

## 4. Cas particulier xG

Le registre complet distingue `xg.actual` (valeur numérique) de `xg.estimated` (indicateur booléen, pas une valeur xG numérique).

- 2023/24 : `xg.actual` numérique sur 760/760 ; indicateur `xg.estimated` booléen sur 760/760.
- 2024/25 : même couverture, 760/760.
- 2025/26 : `xg.actual` numérique sur 759/760 ; un null explicite. `xg.estimated` booléen sur 759/760 ; un null explicite.
- Le null de l'équipe extérieure de event 1428 reste null dans la réponse live.

La couverture générale 759/760 en 2025/26 ne doit pas être interprétée comme une récupération réussie. Les champs xG ne doivent pas être mélangés avec expected_goals, expected_goals_on_target ou xG d'une autre source.

## 5. Fichiers livrés dans l'artefact

- `italy_event_1428_xg/event_1428_xg_probe.json` : réponse filtrée et comparaison archive/live.
- `italy_event_1428_xg/event_1428_xg_probe.sha256` : empreinte du rapport.
- `italy_team_match_metric_audit/coverage_report.json` : synthèse et erreurs.
- `italy_team_match_metric_audit/season_metric_coverage.csv` : état agrégé par saison et métrique.
- `italy_team_match_metric_audit/team_match_metric_states.csv` : état détaillé par événement, équipe et métrique.
- `italy_team_match_metric_audit/match_inventory.csv` : inventaire match/équipes.
- `italy_team_match_metric_audit/audit_errors.csv` : anomalies techniques.

Les champs interdits (cotes, bookmakers, H2H) ont été exclus du traitement et des rapports.

## 6. Décision pour KTE

1. Ne pas remplir le xG manquant de event 1428.
2. Ne pas considérer les métriques à faible couverture comme automatiquement récupérables ou utilisables.
3. Prioriser une récupération Bzzoiro ciblée sur les métriques et événements présentant des clés absentes, avec limite d'appels, arrêt sur HTTP 429 et comparaison au payload brut.
4. Les statistiques finales restent post-match : H-3 exige une preuve indépendante de disponibilité antérieure au coup d'envoi moins trois heures.
5. Conserver null et clé absente comme états distincts ; ne pas imputer à zéro.

**Statut :** audit exhaustif terminé ; récupération xG 1428 tentée mais non résolue. H-3 certifié : 0. Aucun entraînement, aucune écriture Neon, aucun déploiement, aucune fusion de PR et aucune modification des archives brutes.
