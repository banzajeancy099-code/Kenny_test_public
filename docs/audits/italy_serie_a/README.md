# Audit consolidé – Italie, Serie A (2023/24 à 2025/26)

Ce dossier regroupe les décisions et constats des audits de données de la Serie A italienne.

## Périmètre
- 1 140 matchs historiques : 380 par saison, 20 clubs et 38 journées.
- 2 290 journaux de match par joueur.
- Statistiques saisonnières : 60 fichiers équipe-saison, 20 par saison et 2 403 lignes joueur-équipe.
- Transferts : 9 247 enregistrements bruts et 389 groupes de répétitions candidates.

## Inventaire complet des fichiers de données
Voir [l'inventaire détaillé des deux artefacts GitHub Actions](data_inventory.md) : catégories de fichiers, chemins exacts, volumes par saison, rapports et limites probatoires.\n\nVoir aussi le [rapport d'audit qualité des données](data_quality_audit.md) : couverture métrique match par match, xG, rapprochement intégral des journaux joueurs, transferts, doublons candidats et données récupérables dans les archives.

## Décisions en vigueur
1. Les 389 groupes de transferts sont conservés.
2. Les 411 lignes excédentaires restent des candidates au dédoublonnage, sans suppression.
3. Les données brutes sont préservées.
4. Aucun match, aucune journée et aucun événement sportif ne sont supprimés.
5. Les statistiques saisonnières d'équipe sont validées structurellement et rapprochées des journaux de match, mais ne sont pas certifiées comme disponibles avant chaque coup d'envoi.
6. Aucune statistique saisonnière rétrospective n'est admise comme prédicteur pré-match KTE tant que la preuve temporelle n'est pas établie.

## Sources GitHub Actions
- Collecte historique : [run 49833693697](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49833693697), artefact `kte-italy-bzzoiro-historical-collection` (ID 17029916498).
- Récupération des statistiques équipe-saison : [run 49986012644](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49986012644), artefact `kte-italy-player-season-recovery` (ID 17084998349).
- Couverture typée des statistiques équipe-match : [run 49896488398](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49896488398), artefact ID 17045287054.
- Découverte DataFC : [run 49897710313](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49897710313), artefacts IDs 17045228366 et 17046341561 (accès SofaScore bloqué HTTP 403).
- Audit Football Charts : [run 49907539030](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49907539030), artefact ID 17049769296 (résultats FT seulement, sans preuve temporelle).
- Statistiques descriptives club-saison : [runs 49891711866](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49891711866) et [49892297081](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49892297081), 60 fichiers par artefact.
- Récupérations équipe-joueur intermédiaires : runs [49889088657](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49889088657), [49983406315](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49983406315) et [49984360650](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49984360650). Elles sont partielles ou en dry-run et ne remplacent pas l'artefact final.

## Limites probatoires
Les agrégats de fin de saison et les journaux rétrospectifs ne démontrent pas la disponibilité pré-match. Les dates de transfert ne démontrent pas à elles seules la date légale d'enregistrement. Les groupes candidats ne doivent donc pas être supprimés automatiquement.

## Opérations interdites/non réalisées dans cet audit
- Aucun nouvel appel Bzzoiro.
- Aucune écriture Neon.
- Aucun entraînement KTE.
- Aucun déploiement.
- Aucune suppression de données brutes, de matchs ou de journées.

Voir [décision transferts](transfer_duplicate_decision.md), [audit statistiques saisonnières](team_season_stats_audit.md), [inventaire complet des données](data_inventory.md) et [manifest JSON](audit_manifest.json).
