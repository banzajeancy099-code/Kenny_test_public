# KPE — Kenny Player Evaluation

## Objectif
À partir du nom d'une équipe et d'une saison, constituer un registre joueur par joueur : chaque match réellement joué, les minutes, le rôle et les indicateurs adaptés à ce rôle.

## Sources à croiser
- FBref : match logs, minutes, titularisations et statistiques détaillées.
- Site officiel du club/de la compétition : effectifs, feuilles de match, compositions et remplacements.
- Transfermarkt : identité, historique des clubs et poste déclaré (pas une preuve de minutes).
- SofaScore et ESPN : recoupement des apparitions/minutes lorsque couverture et définitions sont compatibles.

Chaque observation doit conserver URL, horodatage de collecte, définition du champ et statut (corroborée, contradictoire, partielle, non vérifiée). Une source secondaire ne doit jamais écraser silencieusement une contradiction. Respecter les conditions d'utilisation et les limites d'accès des sites.

## Contrat de données v0.1
Placer trois CSV dans data/player_evaluation/input/<team_slug>_<season_slug>/ :
- players.csv : player_id,name,position
- appearances.csv : player_id,match_id,date,competition,opponent,minutes,started,source_url,observed_at
- player_match_stats.csv : player_id,match_id et métriques disponibles.

Le moteur produit JSON, Markdown et CSV des minutes match par match. Les champs manquants restent null. Les doublons et minutes invalides sont signalés.

## Axes par rôle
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
- Apparition uniquement si minutes positives ; être sur le banc ne compte pas.
- Minutes observées match par match, jamais estimées depuis les titularisations.
- Compétitions séparées ; amicaux exclus du périmètre championnat.
- Aucune statistique manquante transformée en zéro.
- Pas de cotes, pas de H2H, pas d'imputation ni fuite temporelle.
- Pas d'écriture Neon, pas d'entraînement KTE, pas de déploiement.

## Limite explicite de cette version
Le moteur de calcul et son contrat CSV sont créés. L'acquisition automatique et le rapprochement d'identité multi-sites ne sont PAS encore intégrés/certifiés. Le workflow ne prétend pas avoir recherché le web si aucune collecte sourcée n'a été fournie.

## Exécution locale
PYTHONPATH=src python -m kenny_player_evaluation.cli --team "Genoa" --season "2023/24" --input-dir data/player_evaluation/input/genoa_2023_24 --output-dir data/player_evaluation/output/genoa_2023_24
