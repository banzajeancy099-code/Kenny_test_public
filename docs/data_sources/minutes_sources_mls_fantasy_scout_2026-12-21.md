# Evaluation des sources de minutes — MLSsoccer.com et Fantasy Football Scout

Date de vérification : 2026-12-21
Projet : KPE — audit indépendant des minutes Genoa, Serie A 2023/24
Branche : kpe-bzzoiro-genoa-bench-audit

## Décision pour Genoa 2023/24

Aucune des deux sources ne peut être utilisée pour contrôler les 858 lignes Bzzoiro du Genoa :
- MLSsoccer.com est une source officielle et expose un journal de match par joueur avec date, compétition, adversaire, minutes (Mins) et statut d'apparition. La couverture est centrée sur les compétitions MLS ; aucune couverture de la Serie A italienne n'a été établie.
- Fantasy Football Scout propose un Minutes Tracker pour les joueurs de Premier League, y compris les compétitions domestiques et européennes selon ses descriptions publiques. L'outil est réservé aux membres/abonnés. Il n'apporte pas de données Genoa/Serie A et aucune API ou export machine-readable public n'a été vérifié.

État de l'audit Genoa : ces sources n'ont fourni aucune ligne de données pour le comparatif. Ne pas les utiliser pour remplir des minutes manquantes, certifier Bzzoiro ou lancer un entraînement.

## Évaluation détaillée

### MLSsoccer.com
- Source : https://www.mlssoccer.com/players/sergio-busquets/match-log/
- Structure visible : Date, Competition, Match, Result, Mins, Appearance, puis statistiques joueur.
- Intérêt : candidat solide pour un futur connecteur MLS ; le champ Mins et le statut Starter/Substitute sont directement visibles.
- Limite : périmètre MLS/compétitions associées. Non pertinent pour Genoa en Serie A 2023/24.
- Statut Kenny : FUTURE_MLS_ADAPTER_CANDIDATE, non intégré, non certifié.

### Fantasy Football Scout
- Minutes Tracker : https://www.fantasyfootballscout.co.uk/2026/03/14/track-the-minutes-of-every-fpl-player-on-our-line-ups-page
- Description publique : minutes et titularisations par joueur Premier League, y compris coupes domestiques et européennes ; zéro signifie joueur dans le groupe resté sur le banc ; carré blanc signifie absent du groupe.
- Accès : outil annoncé dans l'espace membres/abonnés.
- Limite : périmètre Premier League ; interface graphique destinée aux membres. Aucun accès programmatique/export autorisé et stable n'a été établi.
- Statut Kenny : FUTURE_EPL_REFERENCE_ONLY, non intégré, non certifié.

## Règles de certification inchangées
- Bzzoiro reste la source de référence actuellement validée pour les données KPE Genoa 2023/24.
- Ne jamais convertir une donnée absente en zéro.
- Distinguer titulaire, remplaçant entré, remplaçant non entré et joueur absent du groupe.
- Comparer les minutes uniquement à fixture et identité joueur confirmées ; conserver la convention de calcul de chaque source.
- Pas d'entraînement, pas d'écriture Neon et pas de modification des statuts de certification à la suite de cette évaluation.

## Conclusion
Ces deux pistes sont pertinentes pour des connecteurs futurs dédiés à la MLS et à la Premier League, mais elles ne résolvent pas le besoin actuel : une source indépendante accessible couvrant la Serie A 2023/24, match par match, pour Genoa.