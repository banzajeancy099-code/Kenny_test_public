# Audit tactique — couverture des événements Serie A 2023/24–2025/26

**Statut :** `READ_ONLY_TACTICAL_COVERAGE_GAP_AUDIT — EXPERIMENTAL / NOT CERTIFIED`  
**Branche :** `kte-training-engines-test`  
**Périmètre :** 1 140 matchs (380 par saison), 20 clubs par saison.  
**Règle :** audit documentaire des rapports d'archive et du collecteur versionné ; aucun appel API, entraînement, écriture Neon ou déploiement.

## 1. Couverture confirmée dans les rapports d'archive

| Élément | 2023/24 | 2024/25 | 2025/26 | Total / constat |
|---|---:|---:|---:|---:|
| Enveloppes de match | 380/380 | 380/380 | 380/380 | 1 140/1 140 |
| Observations équipe | 760/760 | 760/760 | 760/760 | 2 280 |
| Lignes joueur-match | 17 698 | 17 704 | 17 775 | 53 177 |
| Shotmap non vide | 380/380 | 380/380 | 380/380 | 1 140/1 140 |
| Positions moyennes non vides | 380/380 | 380/380 | 380/380 | 1 140/1 140 |
| Momentum non vide | 377/380 | 375/380 | 380/380 | 1 132/1 140 |
| xG par minute non vide | 380/380 | 380/380 | 380/380 | 1 140/1 140 |

Les statistiques équipe observées comprennent possession, tirs, passes, corners, tacles, interceptions, récupérations, dégagements, duels et entrées dans le dernier tiers. Les couvertures détaillées varient par métrique et par saison. Les champs absents ou nuls ne sont jamais convertis en zéro.

## 2. Vérification du collecteur : événements détaillés

Le script `scripts/collect_bzzoiro_historical_coverage.py` collecte, pour chaque match :
- `GET /events/{event_id}/` (détail du match) ;
- `GET /events/{event_id}/stats/` (statistiques des deux équipes) ;
- `GET /events/{event_id}/player-stats/` (statistiques joueur-match).

Le script ne contient pas d'appel explicite à un endpoint d'incidents, de timeline, de commentaires ou d'événements individuels horodatés. Les enrichissements `shotmap`, `momentum`, `average_positions` et `xg_per_minute` sont signalés dans les rapports comme présents dans les enveloppes, mais le collecteur ne documente pas leur extraction par endpoint dédié.

**Conclusion stricte :** les rapports prouvent une couverture des statistiques de match et de certains objets enrichis. Ils ne prouvent pas une couverture complète des actions individuelles horodatées et géolocalisées (passes, pressings, récupérations, conduites, tirs, fautes, changements, etc.) pour les 1 140 matchs.

## 3. Utilité réelle pour reconstruire les styles

| Famille tactique | Niveau de preuve actuel | Limite |
|---|---|---|
| Possession / volume de passes | Disponible dans les stats équipe | Ne décrit pas seul la structure de construction |
| Volume de tirs / xG / shotmap | Disponible dans les rapports | La localisation des tirs ne donne pas toutes les positions/actions |
| Positions moyennes | Disponible 1 140/1 140 | Moyennes post-match, pas tracking continu |
| Momentum | Disponible 1 132/1 140 | Indicateur agrégé, pas séquence d'actions |
| Pressing / PPDA | Non confirmé dans l'inventaire | Il faut les passes adverses et actions défensives par zone/temps |
| Hauteur et compacité du bloc | Non confirmé | Positions moyennes insuffisantes pour certifier ces mesures |
| Vitesse de transition | Non confirmée | Il faut relier récupération, progression et tir avec horodatages |
| Construction courte/longue par séquence | Partielle | Les agrégats de passes ne suffisent pas à reconstruire les séquences |
| Réaction au score et aux changements | Partielle | Il faut événements horodatés et état du score au moment de l'action |

## 4. Lacunes et anomalies à conserver

- Momentum absent pour 8 matchs : 3 en 2023/24 et 5 en 2024/25.
- `touches_in_penalty_area` : seulement 158/760 observations en 2023/24, contre 760/760 dans les deux saisons suivantes.
- Distance parcourue : 2/760 en 2023/24, 692/760 en 2024/25, champ absent en 2025/26.
- Sprints : 2/760 en 2023/24, 692/760 en 2024/25, 672/760 en 2025/26.
- Les compositions ont un statut API confirmé sur 1 140 matchs, mais un XI de Monza (événement 307372) est incomplet dans la réponse brute ; correction officielle séparée déjà documentée.
- Les coordonnées moyennes et rôles restent rétrospectifs et exploratoires ; les sous-rôles ne sont pas certifiés.

## 5. Décision et prochaines étapes

1. Inventorier les clés réelles de `event_detail`, `team_match_stats`, `player_match_stats`, `shotmap`, `momentum` et `average_positions` dans les fichiers bruts de l'artefact, avec dénominateurs par saison.
2. Identifier dans la documentation Bzzoiro les endpoints et contrats exacts pour incidents/actions, coordonnées et horodatages ; ne pas deviner leurs chemins.
3. Faire un test live limité sur quelques matchs représentatifs, après contrôle du quota et avec arrêt immédiat en cas de HTTP 429.
4. Si le test confirme l'accès, collecter les événements manquants de façon reprenable, sans retélécharger les enveloppes déjà présentes.
5. Construire ensuite les mesures PPDA, récupérations hautes, transitions et séquences de construction, avec couverture et provenance par métrique.

**Verdict :** archive statistique riche et exploitable pour des profils descriptifs initiaux ; couverture complète des événements tactiques horodatés et géolocalisés **non démontrée**. Aucun style de jeu complet ne doit être certifié sur cette seule base.
