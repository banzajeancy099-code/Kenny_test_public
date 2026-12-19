# KPE — Kenny Player Evaluation

## Objectif
À partir du nom d'une équipe et d'une saison, constituer un registre joueur par joueur : chaque match réellement joué, les minutes exactes, le rôle et les indicateurs adaptés à ce rôle.

## Collecte Bzzoiro intégrée — pilote Genoa 2023/24
Le collecteur utilise l'API Football v2 en lecture seule :
- `GET /api/v2/teams/?name=Genoa&gender=M` pour résoudre l'identité de l'équipe.
- `GET /api/v2/events/?team_id=...&league_id=4&date_from=2023-08-01&date_to=2024-06-30&status=finished` pour obtenir les rencontres de Serie A.
- `GET /api/v2/events/{event_id}/player-stats/` pour les lignes individuelles du match.

**Champ de minutes utilisé : `minutes_played`**, fourni par Bzzoiro pour chaque joueur de l'effectif du match. Les joueurs à 0 minute sont exclus du registre des apparitions. Les minutes supplémentaires peuvent faire dépasser 90. Aucune minute n'est calculée à partir des titulaires, incidents ou scores.

Authentification : `Authorization: Token ...`, clé prioritaire `BZZOIRO_API_KEY_5`, secours `BZZOIRO_API_KEY`. Le collecteur n'appelle jamais les endpoints odds, predictions ou H2H.

Le workflow manuel est prérempli pour Genoa / 2023/24 et lit les clés dans les GitHub Actions Secrets. Il collecte la Serie A uniquement (league_id=4) ; la Coppa Italia restera un périmètre distinct à ajouter après identification de son competition ID et collecte séparée.

## Sources complémentaires
- FBref : contrôle secondaire des match logs, postes et totaux.
- Lega Serie A : feuilles de match officielles et contrôle de participation.
- SofaScore / ESPN : recoupement facultatif si définitions et couverture compatibles.
Les désaccords restent visibles. Une source secondaire n'écrase pas Bzzoiro en silence.

## Contrat de données
Le collecteur produit :
- `players.csv` : `player_id,name,position`
- `appearances.csv` : `player_id,match_id,date,competition,opponent,minutes,started,source_url,observed_at`
- `player_match_stats.csv` : métriques individuelles disponibles par joueur et match
- `collection_audit.json` : périmètre, compteurs, total des minutes et statut de contrôle.

Les champs absents restent vides/null. Le champ minute absent ou invalide entraîne un échec fermé, pas une estimation.

## Axes par rôle
- Gardien : tirs cadrés subis, arrêts, buts encaissés, sorties, jeu au pied (à ajouter selon couverture).
- Défenseur central : duels aériens/au sol, interceptions, relance.
- Latéral/piston : défense, dribbles, progressions, centres, passes menant à un tir.
- Milieu défensif : interceptions, duels, relance, passes progressives/pénétrantes.
- Relayeur : organisation, progression, relance, percussion.
- Milieu offensif : création, xG assisté, percussion, passes pénétrantes.
- Ailier : dribbles, courses progressives, création, tirs/xG.
- Avant-centre : tirs, buts/xG, création, jeu aérien offensif.

## Méthode
Séparer exécution des tâches du rôle et efficacité/stabilité. Montrer volume, taux de réussite, par-90 et couverture, sans score global unique. Interpréter avec adversaire, possession, score, système, rôle et minutes. Le rôle peut varier selon le match et doit être validé.

## Garde-fous Kenny
- Apparition uniquement si `minutes_played > 0` ; banc sans temps de jeu exclu.
- Minutes observées match par match, jamais estimées.
- Compétitions séparées ; amicaux exclus.
- Aucune statistique manquante transformée en zéro.
- Pas de cotes, pas de H2H, pas d'imputation ni fuite temporelle.
- Pas d'écriture Neon, pas d'entraînement KTE, pas de déploiement.

## Statut
Le client et le collecteur Bzzoiro sont implémentés et testés sur réponses simulées. Le vrai export Genoa n'est pas encore certifié tant que le workflow n'a pas été exécuté avec les secrets et que les totaux ne sont pas rapprochés des sources indépendantes.


## Correctifs de qualité — filtre d'équipe, compositions et couverture
- Chaque ligne de joueur ayant `minutes_played > 0` doit porter un `team_id`. Une ligne sans équipe bloque la collecte ; les joueurs de l'adversaire sont exclus avant création des joueurs, apparitions et statistiques.
- Chaque match est contrôlé sur `league_id`, statut terminé, période 2023-08-01 à 2024-06-30, présence du Genoa et unicité de l'identifiant. Le contrôle de saison attend 38 matchs ; tout autre nombre garde un statut de revue obligatoire.
- Les titularisations ne sont plus déduites d'un champ absent ou d'une valeur par défaut. Elles sont établies uniquement à partir de `/events/{id}/lineups/` lorsque `lineup_status=confirmed`. Si la composition n'est pas confirmée, `started` reste vide/inconnu.
- Le rapport expose la couverture de chaque métrique, la couverture des compositions confirmées et les identifiants d'équipe présents. Les métriques absentes restent vides/null et ne sont pas converties en zéro.
- Le statut demeure descriptif et exige un rapprochement indépendant ; aucun entraînement, écriture Neon ou déploiement n'est autorisé.
