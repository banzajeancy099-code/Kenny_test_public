# Hellas Verona — Inventaire étape 1 (Serie A 2023/24)

## Statut

**Étape 1 : inventaire initial effectué à partir des archives GitHub disponibles.**  
**Réserve majeure :** l'effectif et les observations de mercato proviennent d'un index d'archives dont les lignes correspondantes sont marquées `REVIEW_REQUIRED` / `NOT_CERTIFIED`. Ce document est donc un inventaire de travail, pas une certification d'affiliations historiques ni de dates de transfert.

Aucun appel Bzzoiro supplémentaire n'a été effectué, aucun quota API n'a été consommé, aucune donnée Neon n'a été écrite et aucun entraînement n'a été lancé.

## 1. Identifiants retrouvés

| Champ | Valeur | Interprétation |
|---|---:|---|
| Club | Hellas Verona | Nom dans les archives |
| Saison | 2023/24 | Saison cible, identique au pilote Genoa |
| Compétition KTE | 4 | `competition_id` dans le dataset KTE |
| Saison KTE | 356 | `season_id` dans le dataset KTE |
| Équipe KTE | 76 | `team_id` utilisé dans les 38 lignes du dataset KTE |
| Identifiant archive mercato/effectif | 276 | Identifiant du dossier club dans l'index historique ; ne pas le confondre avec l'ID KTE |
| Identifiant Bzzoiro | Non confirmé | À vérifier ultérieurement sans appel API non autorisé |

Le dataset KTE utilise les identifiants de compétition 4, saison 356 et équipe 76. L'index d'archives historiques utilise l'identifiant club 276. Ces identifiants appartiennent à des systèmes différents et ne doivent pas être fusionnés.

## 2. Rencontres — contrôle du championnat

Le fichier `data/training/2023-24/italy/training_dataset_model.csv` contient **38 lignes Hellas Verona**, avec les journées 1 à 38 et l'équipe identifiée par `team_id=76`.

- Matchs recensés : **38/38**.
- À domicile : **19**.
- À l'extérieur : **19**.
- Première rencontre : journée 1, 19 août 2023, Empoli – Hellas Verona, event_id 312750.
- Dernière rencontre : journée 38, 26 mai 2024, Hellas Verona – Inter, event_id 313128.
- Aucun doublon de journée n'a été observé dans les lignes extraites.

| Journée | event_id | Date | Domicile | Extérieur |
|---:|---:|---|---|---|
| 1 | 312750 | 2023-08-19 | Empoli | Hellas Verona |
| 2 | 312763 | 2023-08-26 | Hellas Verona | AS Roma |
| 3 | 312770 | 2023-09-01 | Sassuolo | Hellas Verona |
| 4 | 312789 | 2023-09-18 | Hellas Verona | Bologna |
| 5 | 312792 | 2023-09-23 | AC Milan | Hellas Verona |
| 6 | 312803 | 2023-09-27 | Hellas Verona | Atalanta |
| 7 | 312818 | 2023-10-02 | Torino | Hellas Verona |
| 8 | 312826 | 2023-10-08 | Frosinone | Hellas Verona |
| 9 | 312830 | 2023-10-21 | Hellas Verona | SSC Napoli |
| 10 | 312843 | 2023-10-28 | Juventus | Hellas Verona |
| 11 | 312854 | 2023-11-05 | Hellas Verona | Monza |
| 12 | 312861 | 2023-11-10 | Genoa | Hellas Verona |
| 13 | 312878 | 2023-11-27 | Hellas Verona | Lecce |
| 14 | 312886 | 2023-12-03 | Udinese | Hellas Verona |
| 15 | 312891 | 2023-12-09 | Hellas Verona | Lazio |
| 16 | 312905 | 2023-12-17 | Fiorentina | Hellas Verona |
| 17 | 312917 | 2023-12-23 | Hellas Verona | Cagliari |
| 18 | 312928 | 2023-12-30 | Hellas Verona | Salernitana |
| 19 | 312931 | 2024-01-06 | Inter | Hellas Verona |
| 20 | 312942 | 2024-01-13 | Hellas Verona | Empoli |
| 21 | 312950 | 2024-01-20 | AS Roma | Hellas Verona |
| 22 | 312965 | 2024-01-28 | Hellas Verona | Frosinone |
| 23 | 312976 | 2024-02-04 | SSC Napoli | Hellas Verona |
| 24 | 312986 | 2024-02-11 | Monza | Hellas Verona |
| 25 | 312993 | 2024-02-17 | Hellas Verona | Juventus |
| 26 | 313000 | 2024-02-23 | Bologna | Hellas Verona |
| 27 | 313014 | 2024-03-03 | Hellas Verona | Sassuolo |
| 28 | 313025 | 2024-03-10 | Lecce | Hellas Verona |
| 29 | 313036 | 2024-03-17 | Hellas Verona | AC Milan |
| 30 | 313046 | 2024-04-01 | Cagliari | Hellas Verona |
| 31 | 313057 | 2024-04-07 | Hellas Verona | Genoa |
| 32 | 313068 | 2024-04-15 | Atalanta | Hellas Verona |
| 33 | 313073 | 2024-04-20 | Hellas Verona | Udinese |
| 34 | 313083 | 2024-04-27 | Lazio | Hellas Verona |
| 35 | 313095 | 2024-05-05 | Hellas Verona | Fiorentina |
| 36 | 313105 | 2024-05-12 | Hellas Verona | Torino |
| 37 | 313118 | 2024-05-20 | Salernitana | Hellas Verona |
| 38 | 313128 | 2024-05-26 | Hellas Verona | Inter |

