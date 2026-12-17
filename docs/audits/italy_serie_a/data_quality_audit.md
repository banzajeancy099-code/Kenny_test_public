# Audit de qualité des données – Serie A (2023/24 à 2025/26)

## Statut et méthode

Audit en lecture seule réalisé le 17 décembre 2026 à partir des artefacts GitHub Actions déjà archivés. Sources principales : artefact historique 17029916498, artefact de récupération finale 17084998349, inventaire typé 17045287054 et agrégats club-saison 17043497175 / 17043851384.

Les ZIP ont été téléchargés et testés. Les JSON et CSV ont été comparés par saison, match, équipe, joueur et transfert. Le CSV `team_match_field_inventory.csv` a été rapproché des JSON bruts : 158 840 lignes typées, aucune divergence de valeur pour les champs présents dans les deux supports. Les 21 094 lignes `MISSING_KEY` du CSV correspondent à des clés absentes des JSON, pas à des valeurs récupérées.

Cet audit ne certifie pas la disponibilité avant le coup d'envoi. Il ne fait aucun appel API, aucune écriture Neon, aucun entraînement ni déploiement. Les valeurs nulles ne sont jamais converties en zéro.

## 1. Statistiques équipe-match

| Saison | Matchs | Observations équipe attendues | Matchs avec stats | Clés statistiques aplaties distinctes |
|---|---:|---:|---:|---:|
| 2023/24 | 380 | 760 | 380/380 | 67 |
| 2024/25 | 380 | 760 | 380/380 | 69 |
| 2025/26 | 380 | 760 | 380/380 | 73 |

Chaque match contient un objet de statistiques pour l'équipe à domicile et l'équipe à l'extérieur. Cela ne veut pas dire que toutes les métriques sont renseignées dans les 760 observations. Les champs varient fortement selon la saison et la métrique.

Exemples de couverture faible (présence sur 760 observations équipe-match) :

| Métrique | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| `penalty_saves` | 8 | 34 | 44 |
| `errors_lead_to_a_goal` | 30 | 200 | 210 |
| `errors_lead_to_a_shot` | 34 | 402 | 442 |
| `punches` | 72 | 418 | 402 |
| `high_claims` | 100 | 582 | 584 |
| `through_balls` | 422 | 480 | 410 |

Autres variations notables : `number_of_sprints` et `distance_covered_by_outfield_players` ne sont présents que dans 2 observations chacun en 2023/24, tandis que des champs de course apparaissent plus souvent dans les saisons suivantes sous des noms/types différents. En 2025/26, les champs `attack`, `ball_safe` et `dangerous_attack` ne sont présents que dans 100 observations chacun. Il ne faut pas traiter ces métriques comme une série homogène sans normalisation de schéma et audit de source.

La clé `offsides` est explicitement nulle dans 46 observations en 2023/24, 36 en 2024/25 et 50 en 2025/26. D'autres métriques sont simplement absentes des payloads : l'absence de clé et le null explicite sont deux états différents.

**Conclusion équipe-match :** couverture structurelle complète des 1 140 matchs, mais couverture métrique partielle et hétérogène. Le CSV typé confirme les valeurs des JSON ; il n'est pas une source indépendante permettant de combler les absences.

## 2. xG

L'audit typé porte sur 760 observations équipe-match par saison :

| Saison | `xg.actual` numérique | `xg.estimated` booléen | Nulls |
|---|---:|---:|---:|
| 2023/24 | 760/760 | 760/760 | 0 |
| 2024/25 | 760/760 | 760/760 | 0 |
| 2025/26 | 759/760 | 759/760 | 1 |

Le booléen `xg.estimated` est un indicateur, pas une valeur xG numérique : les 759 valeurs booléennes présentes en 2025/26 ne signifient pas que 759 xG estimés sont disponibles. Une observation possède un null explicite pour `xg.estimated`, et la même observation est celle où `xg.actual` est null : match `event_id=1428`, côté extérieur. Le champ `expected_goals` reste présent dans les autres observations et concorde avec `xg.actual` dans les payloads inspectés.

