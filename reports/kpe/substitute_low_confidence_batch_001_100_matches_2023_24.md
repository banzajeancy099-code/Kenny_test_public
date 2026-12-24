# KPE — Lot 001 de vérification des remplaçants à faible confiance

- Périmètre : 100 matchs distincts de Serie A 2023/24.
- Observations low-confidence associées : 261.
- Statut : `IN_PROGRESS_NOT_CERTIFIED`.
- Aucun entraînement, aucune écriture Neon, aucune donnée de cotes, aucun H2H.

## Bilan du registre au 24 décembre 2026

- **12 matchs** avec une source officielle identifiée au sens large (dont des sources à portée limitée).
- **1 match** avec une source secondaire détaillée, source officielle encore à retrouver (Genoa–Fiorentina, event_id 312752).
- **1 source officielle limitée** supplémentaire (Monza–Empoli, event_id 312761) : compte rendu de match sans feuille complète des compositions/remplacements.
- **86 matchs** restent sans source suffisamment établie dans le registre.

Attention : « source officielle identifiée » ne signifie pas « remplaçants tactiquement validés ». Plusieurs rapports Lega retrouvés sont des dossiers d'avant-match, pas des rapports post-match. Ils établissent le contexte du match et les informations d'effectif, mais ne prouvent ni le onze effectivement aligné, ni les remplacements réellement effectués. Leur portée a été corrigée dans le CSV pour les event_id 312750, 312754, 312759, 312768 et 312771.

## Sources officielles nouvelles ou mieux qualifiées

| Event ID | Match | Source | Portée réellement vérifiée |
|---|---|---|---|
| 312760 | Frosinone–Atalanta | [Frosinone Calcio — tabellino officiel](https://www.frosinonecalcio.com/frosinone-atalanta-2-1-il-tabellino/) | Onze de départ, banc et chronologie des remplacements des deux équipes. Confirme participation et minutes d'entrée, pas le rôle tactique exact après entrée. |
| 312761 | Monza–Empoli | [AC Monza — compte rendu officiel](https://www.acmonza.com/en/news/monza-empoli-win-matc-report-serie-a-23-24/) | Confirme le match et son déroulement général ; pas de compositions complètes ni de chronologie détaillée des remplacements. Source officielle limitée. |

La feuille officielle Frosinone–Atalanta confirme notamment les remplacements de Brescianini, Szyminski, Garritano, Cuni, Muriel, Zortea, De Ketelaere, Bakker et Scamacca avec leurs minutes d'entrée. Ces données peuvent valider la participation, mais pas automatiquement leur position ou fonction tactique après l'entrée.

## Sources officielles déjà inscrites — portée à ne pas surestimer

- 312750 Empoli–Hellas Verona : [dossier Lega Serie A](https://img.legaseriea.it/vimages/64e34981/2023-24_A_UNICO_UNI_1_EMPVER.pdf) — dossier pré-match, pas preuve de remplacements.
- 312751 Frosinone–Napoli : [tabellino officiel Frosinone](https://www.frosinonecalcio.com/frosinone-napoli-1-3-il-tabellino/) — compositions, banc et remplacements.
- 312752 Genoa–Fiorentina : [Sky Sport](https://sport.sky.it/calcio/serie-a/partite/2023/giornata-1/genoa-fiorentina) — source secondaire uniquement.
- 312753 Inter–Monza : [Inter, informations d'équipe](https://www.inter.it/en/news/team-news-inter-monza-serie-a-23-24) — source officielle de composition ; la portée sur la chronologie doit être recoupée avec le compte rendu post-match.
- 312754 Roma–Salernitana : [dossier Lega Serie A](https://img.legaseria.it/vimages/64e0ace6/2023-24_A_UNICO_UNI_1_ROMSAL.pdf) — dossier pré-match, pas preuve de remplacements.
- 312755 Sassuolo–Atalanta : [compte rendu Atalanta](https://en.atalanta.it/news/de-ketelaere-and-zortea-seal-0-2-victory-over-sassuolo) — récit officiel, mais pas de chronologie complète des remplacements dans cette source.
- 312756 Lecce–Lazio : [feuille officielle Lazio](https://www.sslazio.it/it/news/eventi/serie-a-tim-or-lecce-lazio-le-formazioni-ufficiali) — compositions, banc et remplacements.
- 312757 Udinese–Juventus : [compte rendu Udinese](https://www.udinese.it/news/squad/udinese-0-3-juventus) — formations et minutes de remplacement indiquées.
- 312758 Torino–Cagliari : [page officielle Torino](https://www.torinofc.it/calendario/2023-2024/Prima-Squadra/1/) — formations, banc et minutes de remplacement.
- 312759 Bologna–Milan : [dossier Lega Serie A](https://img.legaseriea.it/vimages/64e3b3b9/2023-24_A_UNICO_UNI_1_BOLMIL.pdf) — dossier pré-match, pas preuve de remplacements.
- 312768 Salernitana–Udinese : [dossier Lega Serie A](https://img.legaseriea.it/vimages/64e79c29/2023-24_A_UNICO_UNI_2_SALUDI.pdf) — dossier pré-match, pas preuve de remplacements.
- 312771 Roma–Milan : [dossier Lega Serie A](https://img.legaseriea.it/vimages/64f2fb88/2023-24_A_UNICO_UNI_3_ROMMIL_ENG.pdf) — dossier pré-match, pas preuve de remplacements.

## Contrôle tactique

Les 261 observations restent en attente de validation individuelle. Les sources de match peuvent confirmer le onze, le banc, le joueur remplacé et la minute d'entrée. Pour certifier un rôle après entrée, il faut une preuve tactique explicite ou une inférence multi-source documentée ; la simple position nominale du joueur ou son remplacement ne suffit pas.

Le lot 001 reste ouvert. Ne pas passer au lot 002 avant contrôle des 100 matchs.
