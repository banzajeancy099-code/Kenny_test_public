# KTE — Classification descriptive des comportements des clubs de Serie A (2023/24–2025/26)

**Statut :** EXPERIMENTAL_DESCRIPTIVE_NOT_CERTIFIED  
**Nature :** classification rétrospective, sans entraînement prédictif.  
**Source :** `data/training/italy_openfootball_results_reference_2023-24_to_2025-26.json`  
**SHA-256 source :** `55b9281ee892e70be45538a7e2ea5ded3816c3e137dee9763c1c3113f76825ea`  
**Mémoire analysée :** artefact `kte-serie-a-three-season-descriptive-memory`, workflow run `51474834519`.

## 1. Méthode

Les 15 clubs présents dans les trois saisons forment le cohort longitudinal principal. Les 10 autres identités (présentes sur une ou deux saisons seulement) restent descriptives/provisoires et ne sont pas classées comme habitudes récurrentes.

Phases : P1 = 3 premiers matchs ; P2 = 6 matchs suivants ; P3 = 10 matchs suivants ; P4 = 5 matchs suivants ; P5 = 10 matchs suivants ; P6 = 4 derniers matchs.

Mesures :
- Départ fort récurrent : P1 >= 2,00 points/match lors des trois saisons.
- Départ lent / montée en rythme : P1 faible, puis hausse observable en P2 ou P3.
- Progression après mi-saison : moyenne P4–P6 supérieure à la moyenne P1–P3.
- Baisse de fin : P6 points/match inférieur à P5.
- Changement intersaison : variation visible des profils P1 ou du rendement global (points/match).

P1 (3 matchs) et P6 (4 matchs) sont de petits échantillons : les classements sont des signaux descriptifs, pas des propriétés permanentes. Les catégories peuvent se chevaucher.

## 2. Clubs qui démarrent régulièrement fort

Seuil : au moins 2,00 points/match en P1 sur chacune des trois saisons.

| Club | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Juventus | 2,33 | 2,33 | 3,00 |
| Napoli | 2,00 | 2,00 | 3,00 |

L'Inter (3,00 ; 2,33 ; 1,00) a deux départs très forts, mais pas une régularité sur les trois saisons : il n'est donc pas inclus dans ce groupe strict.

## 3. Clubs ayant eu besoin de plusieurs journées pour trouver leur rythme

Cas marquants observés :
- Roma 2023/24 : P1 0,33 ; P2 2,17 ; P3 1,50.
- Roma 2024/25 : P1 0,67 ; P2 1,33 ; P3 1,30.
- AC Milan 2024/25 : P1 0,67 ; P2 2,00 ; P3 1,60.
- Genoa 2025/26 : P1 0,67 ; P2 0,17 ; P3 1,30.
- Fiorentina 2025/26 : P1 0,67 ; P2 0,33 ; P3 0,90 ; P5 1,90.
- Cagliari 2023/24 : P1 0,33 ; P2 0,33 ; P3 1,20.
- Cagliari 2024/25 : P1 0,67 ; P2 1,17 ; P3 0,80.

Interprétation : distinguer le rebond immédiat en P2 (ex. Milan 2024/25), la reprise après P2 (ex. Genoa 2025/26) et la montée plus progressive (ex. Cagliari 2023/24).

## 4. Clubs meilleurs après la mi-saison

Écart = moyenne points/match P4–P6 moins moyenne points/match P1–P3.

| Club | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Genoa | +0,51 | +0,18 | +0,46 |
| Cagliari | +0,38 | +0,14 | +0,39 |
| Roma | +0,30 | +1,25 | +0,17 |

Ces trois clubs affichent une progression relative après la mi-saison dans chacune des trois saisons. Cela ne signifie pas qu'ils ont tous un niveau absolu élevé.

Cas saisonnier notable : Fiorentina 2025/26 passe d'une moyenne P1–P3 de 0,63 à une moyenne P4–P6 de 1,38.

## 5. Clubs qui baissent dans les dernières journées

Écart = P6 points/match moins P5 points/match. Valeurs négatives = baisse.

| Club | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| AC Milan | -0,55 | +0,65 | -0,85 |
| Bologna | -0,85 | -1,75 | +0,20 |
| Inter | -1,35 | +0,80 | -0,10 |
| Torino | +0,45 | -1,25 | -0,40 |
| Fiorentina | +0,15 | -0,20 | -0,65 |
| Roma | -1,10 | -0,35 | +1,50 |

Signaux répétés sur au moins deux saisons : Milan, Bologna, Inter, Torino et Fiorentina ont une baisse P6 vs P5 dans au moins deux saisons, mais l'ampleur et la répétition diffèrent. Roma inverse son profil en 2025/26.

## 6. Changements de comportement d'une saison à l'autre

### Points/match en P1

| Club | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Roma | 0,33 | 0,67 | 2,00 |
| Inter | 3,00 | 2,33 | 1,00 |
| AC Milan | 3,00 | 0,67 | 2,00 |
| Udinese | 0,67 | 2,33 | 2,33 |
| Lecce | 2,33 | 1,00 | 0,33 |
| Atalanta | 2,00 | 1,00 | 1,67 |
| Napoli | 2,00 | 2,00 | 3,00 |

### Points/match sur la saison entière

| Club | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Fiorentina | 1,58 | 1,71 | 1,11 |
| AC Milan | 1,97 | 1,66 | 1,84 |
| Inter | 2,47 | 2,13 | 2,29 |
| Atalanta | 1,82 | 1,95 | 1,55 |
| Roma | 1,66 | 1,82 | 1,92 |
| Napoli | 1,39 | 2,16 | 2,00 |
| Genoa | 1,29 | 1,13 | 1,08 |

Lectures descriptives :
- Roma améliore son P1 et son rendement annuel sur les trois saisons.
- Inter passe d'un départ parfait en 2023/24 à un départ faible en 2025/26.
- Milan alterne fortement ses débuts.
- Udinese améliore nettement ses départs après 2023/24.
- Lecce connaît la trajectoire inverse pour P1.
- Fiorentina subit une forte baisse de rendement global en 2025/26.
- Napoli progresse fortement entre 2023/24 et 2024/25, puis reste à un niveau élevé.

## 7. Clubs hors cohort de trois saisons

Les profils suivants ne peuvent pas encore être qualifiés de récurrents sur trois saisons :
- AC Monza : 2023/24 et 2024/25.
- Como 1907 : 2024/25 et 2025/26.
- Empoli : 2023/24 et 2024/25.
- Parma : 2024/25 et 2025/26.
- Sassuolo : 2023/24 et 2025/26 (saisons non consécutives).
- Pisa, Frosinone, Cremonese, Salernitana et Venezia : une seule saison chacun dans cette mémoire.

Ils restent inclus dans les mémoires saisonnières, mais sont exclus des affirmations de régularité longitudinale.

## 8. Limites et garde-fous

- Cette classification est descriptive, pas causale ni prédictive.
- Elle n'explique pas les causes tactiques, les changements d'entraîneur, les blessures ou les transferts.
- La source 2024/25 comprend 370 lignes `SOURCE_FT` et 10 lignes récupérées depuis l'archive texte OpenFootball ; leur provenance distincte est conservée.
- Aucun odds/cotes, H2H, match amical, coupe, imputation ou écriture Neon n'a été utilisé.
- Aucune certification H-3, aucun entraînement prédictif et aucun déploiement n'est réalisé.

**Statut final :** `EXPERIMENTAL_DESCRIPTIVE_NOT_CERTIFIED`.