**Conclusion xG :** une seule observation équipe manque pour les deux champs en 2025/26. L'inventaire CSV reproduit le même null ; aucune copie indépendante de cette valeur n'a été retrouvée dans les archives contrôlées. Ne pas imputer à zéro.

## 3. Journaux des joueurs et rapprochement équipe-saison

| Saison | Fichiers joueurs | Lignes de journal | Lignes joueurs dans les matchs | Paires joueur-match identiques |
|---|---:|---:|---:|---|
| 2023/24 | 753 | 17 698 | 17 698 | Oui, écart 0 |
| 2024/25 | 765 | 17 704 | 17 704 | Oui, écart 0 |
| 2025/26 | 772 | 17 775 | 17 775 | Oui, écart 0 |

Aucun doublon de paire joueur-match n'a été trouvé dans les journaux ou dans les listes individuelles des matchs. Les identifiants joueurs des fichiers sont uniques par saison. Les ensembles `(player_id, event_id)` des journaux et des statistiques individuelles des 1 140 matchs correspondent exactement.

Les 60 fichiers équipe-saison couvrent 20 équipes par saison. Leurs 2 403 paires `(player_id, team_id)` correspondent exactement aux paires joueur-équipe observées dans les journaux :
- 2023/24 : 788 paires ;
- 2024/25 : 812 paires ;
- 2025/26 : 803 paires.

Les agrégats équipe-saison et les journaux concordent exactement sur les compteurs entiers vérifiés (matchs, minutes, buts, passes décisives, tirs, passes, duels, tacles, récupérations, cartons et autres compteurs). Les métriques décimales xG/xA peuvent différer à la précision brute en raison de l'arrondi de l'agrégat ; elles doivent être comparées avec une tolérance documentée, pas déclarées identiques bit à bit.

**Attention :** la présence de toutes les lignes ne signifie pas que toutes les valeurs individuelles sont renseignées. Chaque journal contient 83 champs, mais certains champs sont entièrement nulls ou très incomplets. Par exemple, `expected_goals` est null dans 10 794/17 698 lignes en 2023/24, 12 407/17 704 en 2024/25 et 12 426/17 775 en 2025/26. `expected_assists` est null dans 5 999, 6 032 et 6 123 lignes respectivement. Plusieurs métriques avancées de gardien et de valeurs normalisées sont nulles sur la totalité ou presque de la saison. Ces nulls peuvent être liés au poste, à la couverture fournisseur ou à la disponibilité du champ ; ils ne doivent pas être remplacés par zéro.

## 4. Transferts

| Saison | Lignes brutes | IDs uniques | Groupes de répétitions candidates | Lignes excédentaires candidates |
|---|---:|---:|---:|---:|
| 2023/24 | 2 889 | 2 889 | 39 | 39 |
| 2024/25 | 2 930 | 2 930 | 44 | 44 |
| 2025/26 | 3 428 | 3 428 | 306 | 328 |
| **Total** | **9 247** | **9 247** | **389** | **411** |

Aucun ID de transfert dupliqué n'a été trouvé et toutes les dates présentes sont au format ISO valide, dans les bornes de la saison concernée. Les groupes candidats sont formés à partir du même joueur, de la même date, des mêmes IDs de clubs source/destination et du même type de transfert. Dans 384 groupes, les noms d'équipes varient alors que les IDs correspondent (ex. nom court contre nom complet). Cinq groupes ont aussi les mêmes noms normalisés. Il s'agit de répétitions candidates à vérifier selon la sémantique de la source, pas de suppressions autorisées.

Champs incomplets :
- `from_team_id` manquant : 204 / 207 / 195 lignes par saison ;
- `to_team_id` manquant : 133 / 88 / 127 lignes ;
- `from_team_name` vide/manquant : 15 / 17 / 18 lignes ;
- `to_team_name` vide/manquant : 12 / 11 / 18 lignes.

