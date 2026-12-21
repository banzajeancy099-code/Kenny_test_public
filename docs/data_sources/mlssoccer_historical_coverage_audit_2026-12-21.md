# MLSsoccer.com — audit de couverture historique et des statistiques joueurs

Date : 2026-12-21
Statut : SOURCE_CANDIDATE_MLS_ONLY — NOT_CERTIFIED

## Résumé

Le site officiel MLS expose des statistiques joueurs de saison et des journaux de match individuels. Les minutes sont explicitement affichées sous `Mins`, avec `GP`, `GS`, `Sub` et, dans le journal, `Appearance` (Starter/Substitute). Les catégories visibles du portail sont General, Passing, Attacking, Defending et Goalkeeping.

Cette vérification établit l'existence de ces champs/pages, mais ne prouve pas que chaque métrique est disponible pour chaque joueur, chaque match et chaque saison historique. Aucun endpoint officiel d'export/API stable n'a été validé pendant cet audit.

## Éléments vérifiés

### 1. Statistiques agrégées et profondeur historique
- Page officielle des statistiques joueurs : https://www.mlssoccer.com/stats/players/
- La table générale expose notamment Player, Club, GP, GS, Mins, Sub, G, Pass%, A, Conv%, SOT, KP, xG, F, FS, OFF, YC et RC.
- Exemple de profil historique : Tim Howard affiche des saisons de 1998 à 2019, avec GP, GS et Mins ; les saisons anciennes contiennent des champs à zéro pour plusieurs métriques avancées. Ces zéros historiques ne doivent pas être interprétés comme preuve d'absence réelle d'événements ou de couverture uniforme.
- Exemple Hany Mukhtar : statistiques de saison de 2020 à 2026, et une section distincte MLS Cup Playoffs.

### 2. Journal match par match
- Exemple officiel : https://www.mlssoccer.com/players/lionel-messi/match-log/
- Colonnes exposées : Date, Competition, Match, Result, Mins, Appearance, G, xG, A, Conv%, SOT, Pass%, FC, FS, OFF, YC, RC.
- Un exemple de match montre `Mins` et `Appearance` Starter/Substitute.
- Le filtre `All Competitions` peut inclure des matches internationaux dans une fiche joueur. Kenny doit filtrer explicitement la compétition MLS voulue et exclure les friendlies non pertinentes.

### 3. Familles statistiques
- Le portail expose des onglets General, Passing, Attacking, Defending et Goalkeeping.
- Les colonnes exactes visibles dans les pages récupérées varient selon la famille et le rôle. L'audit n'a pas établi un dictionnaire complet, stable et historique de toutes les colonnes de chaque onglet.
- Ne pas supposer que les métriques avancées (ex. xG, interceptions, récupérations, pressions, duels) sont disponibles uniformément sur toute la profondeur historique.

## Limites et risques de données

1. Couverture historique non uniforme : les profils affichent de très anciennes saisons, mais cela ne garantit pas que les métriques avancées existent depuis 1996.
2. Minutes par match : confirmées dans le journal visible, mais exhaustivité de toutes les saisons et de tous les joueurs non encore mesurée.
3. Joueurs sans apparition : un journal de matchs joués ne prouve pas à lui seul la présence dans le groupe des remplaçants non entrés ou des joueurs absents.
4. Compétitions : `All Competitions` peut mélanger MLS, playoffs et matches internationaux ; filtrage obligatoire par compétition et saison.
5. Accès technique : les pages sont rendues dynamiquement ; aucun endpoint d'ingestion public, documenté et stable n'a été validé. Ne pas scraper ni intégrer avant validation des conditions d'utilisation et d'un mode d'accès autorisé.
6. Valeurs nulles/zéro : distinguer zéro réel, champ non collecté et valeur manquante. Ne jamais remplir les absences par zéro.

## Décision Kenny

- KPE : candidat pour l'évaluation des joueurs MLS si la saison et les métriques nécessaires passent un audit de complétude par match.
- KTE : candidat pour les analyses de clubs MLS, sous réserve de vérifier les données d'équipe et les événements de match.
- KAE : aucune décision d'intégration prise.
- Genoa / Serie A 2023-24 : hors périmètre. Cette source ne peut pas contrôler les 858 lignes Bzzoiro Genoa.
- Certification : non accordée.
- Entraînement : non autorisé par cet audit.
- Neon : aucune écriture.

## Protocole avant toute intégration

1. Choisir une saison MLS précise et une compétition précise.
2. Constituer la liste complète des fixtures depuis une source autorisée.
3. Pour chaque fixture, vérifier les joueurs de départ, remplaçants entrés et remplaçants non entrés à partir d'une feuille de match officielle.
4. Comparer les minutes par joueur et fixture avec une deuxième source indépendante.
5. Produire une matrice de couverture par champ, saison, compétition, rôle et statut d'apparition.
6. Documenter la licence, les conditions d'utilisation, le mode d'accès et la stabilité technique avant toute collecte automatisée.
7. N'autoriser la certification qu'après mesure de complétude et résolution des divergences.

## Sources consultées

- https://www.mlssoccer.com/stats/players/
- https://www.mlssoccer.com/players/lionel-messi/match-log/
- https://www.mlssoccer.com/players/tim-howard/stats/
- https://www.mlssoccer.com/news/soccer-analytics-101
- https://www.mlssoccer.com/league-reports/competition-guidelines/