Cette liste est issue du dataset KTE existant. Le rapprochement avec une seconde source officielle de calendrier reste à faire si une certification indépendante des fixtures est requise.

## 3. Effectif archivé

L'index `INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv` contient un snapshot d'effectif Hellas Verona 2023/24 de **50 entrées** :

1. Lorenzo Montipò [241923]
2. Simone Perilli [240675]
3. Giacomo Toniolo [709986]
4. Mattia Chiesa [535881]
5. Alessandro Berardi [127217]
6. Isak Hien [503075]
7. Diego Coppola [660860]
8. Filippo Terracciano [631007]
9. Bruno Amione [644676]
10. Giangiacomo Magnani [310458]
11. Paweł Dawidowicz [248732]
12. Federico Ceccherini [163639]
13. Koray Günter [115763]
14. Christian Corradi [936183]
15. Nicolò Calabrese [815529]
16. Josh Doig [567129]
17. Juan Cabal [686965]
18. Fabien Centonze [384859]
19. Jackson Tchatchoua [848509]
20. Davide Faraoni [73926]
21. Martin Hongla [398808]
22. Dani Silva [372445]
23. Reda Belahyane [982855]
24. Charlys [1082519]
25. Joselito [776737]
26. Michael Folorunsho [377042]
27. Suat Serdar [261905]
28. Ondrej Duda [232418]
29. Ajdin Hrustic [265625]
30. Rúben Vinagre [357158]
31. Darko Lazović [70411]
32. Tomas Suslov [540333]
33. Alphadjo Cisse [964087]
34. Riccardo Saponara [88909]
35. Tijjani Noslin [457736]
36. Stefan Mitrovic [726526]
37. Jayden Braaf [470391]
38. Cyril Ngonge [358032]
39. Jordi Mboula [331498]
40. Elayis Tavsan [462086]
41. Yayah Kallon [623040]
42. Nicola Patanè [815539]
43. Denis Cazzadori [815543]
44. Karol Świderski [330126]
45. Federico Bonazzoli [241527]
46. Thomas Henry [412513]
47. Siren Diao [984708]
48. Milan Djuric [67556]
49. Juan Manuel Cruz [748316]
50. Junior Ajayi [1111820]

**Limite :** la ligne source est marquée `REVIEW_REQUIRED` et `NOT_CERTIFIED`. Ce snapshot ne prouve pas que chaque joueur était affilié au club pendant toute la saison. Il faudra distinguer les joueurs réellement utilisés, les joueurs prêtés, les jeunes, les joueurs ayant quitté le club et les entrées de profil potentiellement hors période.

## 4. Mercato — observations archivées

L'index historique regroupe **89 observations** de transferts sous Hellas Verona pour la saison 2023/24 :
- arrivées observées : **44 lignes**, **42 joueurs distincts** ;
- départs observés : **45 lignes**, **42 joueurs distincts** ;
- les doublons de lignes incluent des occurrences répétées pour certains joueurs.

### Arrivées observées dans l'index (noms dédoublonnés)

- Ondrej Duda [232418]
- Tijjani Noslin [457736]
- Yayah Kallon [623040]
- Dani Silva [372445]
- Stefan Mitrovic [726526]
- Tomas Suslov [540333]
- Jayden Braaf [470391]
- Elayis Tavsan [462086]
- Reda Belahyane [982855]
- Michael Folorunsho [377042]
- Riccardo Saponara [88909]
- Jordi Mboula [331498]
- Juan Manuel Cruz [748316]
- Karol Świderski [330126]
- Suat Serdar [261905]
- Federico Bonazzoli [241527]
- Fabien Centonze [384859]
- Rúben Vinagre [357158]
- Jackson Tchatchoua [848509]
- Charlys [1082519]
- Joselito [776737]
- Ivan Ilić [470794]
- Giovanni Simeone [282388]
- Gianluca Caprari [146752]
- Matteo Cancellieri [550106]
- Koray Günter [115763]
- Martin Hongla [398808]
- Bruno Amione [644676]
- Panagiotis Retsos [324351]
- Ivor Pandur [371013]
- Mert Çetin [391498]
- Kevin Rüegg [290032]
- Alessandro Cortinovis [421768]
- Ajdin Hrustic [265625]
- Daniele Ghilardi [701819]
- Christian Pierobon [554433]
- David Flakus [506941]
- Philip Yeboah [546527]
- Adama Sane [459644]
- Mattia Chiesa [535881]
- Bruno Conti [572443]
- Diego Fornari [704234]

