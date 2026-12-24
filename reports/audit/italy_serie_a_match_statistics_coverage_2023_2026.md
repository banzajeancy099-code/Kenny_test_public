# Audit de couverture — statistiques Serie A 2023/24–2025/26

**Statut :** READ_ONLY_ARCHIVE_COVERAGE_AUDIT — EXPERIMENTAL / NOT CERTIFIED  
**Dépôt / branche :** `banzajeancy099-code/Kenny_test_public` / `kte-training-engines-test`  
**Archive inspectée :** artefact GitHub Actions `kte-italy-bzzoiro-historical-collection`  
**Workflow run :** `49833693697`  
**Artifact ID :** `17029916498`  
**ZIP SHA-256 :** `7e652417d682f261a29dbd0ecdee9ddbcc13b0d7cd2c9fabbaa5823bcf5f49d4`  
**Taille ZIP :** 21,404,565 octets ; 3,440 fichiers ; 336,117,497 octets décompressés.

## 1. Couverture de l'archive

| Saison | Matchs avec enveloppe | Clubs | Observations statistiques équipe (domicile + extérieur) | Lignes joueur-match | Joueurs distincts de la saison | Clés statistiques équipe |
|---|---:|---:|---:|---:|---:|---:|
| 2023/24 | 380/380 | 20 | 760/760 | 17,698 | 753 | 67 |
| 2024/25 | 380/380 | 20 | 760/760 | 17,704 | 765 | 69 |
| 2025/26 | 380/380 | 20 | 760/760 | 17,775 | 772 | 73 |
| **Total** | **1,140/1,140** | **20 par saison** | **2,280/2,280** | **53,177** | Non additionné (chevauchement intersaison) | **76 clés distinctes dans l'union ; 66 communes aux trois saisons** |

Contrôles : 380 identifiants de match uniques par saison ; 20 clubs ; 38 observations équipe par club ; statistiques domicile et extérieur présentes pour les 380 matchs ; données joueur présentes dans les 380 enveloppes de chaque saison.

## 2. Statistiques d'équipe — champs disponibles

Pour chaque saison, les champs ci-dessous ont une valeur non nulle dans les 760 observations équipe (100 % de couverture observée) :

- Possession : `ball_possession`
- Tirs : `total_shots`, `shots_on_target`, `shots_off_target`, `shots_inside_box`, `shots_outside_box`
- xG équipe : `expected_goals`, `xg.actual` (2025/26 : une valeur nulle, donc 759/760)
- Passes : `passes`, `accurate_passes`, `pass_accuracy_pct`
- Corners : `corner_kicks`
- Discipline : `fouls`, `yellow_cards`, `red_cards`
- Défense : `tackles`, `total_tackles`, `interceptions`, `recoveries`, `clearances`
- Duels : `duels`, `aerial_duels.value`
- Progression : `final_third_entries`
- Autres : `crosses.total`, `dribbles.total`, `long_balls.total`

### Champs moins complets

| Champ | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| `goalkeeper_saves` | 756/760 (99.5 %) | 752/760 (98.9 %) | 760/760 (100 %) |
| `big_chances` | 732/760 (96.3 %) | 740/760 (97.4 %) | 742/760 (97.6 %) |
| `big_chances_scored` | 612/760 (80.5 %) | 590/760 (77.6 %) | 604/760 (79.5 %) |
| `big_chances_missed` | 654/760 (86.1 %) | 690/760 (90.8 %) | 698/760 (91.8 %) |
| `expected_goals_on_target` | 738/760 (97.1 %) | 760/760 (100 %) | 700/760 (92.1 %) |
| `offsides` (clé présente mais valeurs nulles) | 714/760 (93.9 %) | 724/760 (95.3 %) | 710/760 (93.4 %) |
| `touches_in_penalty_area` | 158/760 (20.8 %) | 760/760 (100 %) | 760/760 (100 %) |
| `distance_covered_by_outfield_players` | 2/760 (0.3 %) | 692/760 (91.1 %) | Champ absent |
| `number_of_sprints` | 2/760 (0.3 %) | 692/760 (91.1 %) | 672/760 (88.4 %) |

La structure de l'API change selon la saison : les 76 clés observées ne sont pas toutes communes. Ne pas traiter une clé absente comme une valeur zéro.

## 3. Données enrichies par match

Les enveloppes contiennent également `shotmap`, `momentum`, `average_positions` et `xg_per_minute`.

| Enrichissement | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Shotmap non vide | 380/380 | 380/380 | 380/380 |
| Momentum non vide | 377/380 | 375/380 | 380/380 |
| Positions moyennes non vides | 380/380 | 380/380 | 380/380 |
| xG par minute non vide | 380/380 | 380/380 | 380/380 |

Ces objets sont des données post-match/rétrospectives dans cette archive ; leur présence ne prouve pas leur disponibilité avant le coup d'envoi.

