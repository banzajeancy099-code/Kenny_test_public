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


## Contrôle externe des classements finaux
Les rangs et points calculés pour les 20 clubs de chaque saison ont été comparés aux classements officiels publiés par la Lega Serie A :
- 2023/24 : Comunicato Ufficiale n. 258 du 3 juin 2024.
- 2024/25 : Comunicato Ufficiale n. 247 du 26 mai 2025.
- 2025/26 : Comunicato Ufficiale n. 199 du 25 mai 2026.

Résultat du contrôle : 20/20 clubs par saison concordent sur le rang et les points (60/60 au total). Les égalités de points sont ordonnées avec les confrontations directes et les autres critères FIGC ; aucune procédure de tirage au sort n'est simulée. Sources : [classement 2023/24](https://img.legaseriea.it/vimages/665da015/258%20-%20classifica%20Serie%20A%20TIM%202023-2024.pdf), [classement 2024/25](https://img.legaseriea.it/vimages/68347c5e/247%20-%20classifica%20Serie%20A%20Enilive%202024-2025.pdf), [classement 2025/26](https://images.legaseriea.it/image/private/fl_attachment/prd/qh1hx4kdoeqm5bxyn9lo.pdf).

## Vérification officielle des matchs en blocs ultérieurs
Le registre contient 16 matchs repérés dans des blocs source ultérieurs. La date effective est corroborée par les documents officiels disponibles, notamment :
- 2023/24 : [CU 125 — programmation de la 21e journée](https://img.legaseriea.it/vimages/6585a109/125%20-%20anticipi%20e%20posticipi%20Serie%20A%20TIM%2023-24%20%20%2820%5E-27%5E%29.pdf), [CU 238 — récupération Atalanta–Fiorentina](https://img.legaseriea.it/vimages/663e4928/238%20-%20recupero%20Atalanta-Fiorentina%20Serie%20A%20TIM%2023-24.pdf), et [rapport officiel Udinese–Roma](https://img.legaseriea.it/vimages/663ca231/2023-24_A_UNICO_UNI_36_LECUDI.pdf).
- 2024/25 : [CU 86 — programmation des 19e/20e journées](https://www.parmacalcio1913.com/wp-content/uploads/2024/11/86-anticipi-e-posticipi-Serie-A-Enilive-24-25-19-20%5E.pdf), [CU 155 — récupération Bologna–Milan et reprise Fiorentina–Inter](https://img.legaseriea.it/vimages/679d1d0c/155%20-%20Serie%20A%20Enilive%20Recupero%20Bologna-Milan%20%289%5Eg%29%20e%20Prosecuzione%20Fiorentina-Inter%20%2814%5Eg%29.pdf).
- 2025/26 : [annonce officielle de la 16e journée scindée et de ses quatre récupérations](https://www.legaseriea.it/serie-a/news/16-giornata-parte-1-due-giorni-di-sfide-delicate), [récupération Milan–Como](https://www.legaseriea.it/serie-a/news/stasera-si-recupera-milan-como).

Limite conservée : ces pièces confirment les dates et certains motifs des rencontres citées, mais le registre de 16 lignes reste explicitement un registre de blocs ultérieurs ; il ne transforme pas automatiquement chaque occurrence en « report administratif » sans preuve propre à chaque match. Les dates de jeu restent la seule base de comptabilisation des points.

## Calendrier complet des rencontres jouées

Le générateur exporte aussi `calendar_fixtures.csv`, avec une ligne par rencontre jouée : saison, journée attribuée dans l'archive, date enregistrée, date réelle de jeu, domicile, extérieur, score, statut `PLAYED_FINAL` et ligne source. Le contrôle CI exige 1 140 rencontres uniques (380 par saison).

Limite de provenance : les archives TXT utilisées ne conservent pas systématiquement la date initialement programmée ni l'heure de coup d'envoi. Ces deux champs restent donc vides ; ils ne sont pas reconstruits à partir de la date réelle. Le calendrier est complet pour les rencontres effectivement jouées, mais pas un historique complet des annonces de programmation et de leurs modifications. Le registre séparé des blocs ultérieurs permet de repérer les candidates à report/reprogrammation.

## Fichiers produits
- \`standings_overall_by_matchday.csv\`
- \`standings_home_by_matchday.csv\`
- \`standings_away_by_matchday.csv\`
- \`rescheduled_round_matches_register.csv\`
- \`standings_build_report.json\`

## Séparation Kenny
Ce traitement est une reconstruction descriptive des classements, pas un entraînement KTE. Les résultats directs sont utilisés uniquement si nécessaire au départage réglementaire de la table finale ; ils ne deviennent pas des variables H2H de prédiction. Aucun odds/cote, aucun match amical/coupe, aucune écriture Neon et aucun déploiement.


## Horaires visibles dans les archives de résultats — distinction importante
Le générateur conserve désormais, séparément, le champ `archive_listed_kickoff_time` lorsqu'une heure figure dans la ligne OpenFootball d'un résultat. Ce champ n'est ni la date initialement prévue ni une preuve de la première programmation officielle. Les champs `scheduled_date` et `kickoff_time` restent vides tant qu'une communication officielle datée n'a pas été rapprochée du match. Le nom de champ `archive_listed_kickoff_time` préserve la provenance et évite de présenter une heure de l'archive de résultats comme l'historique officiel de programmation.


## OpenFootball kickoff-time parsing correction

The source prints a kickoff time once for a same-date kickoff group; subsequent fixture rows in that group may omit the repeated time. The parser carries the latest explicit time forward only until the next date heading, and records `archive_kickoff_time_source` as `EXPLICIT_LINE` or `INHERITED_SAME_DATE_GROUP`. This recovers archive-listed match kickoff times; it does not establish the original pre-season schedule date/time. The original schedule fields remain separate and blank until supported by dated official schedule notices.
