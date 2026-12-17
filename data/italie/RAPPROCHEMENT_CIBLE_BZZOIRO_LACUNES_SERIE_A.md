# Rapprochement ciblé Bzzoiro — lacunes Italie Serie A

## Exécution contrôlée

- Workflow : KTE Italy Bzzoiro Source Availability Probe
- Run : 50062143923
- Commit du workflow : 46795102b50c909c416af7851f261c17d7cc8eba
- Artefact : 17120903619 (`kte-italy-bzzoiro-source-probe`)
- Rapport : `source_probe_report.json`
- Limite : 2 événements par saison, 6 événements au total, 12 appels API.
- Secret utilisé : `BZZOIRO_API_KEY_5` (masqué dans les logs).
- Résultat : succès, `errors=[]`, `training=false`, `neon_writes=false`.

## Résultat du rapprochement événementiel

Les six identifiants contrôlés sont :

| Saison | event_id | Identité événement |
|---|---:|---|
| 2023/24 | 312967 | correspondance exacte |
| 2023/24 | 312777 | correspondance exacte |
| 2024/25 | 307292 | correspondance exacte |
| 2024/25 | 307313 | correspondance exacte |
| 2025/26 | 1083 | correspondance exacte |
| 2025/26 | 1094 | correspondance exacte |

Pour chacun des six événements, le rapport indique :
- zéro nouvelle clé statistique présente dans la réponse actuelle ;
- zéro clé archivée absente de la réponse actuelle ;
- zéro valeur archivée nulle devenue non nulle dans la réponse actuelle ;
- les identifiants des détails d'événement correspondent aux identifiants demandés.

Nombre de clés par côté (domicile et extérieur, identique dans les comparaisons de chaque match) :
- 2023/24 : 47 pour event 312967 ; 50 pour event 312777 ;
- 2024/25 : 57 pour chacun des deux événements ;
- 2025/26 : 57 pour chacun des deux événements.

La réponse détaillée comprend les blocs `stats` (domicile, extérieur, première et deuxième mi-temps), `shotmap`, `momentum`, `average_positions` et `xg_per_minute`. La taille des blocs varie selon l'événement. Ces blocs sont des données post-match dans ce test ; leur présence ne prouve aucune disponibilité pré-match.

## Ce que ce test permet de conclure

1. L'accès Bzzoiro fonctionne pour les 12 appels de ce test.
2. Les six événements testés sont correctement identifiés.
3. Les réponses actuelles ne complètent aucun champ nul et n'ajoutent aucune clé au schéma des archives pour ces six événements.
4. Il n'y a donc aucune valeur nouvelle à réinjecter dans les archives sur la base de cet échantillon.

## Ce que ce test ne permet pas de conclure

- Il ne couvre que 6 événements sur les 1 140 matchs italiens archivés.
- Il ne démontre pas la couverture de tous les champs de tous les matchs.
- Il ne prouve pas que les statistiques existaient avant le coup d'envoi, ni le seuil H-3.
- Il ne récupère pas les dates effectives de transferts, les affiliations historiques, les preuves officielles, ni les données DataFC.
- Il ne transforme pas les cinq documents multi-saisons et les six traces DataFC en données sportives : ces 11 lignes sont des métadonnées, pas 11 lots de champs manquants.

## Rapprochement des 11 métadonnées

Le précédent audit reste valide :
- 5 documents multi-saisons : collecte historique (3 saisons), récupération équipe-joueur (2 saisons), audit typé (3 saisons), rapport Football Charts (3 saisons, agrégé), journal Football Charts (pièce jointe du même audit).
- 6 fichiers DataFC : traces du même pilote, bloqué HTTP 403 ; aucune saison ni dataset obtenu.

La récupération des données sous-jacentes doit se faire à partir des artefacts et enregistrements réels référencés par ces documents, et non en tentant de « remplir » les métadonnées elles-mêmes.

## Suite de travail et limites

La prochaine collecte doit être ciblée par domaine réel : statistiques équipe-match et joueur-match manquantes, xG manquant de l'événement 1428, affiliations et dates de transferts, compositions et preuves de publication. Avant toute collecte plus large, établir pour chaque champ la clé de jointure, la saison, le nombre de valeurs nulles, la source autorisée et le type de preuve attendu. Les appels Bzzoiro restent bornés et doivent s'arrêter en cas de HTTP 429.

Aucune archive brute n'a été modifiée par ce probe. Aucun entraînement KTE, aucune écriture Neon, aucun déploiement et aucune fusion de PR. Certification H-3 inchangée : **0 variable certifiée**. Les cotes, H2H, amicaux, coupes et valeurs financières de mercato restent exclus.