## 4. Statistiques individuelles

| Saison | Lignes joueur-match | Champs individuels observés |
|---|---:|---:|
| 2023/24 | 17,698 | 83 |
| 2024/25 | 17,704 | 83 |
| 2025/26 | 17,775 | 83 |
| **Total** | **53,177** | **83 communs** |

Champs non nuls sur toutes les lignes joueur-match (100 % de couverture observée dans les payloads) : minutes, buts, passes décisives, tirs, tirs cadrés, passes totales/précises, passes clés, duels gagnés/perdus, duels aériens gagnés/perdus, tacles, tacles gagnés, dégagements, interceptions, récupérations, tirs contrés, pertes de balle, fautes, cartons et erreurs menant à un tir ou un but.

Champs plus incomplets :

| Champ | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Note `rating` | 11,704/17,698 (66.1 %) | 11,678/17,704 (66.0 %) | 11,725/17,775 (66.0 %) |
| xG joueur `expected_goals` | 6,904/17,698 (39.0 %) | 5,297/17,704 (29.9 %) | 5,349/17,775 (30.1 %) |
| xA joueur `expected_assists` | 11,699/17,698 (66.1 %) | 11,672/17,704 (65.9 %) | 11,652/17,775 (65.6 %) |
| `bsd_rating` | 11,335/17,698 (64.0 %) | 11,298/17,704 (63.8 %) | 11,388/17,775 (64.1 %) |
| Valeur marchande | 16,946/17,698 (95.8 %) | 17,449/17,704 (98.6 %) | 17,544/17,775 (98.7 %) |

Les lignes individuelles observées n'incluent pas de champ de position ou de statut titulaire/remplaçant dans le payload inspecté. Les minutes sont présentes ; les rôles et les compositions doivent être rapprochés d'une source de compositions séparée et validée.

## 5. Limite de collecte : agrégats saisonniers par équipe

Le rapport de collecte global indique :

- 5,812 appels API au total.
- 380 matchs sauvegardés par saison, aucune erreur sur la sauvegarde des enveloppes match.
- 753 / 765 / 772 joueurs uniques détectés et leurs journaux individuels sauvegardés par saison.
- 2,889 / 2,930 / 3,428 transferts collectés dans les fichiers saisonniers.
- Les agrégats `/teams/{team_id}/player-stats/` ne sont pas complets : les saisons 2024/25 et 2025/26 ont chacune 21 lignes d'erreur, dues à l'envoi de paramètres `limit` et `offset` non acceptés par cet endpoint. La correction du contrat est déjà documentée dans `scripts/recover_italy_team_player_stats_all_seasons.py`; ces agrégats ne doivent pas être considérés comme collectés tant que la reprise n'a pas été exécutée et auditée.

Important : les statistiques équipe et joueur par match existent déjà dans les 1,140 enveloppes. L'absence des agrégats saisonniers d'équipe ne signifie pas que les lignes de match manquent.

## 6. Temporalité, provenance et certification

- Les données Bzzoiro sont une collecte historique enregistrée après les matchs. Elles sont valables pour l'analyse rétrospective descriptive, pas automatiquement comme variables disponibles avant le match.
- L'archive ne contient pas de preuve de première publication indépendante pour chaque statistique et chaque match ; elle ne passe donc pas la certification H-3.
- L'audit antérieur du dataset candidat 2023/24 comptait 88 features, 32,600 cellules présentes, 840 manquantes, 4 features complètes et seulement 6 matchs avec preuves H-3 partielles. Les statistiques détaillées y étaient des agrégats candidats, non des variables certifiées.
- Les valeurs nulles restent nulles ; les clés absentes restent absentes ; aucune conversion en zéro n'est autorisée.
- Aucun odds/cote, H2H, match amical ou coupe n'a été utilisé dans le présent audit.
- Aucun appel API supplémentaire, entraînement, écriture Neon ou déploiement n'a été effectué pendant cet audit.

## 7. Conclusion

**Oui : les archives contiennent nettement plus que les résultats.** Elles couvrent les statistiques d'équipe pour les deux côtés de 1,140 matchs et 53,177 lignes joueur-match sur trois saisons. Les données sont suffisamment riches pour préparer une analyse descriptive approfondie des styles d'équipe, de l'activité offensive/défensive et des contributions individuelles.

Les prochaines étapes doivent être séparées :
1. Construire l'inventaire consolidé des métriques et leurs dénominateurs par saison.
2. Corriger puis relancer la récupération des agrégats saisonniers manquants (sans réinterroger inutilement les 1,140 matchs).
3. Rapprocher les compositions/positions avec les données joueurs.
4. Garder les statistiques post-match séparées des features pré-match tant que la preuve H-3 n'est pas établie.

**État final :** `READ_ONLY_ARCHIVE_COVERAGE_AUDIT`; données statistiques disponibles mais non certifiées pour le training pré-match.