Dans plusieurs cas, le nom du club est présent mais son ID est absent ; dans d'autres, le club de destination/source est vide ou décrit une sortie du football (ex. retraite). Il faut classifier les types de transfert et résoudre les clubs avec preuve avant de compléter les IDs. Les 9 247 lignes originales et les 389 groupes doivent rester intacts.

## 5. Statistiques équipe-saison et agrégats club-saison

Les 60 fichiers équipe-joueur couvrent les 20 clubs dans chacune des trois saisons et totalisent 2 403 lignes joueur-équipe. Les rapports indiquent :
- 2023/24 : récupération terminée, 20/20 clubs ;
- 2024/25 : 20/20 récupérés, statut exploratoire non certifié ;
- 2025/26 : 20/20 récupérés, statut exploratoire non certifié.

Les 60 fichiers de statistiques descriptives club-saison contiennent chacun 38 matchs par club, soit 760 enregistrements équipe-match par saison et 380 IDs de matchs uniques. Deux artefacts de runs distincts contiennent ces mêmes 60 agrégats ; pour chaque fichier comparé, les seules différences constatées sont les valeurs de `team_name` (nom du club dans un artefact, ID textuel dans l'autre). Ce ne sont pas 120 jeux indépendants.

Ces agrégats sont rétrospectifs, calculés à partir des matchs terminés. Ils sont utiles pour vérifier les trajectoires et les totaux, mais ne sont pas des prédicteurs pré-match certifiés. Ils ne doivent pas être injectés dans l'entraînement d'un match historique sans reconstruction temporelle stricte.

## 6. Champs absents : récupérables ou non ?

Éléments déjà disponibles dans les archives :
1. Les JSON bruts des matchs contiennent les statistiques d'équipe et les sous-objets associés.
2. Le CSV de 158 840 lignes fournit un inventaire typé des métriques, des clés absentes et des nulls explicites ; il confirme les JSON mais ne crée pas de nouvelles valeurs.
3. Les journaux individuels et les agrégats équipe-joueur se recoupent exactement sur les paires joueur-équipe et les principaux compteurs entiers.
4. Les agrégats club-saison fournissent des totaux rétrospectifs et des copies dérivées des statistiques de match.
5. Les fichiers de transferts donnent souvent un nom de club même lorsque l'ID est absent.

Éléments non récupérés par les archives déjà présentes :
- la valeur xG manquante pour `event_id=1428`, équipe extérieure ;
- les métriques d'équipe absentes d'un payload quand elles ne figurent pas non plus dans le CSV dérivé ;
- les valeurs individuelles nulles qui ne sont renseignées dans aucune autre copie indépendante ;
- les IDs de clubs de transferts manquants sans correspondance documentée.

Le pilote DataFC/SofaScore a échoué en HTTP 403 et n'a pas livré de saison exploitable. Football Charts ne fournit que des résultats finaux, sans identifiants de match fiables ni statistiques d'équipe/joueur. Ces deux pistes ne comblent donc pas les champs absents dans les archives contrôlées.

## 7. Décision et prochaines vérifications

- **Données déjà multiples :** oui pour les statistiques de match (JSON + CSV typé dérivé), les joueurs (journal + lignes individuelles du match + agrégat équipe-saison), les statistiques équipe-saison (fichiers par club + agrégats club-saison). Les copies ne sont pas toutes indépendantes.
- **Complétude globale :** non démontrée. La couverture des fichiers est bonne ; la couverture des champs reste inégale.
- **Récupération interne :** quelques champs peuvent être rapprochés ou confirmés avec une autre représentation déjà archivée, mais aucune valeur manquante ne doit être reconstituée par supposition.
- **Transferts :** 389 groupes / 411 lignes excédentaires restent en quarantaine de décision, sans suppression.
- **Pré-entraînement :** toujours bloqué par l'absence de preuve temporelle pré-match (marge de 3 heures) et par les lacunes de qualité identifiées.
- Conserver les nulls, les données brutes, tous les matchs et toutes les journées.

Aucune API n'a été appelée, aucune écriture Neon, aucun entraînement KTE et aucun déploiement n'ont été effectués.
