# Serie A 2023/24 — clôture de l'examen manuel des 21 lignes prioritaires

**Source de travail :** artefact GitHub Actions du run 50452011051, fichier `serie_a_2023_24_partial_137_source_page_audit.csv`.
**Périmètre :** les 21 lignes marquées `MANUAL_CONFIRMATION_REQUIRED` (numéros de recherche ci-dessous).
**Décision :** examen des mouvements terminé au niveau documentaire disponible. Aucune ligne n'est certifiée pour l'entraînement.

## Registre final des décisions

| Ligne | Joueur | Identifiant Transfermarkt | Identifiant Bzzoiro observé | Décision finale | Mouvement retenu / correction |
|---:|---|---:|---:|---|---|
| 24 | Luis Muriel | 119228 | 9577 | CONFIRMÉ — mouvement | Atalanta → Orlando City, transfert définitif annoncé le 15/02/2024. |
| 36 | Elio Capradossi | 238947 | 10700 | PARTIEL — mécanisme à corroborer | Lecco annonce le joueur ; la libération/forme exacte depuis Cagliari n'est pas établie par cette seule preuve. |
| 42 | Viktor Kovalenko | 203842 | 98473 | CONFIRMÉ — prêt | Atalanta → Empoli, prêt annoncé le 25/08/2023. |
| 47 | Pierluigi Frattali | 43217 | 117200 | CONFIRMÉ — arrivée/retour, mécanisme à ne pas surinterpréter | Bari → Frosinone, annonce de retour le 29/08/2023. |
| 50 | Luigi Canotto | 188436 | 124346 | REJET — ligne inversée et contrepartie obsolète | Ce n'est pas une arrivée depuis Reggina : Frosinone → Cosenza en prêt avec option (01/09/2023). |
| 51 | Lorenzo Palmisani | 705355 | 27798 | REJET — ligne inversée | Frosinone → Olbia en prêt (29/08/2023), pas Olbia → Frosinone. |
| 53 | Mehdi Bourabia | 131731 | 99677 | CONFIRMÉ — transfert définitif | Frosinone → Kayserispor (09/02/2024). |
| 54 | Karlo Lulić | 240252 | 117234 | CONFIRMÉ — transfert définitif | Frosinone → Bari (03/01/2024). |
| 55 | Luigi Canotto | 188436 | 124346 | CONFIRMÉ — forme juridique corrigée | Frosinone → Cosenza en prêt avec option (01/09/2023), pas transfert définitif. Même événement que ligne 50 : ne pas compter deux mouvements. |
| 57 | Gennaro Borrelli | 459988 | 2207 | CONFIRMÉ — prêt avec option | Frosinone → Brescia (01/09/2023). |
| 90 | Leander Dendoncker | 168157 | 1970 | CONFIRMÉ — prêt avec option | Aston Villa → Napoli (26/01/2024). |
| 92 | Brandon Soppy | 546880 | 7637 | CONFIRMÉ — prêt | Atalanta → Torino (31/08/2023). |
| 102 | Brandon Soppy | 546880 | 7637 | CONFIRMÉ — résiliation + mouvement suivant | Fin anticipée du prêt Torino ; Atalanta annonce ensuite le prêt à Schalke (01/02/2024). Ne pas encoder comme un retour définitif à Atalanta. |
| 120 | Zinedin Smajlović | 958649 | 50124 | PARTIEL — origine/formule non prouvées | Lecce confirme sa présentation comme recrue ; la page ne suffit pas à certifier Täby FK comme club cédant ni la formule exacte. |
| 121 | Nicola Sansone | 82048 | 98486 | PARTIEL — statut antérieur non prouvé | Lecce confirme son arrivée ; le statut « sans club » et la date de fin du contrat précédent demandent une preuve distincte. |
| 125 | Youssef Maleh | 324377 | 1829 | CONFIRMÉ — prêt avec option | Lecce → Empoli (31/08/2023), pas transfert définitif. |
| 127 | Marcin Listkowski | 291276 | 48562 | CONFIRMÉ — prêt | Lecce → Lecco (18/01/2024), pas transfert définitif. |
| 128 | Zinedin Smajlović | 958649 | 50124 | CONFIRMÉ — prêt temporaire | Lecce → Lecco (18/01/2024). |
| 129 | Youssef Maleh | 324377 | 1829 | REJET — contrepartie historique | Fiorentina → Lecce est le prêt de janvier 2023 ; ce n'est pas le départ 2023/24. Le mouvement 2023/24 est Lecce → Empoli (ligne 125). |
| 130 | Andrei Moțoc | 816930 | 55017 | REJET — sens et contrepartie incorrects | Salernitana → Legnago en prêt temporaire (23/08/2023) ; Siena est une contrepartie antérieure. |
| 131 | Jovane Cabral | 448466 | 1241 | CONFIRMÉ — fin anticipée de prêt | Résiliation du prêt de Sporting à Salernitana (01/02/2024) ; ce n'est pas une vente définitive. |

## Contrôle des identités

Les deux identifiants numériques figurent dans l'artefact d'audit et les correspondances de nom/club ont été relevées. Toutefois, le contrôle de correspondance Transfermarkt ↔ Bzzoiro porte explicitement `NOT_PROVEN` pour les 21 lignes. Les noms identiques, même accompagnés d'un club concordant, ne prouvent pas à eux seuls l'équivalence des identifiants. **Aucun crosswalk d'identité n'est certifié.**

## Dates

Les dates de ce registre sont des dates d'annonce extraites des sources externes et concordent avec la source map pour les 21 lignes. Elles ne sont pas des dates d'enregistrement fédéral ni nécessairement des dates d'effet contractuel. Les cas partiels et les lignes rejetées ne deviennent pas des mouvements certifiés par la seule présence d'une date d'annonce.

## Déduplication et décision d'entraînement

- Les lignes 50 et 55 décrivent le même mouvement de Luigi Canotto ; une seule opération doit être conservée après rapprochement.
- Les lignes 125 et 129 concernent Youssef Maleh, mais la ligne 129 est historique et doit être écartée du périmètre 2023/24.
- Les lignes 92 et 102 décrivent deux étapes distinctes pour Brandon Soppy.
- Les lignes 120 et 128 décrivent deux mouvements distincts pour Zinedin Smajlović.
- Les fins de prêt (102 et 131) doivent être représentées comme événements de fin de prêt, et non comme transferts définitifs.

**Statut final :** `MANUAL_MOVEMENT_REVIEW_COMPLETED_IDENTITY_AND_REGISTRATION_NOT_CERTIFIED`.

**Éligibilité KTE :** 0/21. Toutes les lignes restent exclues de l'entraînement tant que l'identité source, la date d'effet requise et les éléments d'enregistrement ne sont pas validés selon les règles KTE.

**Effets système :** aucun appel Bzzoiro ; aucune écriture Neon ; aucun entraînement ; aucun déploiement ; aucune cote.