### Départs observés dans l'index (noms dédoublonnés)

- Cyril Ngonge [358032]
- Ivan Ilić [470794]
- Giovanni Simeone [282388]
- Isak Hien [503075]
- Matteo Cancellieri [550106]
- Gianluca Caprari [146752]
- Josh Doig [567129]
- Filippo Terracciano [631007]
- Ibrahim Sulemana [982267]
- Bruno Amione [644676]
- Adrien Tamèze [157507]
- Martin Hongla [398808]
- Milan Djuric [67556]
- Ivor Pandur [371013]
- Jayden Braaf [470391]
- Panagiotis Retsos [324351]
- Riccardo Saponara [88909]
- Jordi Mboula [331498]
- Miguel Veloso [43848]
- Adama Sane [459644]
- Davide Faraoni [73926]
- Kevin Lasagna [131951]
- Federico Ceccherini [163639]
- Yayah Kallon [623040]
- Koray Günter [115763]
- Mert Çetin [391498]
- Kevin Rüegg [290032]
- Ajdin Hrustic [265625]
- Daniele Ghilardi [701819]
- David Flakus [506941]
- Christian Pierobon [554433]
- Philip Yeboah [546527]
- Bruno Conti [572443]
- Diego Fornari [704234]
- Oliver Abildgaard [325993]
- Simone Verdi [130360]
- Ondrej Duda [232418]
- Fabio Depaoli [324282]
- Tomas Suslov [540333]
- Adolfo Gaich [608469]
- Deyovaisio Zeefuik [338032]
- Alessandro Cortinovis [421768]

### Anomalies et réserves mercato

- L'audit `AUDIT_AFFILIATIONS_ET_DATES_TRANSFERTS_ITALIE.md` indique **0 objet transfert avec champ date-like** sur les objets examinés.
- Les lignes de l'audit des dates ne fournissent donc pas de date effective de transfert pour ces observations.
- Les doublons incluent notamment Tomas Suslov et Christian Pierobon côté arrivées, ainsi que Christian Pierobon, Yayah Kallon et Jayden Braaf côté départs.
- Des joueurs figurent à la fois dans les observations d'arrivée et de départ. Cela peut correspondre à des prêts, mouvements successifs, erreurs de rattachement ou occurrences d'archives ; sans date ni preuve de mouvement, il ne faut pas les interpréter comme une chronologie réelle.
- Les données de mercato sont conservées comme pistes de rapprochement, pas comme preuve d'impact sportif ou d'affiliation sur une date précise.

## 5. Sources internes et traçabilité

- Dépôt source des index : `banzajeancy099-code/Kenny_test_public`.
- Branche de l'index mercato : `audit/italy-serie-a-2023-2026-consolidation`.
- Fichier effectif/mercato : `data/italie/INDEX_RATTACHEMENT_183_SAISONS_CLUBS_JOUEURS.csv`.
- Fichier d'audit des dates : `data/italie/AUDIT_DATES_TRANSFERTS_ITALIE.csv`.
- Rapport d'audit des affiliations/dates : `data/italie/AUDIT_AFFILIATIONS_ET_DATES_TRANSFERTS_ITALIE.md`.
- Archive d'origine indiquée par l'index : dépôt `Kenny_football_v4`, artefact `16603426733`, run `48941047372`.
- Dataset fixtures KTE : `data/training/2023-24/italy/training_dataset_model.csv`, branche `kte-italy-2023-24-engine-input`.

## 6. Décision de fin d'étape 1

| Contrôle | Résultat | Statut |
|---|---|---|
| Identité club et IDs KTE | team_id 76, competition_id 4, season_id 356 | Retrouvés |
| ID d'archive club | 276 | Retrouvé, système distinct |
| Liste des rencontres | 38 journées, 38 lignes | Présente dans le dataset KTE |
| Effectif | 50 joueurs listés | À vérifier, non certifié |
| Mercato | 89 observations, doublons et ambiguïtés | À vérifier, dates absentes |
| ID Bzzoiro | Non retrouvé dans les preuves lues | Non confirmé |

**Conclusion :** le calendrier KTE de Hellas Verona 2023/24 est suffisamment représenté pour passer au rapprochement détaillé des matchs. En revanche, l'effectif et le mercato restent des archives de recherche non certifiées. La prochaine action logique avant l'étape 2 est de résoudre les identités et les périodes d'affiliation, sans inventer les dates manquantes. Ne pas lancer la collecte joueur-match tant que la source d'effectif et les clés de club sont suffisamment rapprochées.
