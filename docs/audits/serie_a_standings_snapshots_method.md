# Serie A — classements datés, domicile/extérieur et matchs reportés

## Périmètre
Les archives OpenFootball conservées dans ce dépôt couvrent les saisons 2023/24, 2024/25 et 2025/26, avec 380 résultats par saison. Les fichiers bruts restent inchangés.

## Photographies
Le générateur produit trois tables séparées pour chacune des 38 journées :
- classement général ;
- classement domicile ;
- classement extérieur.

Pour chaque journée, la photographie est calculée à la date réelle du dernier match affecté à cette journée, y compris si ce match a été joué ultérieurement. La table est une photographie chronologique « à la date du jour » : elle comprend tous les matchs de Serie A effectivement joués à cette date ou avant, quelle que soit leur journée d'origine, et exclut tous les matchs joués après. Un match reporté n'entre donc dans les points qu'à sa date réelle de jeu. La journée 38 utilise la dernière date effective de toute la saison, afin d'inclure également les récupérations tardives d'une journée antérieure.

## Matchs reportés
Les occurrences ultérieures d'une même journée dans les fichiers TXT sont conservées dans un registre distinct comme candidates à report/reprogrammation. Elles ne sont jamais ajoutées aux points avant leur date réelle de jeu. Elles alimentent toute photographie dont la date est postérieure ou égale à leur date réelle. Les anciennes photographies ne sont pas réécrites.

Une répétition de bloc dans la source est un signal structurel, pas une preuve suffisante de la raison administrative du décalage. Le registre les nomme donc « candidates » tant qu'une source officielle ne confirme pas le report.

## Départage

Les critères de classement final sont attachés à chaque saison via les actes FIGC correspondants : CU 23/A (2023/24), CU 214/A (2024/25) et CU 331/A (2025/26). Les trois actes prévoient la classifica avulsa : points des confrontations directes, différence de buts des confrontations directes, différence de buts générale, buts marqués, puis tirage au sort. Ils prévoient aussi des modalités particulières de spareggio pour le titre et la paire 17e/18e. Sources officielles : [FIGC CU 23/A](https://www.figc.it/media/208461/23-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2023-2024.pdf), [FIGC CU 214/A](https://files.figc.it/version/c%3AMzcwN2ZiMzgtZDRiZC00%3AZWUwZDBiNzEtYjdmNi00/214-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2024-2025.pdf), [FIGC CU 331/A](https://files.figc.it/version/c%3ANTBhZGRlNmUtMGZjYy00%3AMjY3YmMxNzAtODAyZS00/331-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2025-2026.pdf).
Pour les photographies intermédiaires, l'ordre provisoire est : points, différence de buts générale, buts marqués. Une égalité persistante reste explicitement signalée ; le tri alphabétique n'est pas présenté comme un critère sportif.

Pour la photographie finale générale, le script calcule les points et la différence de buts des confrontations directes à l'intérieur de chaque groupe à égalité de points, puis applique la différence de buts générale et les buts marqués. Une égalité complète après ces critères reste explicitement non résolue : aucun tirage au sort n'est inventé. Les éventuels barrages pour le titre ou la 17e/18e place restent un résultat sportif distinct ; le classement ne prétend pas simuler un match de barrage.

## Fichiers produits
- \`standings_overall_by_matchday.csv\`
- \`standings_home_by_matchday.csv\`
- \`standings_away_by_matchday.csv\`
- \`rescheduled_round_matches_register.csv\`
- \`standings_build_report.json\`

## Séparation Kenny
Ce traitement est une reconstruction descriptive des classements, pas un entraînement KTE. Les résultats directs sont utilisés uniquement si nécessaire au départage réglementaire de la table finale ; ils ne deviennent pas des variables H2H de prédiction. Aucun odds/cote, aucun match amical/coupe, aucune écriture Neon et aucun déploiement.
