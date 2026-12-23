# Serie A — classements datés, domicile/extérieur et matchs reportés

## Périmètre
Les archives OpenFootball conservées dans ce dépôt couvrent les saisons 2023/24, 2024/25 et 2025/26, avec 380 résultats par saison. Les fichiers bruts restent inchangés.

## Photographies
Le générateur produit trois tables séparées pour chacune des 38 journées :
- classement général ;
- classement domicile ;
- classement extérieur.

Pour les journées 1 à 37, la photographie est calculée à la date de fin du premier bloc source de la journée. Seuls les matchs effectivement joués à cette date ou avant sont comptabilisés. La photographie de la journée 38 est calculée à la date du dernier match effectivement joué de la saison, afin d'inclure les rencontres reportées jouées après la dernière journée programmée.

## Matchs reportés
Les occurrences ultérieures d'une même journée dans les fichiers TXT sont conservées dans un registre distinct comme candidates à report/reprogrammation. Elles ne sont jamais ajoutées aux points avant leur date réelle de jeu. Elles alimentent les photographies ultérieures à partir de cette date. Les anciennes photographies ne sont pas réécrites.

Une répétition de bloc dans la source est un signal structurel, pas une preuve suffisante de la raison administrative du décalage. Le registre les nomme donc « candidates » tant qu'une source officielle ne confirme pas le report.

## Départage
Pour les photographies intermédiaires, l'ordre provisoire est : points, différence de buts générale, buts marqués. Une égalité persistante reste explicitement signalée ; le tri alphabétique n'est pas présenté comme un critère sportif.

Pour la photographie finale, les critères de départage doivent suivre le communiqué FIGC applicable à la saison. Pour 2023/24, le communiqué officiel FIGC 23/A prévoit : points des confrontations directes entre équipes concernées, différence de buts de ces confrontations, différence de buts générale, buts marqués, puis tirage au sort. Les règles de 2024/25 et 2025/26 doivent être rattachées à leurs actes officiels propres avant de certifier leur ordre final.

## Fichiers produits
- \`standings_overall_by_matchday.csv\`
- \`standings_home_by_matchday.csv\`
- \`standings_away_by_matchday.csv\`
- \`rescheduled_round_matches_register.csv\`
- \`standings_build_report.json\`

## Séparation Kenny
Ce traitement est une reconstruction descriptive des classements, pas un entraînement KTE. Les résultats directs sont utilisés uniquement si nécessaire au départage réglementaire de la table finale ; ils ne deviennent pas des variables H2H de prédiction. Aucun odds/cote, aucun match amical/coupe, aucune écriture Neon et aucun déploiement.
