# KPE — Lot 001 de vérification des remplaçants à faible confiance

- Périmètre : 100 matchs distincts, Serie A 2023/24, sélectionnés parmi les matchs comportant au moins une observation de remplaçant classée `low`.
- Observations low-confidence associées à ce lot : 261.
- Matchs avec rapport officiel Lega Serie A identifié pendant cette première passe : 1/100.
- Matchs dont le rapport officiel et la chronologie des remplacements restent à retrouver/contrôler : 99/100.
- Match contrôlé : event_id `312750`, Empoli–Hellas Verona, 19/08/2023. Rapport officiel : https://img.legaseriea.it/vimages/64e34981/2023-24_A_UNICO_UNI_1_EMPVER.pdf (pages 2–3 : compositions et chronologie).
- La source officielle confirme les compositions et les remplacements, mais ne suffit pas à confirmer le rôle tactique exact de chaque remplaçant. Aucun rôle n'est donc promu automatiquement à haute confiance.
- Statut du lot : `IN_PROGRESS_NOT_CERTIFIED`.
- Garde-fous : aucun entraînement, aucune écriture Neon, aucune donnée de cotes, aucun H2H, aucune modification des sources brutes.

## Event IDs inclus

`312750,312751,312752,312753,312754,312755,312756,312757,312758,312759,312760,312761,312762,312763,312764,312765,312766,312767,312768,312769,312770,312771,312772,312773,312774,312775,312776,312777,312778,312779,312780,312781,312783,312784,312785,312786,312787,312788,312789,312790,312791,312792,312793,312795,312796,312797,312798,312799,312800,312801,312802,312803,312804,312805,312806,312807,312808,312809,312810,312811,312812,312813,312814,312815,312816,312817,312818,312819,312820,312821,312822,312823,312824,312825,312826,312827,312828,312829,312830,312831,312832,312833,312834,312835,312836,312837,312838,312839,312840,312841,312842,312843,312845,312847,312848,312850,312851,312852,312853,312854`

## Prochaine étape

Récupérer pour chacun des 99 matchs restants le rapport officiel Lega Serie A ou, à défaut, une feuille de match officielle du club, puis enregistrer séparément : présence sur le banc, minute d'entrée, joueur remplacé, formation de départ, éventuelle évolution de formation et niveau de preuve du rôle. Les rôles tactiques inférés restent distincts des rôles explicitement documentés.


## Mise à jour de la recherche officielle — 24 décembre 2026

La recherche web a permis d'identifier des sources officielles supplémentaires pour le même premier groupe de rencontres de la J1 2023/24 :

| Event ID | Match | Source officielle | Contrôle possible |
|---|---|---|---|
| 312750 | Empoli–Hellas Verona | [Rapport Lega Serie A](https://img.legaseriea.it/vimages/64e34981/2023-24_A_UNICO_UNI_1_EMPVER.pdf) | Compositions et chronologie des remplacements |
| 312751 | Frosinone–Napoli | [Rapport Lega Serie A](https://img.legaseriea.it/vimages/64e330f9/2023-24_A_UNICO_UNI_1_FRONAP_ENG.pdf) | Compositions et chronologie des remplacements |
| 312753 | Inter–Monza | [Compositions officielles Inter](https://www.inter.it/en/news/team-news-inter-monza-serie-a-23-24) et [compte rendu Inter](https://www.inter.it/en/news/inter-monza-serie-a-23-24) | Onze de départ, banc et remplacements |
| 312754 | Roma–Salernitana | [Rapport Lega Serie A](https://img.legaseriea.it/vimages/64e0ace6/2023-24_A_UNICO_UNI_1_ROMSAL.pdf) | Rapport officiel de la rencontre ; pages de compositions/chronologie à exploiter |

Bilan de cette première recherche ciblée : **4/100 matchs ont maintenant une source officielle identifiée**, mais cela ne signifie pas que les 261 observations low-confidence du lot sont tactiquement validées. Les sources confirment la rencontre, les compositions et/ou les remplacements ; elles ne documentent pas toujours la position réelle après entrée en jeu. Les 96 autres matchs restent en attente de source officielle identifiée, et le rôle exact de chaque remplaçant reste à contrôler individuellement.

Statut inchangé : `IN_PROGRESS_NOT_CERTIFIED`. Aucun reclassement automatique en haute confiance.
