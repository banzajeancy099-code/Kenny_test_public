# Italie — audit complémentaire des 11 métadonnées sans saison unique

## Objet

Ce rapport complète l'examen des 334 lignes initialement dépourvues de saison supérieure. Les 323 observations attribuables à une saison restent inchangées. Les 11 lignes restantes ont été réexaminées à partir des artefacts sources eux-mêmes, et non uniquement à partir du CSV de classement.

**Décision :** les 11 lignes sont maintenant décrites par leur périmètre réel. Elles ne doivent pas recevoir artificiellement une saison unique : 5 couvrent plusieurs saisons et 6 sont des traces de découverte DataFC sans jeu de données de saison récupéré.

## Résultat

| Groupe | Nombre de lignes | Conclusion |
|---|---:|---|
| Journaux / rapports multi-saisons | 5 | Périmètre saisonnier explicite, mais plusieurs saisons |
| Métadonnées DataFC | 6 | Découverte générale Serie A, aucune saison récupérée |
| **Total** | **11** | **11/11 examinées, 0 observation sportive à attribuer** |

## Détail des 5 métadonnées multi-saisons

| Ligne source | Artefact / run | Périmètre confirmé | Conclusion et limites |
|---|---|---|---|
| `italy_historical_collection.log` | 17029916498 / 49833693697 | Serie A 2023/24, 2024/25 et 2025/26 ; rapport de collecte avec 380 événements annoncés par saison | Journal opérationnel couvrant trois saisons. Le rapport source indique une collecte expérimentale terminée avec erreurs ; il ne certifie ni la disponibilité pré-match ni l'admissibilité des champs. |
| `italy_team_player_stats_recovery.log` | 17039559991 / 49889088657 | 2024/25 et 2025/26 ; 20 équipes par saison, 40 appels terminés | Journal de récupération d'agrégats équipe-joueur. Les rapports portent explicitement `COLLECTED_EXPLORATORY_NOT_CERTIFIED` et `not_established_retrospective_aggregate`. Ce n'est pas une ligne de match ou de joueur isolée. |
| `typed_audit_report.json` | 17045287054 / 49896488398 | 2023/24, 2024/25 et 2025/26 ; 380 matchs et 760 observations équipe-match par saison | Rapport de contrôle de types/couverture. 67, 69 et 73 clés statistiques distinctes par saison. Contrôle xG 2025/26 incomplet : 759 observations sur 760 pour les champs concernés ; intégrité globale non validée. Audit sans appel API, entraînement ni écriture Neon. |
| `audit.json` | 17049769296 / 49907539030 | 1 140 résultats Football Charts, 380 par saison sur 2023/24–2025/26 | Rapport rétrospectif : aucun identifiant match stable, aucune mi-temps, aucun temps de but, aucune colonne de statistiques ni date de publication. Certification temporelle explicitement non établie. |
| `football_charts_italy_audit.log` | 17049769296 / 49907539030 | Même audit Football Charts couvrant les trois saisons | Journal opérationnel du même audit que le JSON précédent ; il ne constitue pas une seconde source indépendante ni une observation de match supplémentaire. |

## Détail des 6 métadonnées DataFC

Les six lignes proviennent de deux artefacts du même run DataFC 49897710313 :

| Fichiers | Artefact | Constat |
|---|---:|---|
| `pilot_report.json`, `search_results.json`, `search_signature.json` | 17045228366 | Périmètre déclaré : Italy / Serie A, découverte du tournoi et liste des saisons. Une requête réseau ; accès fournisseur bloqué HTTP 403 ; aucun jeu de saison récupéré. |
| Les trois mêmes types de fichiers | 17046341561 | Deuxième copie d'artefact du même run et du même résultat : une requête réseau, HTTP 403, aucun jeu de saison récupéré. |

Les deux lots DataFC sont des copies de traces du même pilote, pas deux récupérations saisonnières indépendantes. Les signatures décrivent les fonctions disponibles ; elles ne prouvent pas qu'un endpoint a livré des données. L'état du fournisseur reste `provider_access_blocked`.

## Registre de décision final

- Les 5 lignes multi-saisons gardent leur portée multi-saisons ; ne pas les dupliquer artificiellement en trois ou deux observations saisonnières.
- Les 6 lignes DataFC gardent le statut `NON_SEASON_SPECIFIC_METADATA` ; ne pas inventer une saison à partir du seul nom Serie A.
- Les deux artefacts DataFC sont signalés comme copies du même pilote ; les fichiers originaux restent conservés.
- Les journaux et rapports d'audit ne sont pas des observations sportives et ne deviennent pas des variables KTE.
- Les agrégats rétrospectifs restent descriptifs ; aucun snapshot ni rapport ne prouve une disponibilité avant le coup d'envoi.
- Aucune donnée brute n'a été modifiée.

## Bilan du lot de 334

| Statut | Nombre |
|---|---:|
| Saison unique attribuée | 323 |
| Métadonnées multi-saisons documentées | 5 |
| Métadonnées non saisonnières documentées | 6 |
| Non examinées | 0 |
| **Total** | **334** |

**Certification H-3 : 0.** Aucun entraînement KTE, aucune écriture Neon, aucun déploiement. Aucun nouvel appel Bzzoiro ou DataFC n'a été effectué pendant cet audit complémentaire. Les exclusions concernant les cotes, le H2H, les amicaux, les coupes et les données financières de mercato restent inchangées.
