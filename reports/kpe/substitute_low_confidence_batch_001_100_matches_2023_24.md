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


## Mise à jour après recherche élargie

Le registre CSV du lot a été enrichi à partir de sources d'équipes et de la Lega Serie A. Le bilan révisé est :

- **9/100** matchs avec au moins une source officielle identifiée.
- **1/100** match avec une source secondaire détaillée, mais source officielle encore à retrouver (Genoa–Fiorentina).
- **90/100** matchs sans source suffisamment établie dans cette passe.
- Les sources identifiées concernent les compositions, les bancs et/ou la chronologie des remplacements ; elles ne prouvent pas automatiquement le rôle tactique après entrée.
- Le nombre d'observations low-confidence dans le lot reste 261 ; aucune n'est promue automatiquement en rôle tactique certain.

Sources ajoutées :
- Frosinone–Napoli : [Frosinone Calcio, tabellino officiel](https://www.frosinonecalcio.com/frosinone-napoli-1-3-il-tabellino/).
- Sassuolo–Atalanta : [Atalanta, compte rendu officiel](https://en.atalanta.it/news/de-ketelaere-and-zortea-seal-0-2-victory-over-sassuolo).
- Lecce–Lazio : [Lazio, feuille de match officielle](https://www.sslazio.it/it/news/eventi/serie-a-tim-or-lecce-lazio-le-formazioni-ufficiali).
- Udinese–Juventus : [Udinese, compte rendu officiel](https://www.udinese.it/news/squad/udinese-0-3-juventus).
- Torino–Cagliari : [Torino FC, calendrier et feuille de match](https://www.torinofc.it/calendario/2023-2024/Prima-Squadra/1/).
- Bologna–Milan : [rapport officiel Lega Serie A](https://img.legaseriea.it/vimages/64e3b3b9/2023-24_A_UNICO_UNI_1_BOLMIL.pdf).
- Genoa–Fiorentina : [Sky Sport, centre de match détaillé](https://sport.sky.it/calcio/serie-a/partite/2023/giornata-1/genoa-fiorentina), conservé comme source secondaire et non comme preuve officielle.

Le CSV actualisé conserve un statut distinct pour la source secondaire et les sources officielles. Il doit être utilisé comme registre de recherche, pas comme certification des rôles.


## Complément de couverture — recherche des journées suivantes

Deux rapports officiels supplémentaires ont été reliés à des matchs du registre :
- Salernitana–Udinese : [rapport Lega, journée 2](https://img.legaseriea.it/vimages/64e79c29/2023-24_A_UNICO_UNI_2_SALUDI.pdf).
- Roma–Milan : [rapport Lega, journée 3](https://img.legaseriea.it/vimages/64f2fb88/2023-24_A_UNICO_UNI_3_ROMMIL_ENG.pdf).

Bilan consolidé du registre CSV : **11/100** matchs avec source officielle identifiée, **1/100** avec source secondaire détaillée et source officielle en attente, **88/100** sans source suffisamment établie à ce stade. Les 261 observations de joueurs restent non certifiées tactiquement.
