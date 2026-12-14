# Kenny — analyse collective et certification pré-match 2023/24

**Statut global : RETROSPECTIVE_DESCRIPTIVE_NOT_TRAINING**  
**Exécution GitHub Actions :** [run #1](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49342066826)  
**Archive analysée :** `data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip`

## Périmètre contrôlé

| Championnat | Matchs | Clubs | Lignes équipe-match |
|---|---:|---:|---:|
| Grèce — Super League 1 | 240 | 14 | 480 |
| Italie — Serie A | 380 | 20 | 760 |
| Turquie — 1. Lig | 311 | 18 | 622 |
| **Total** | **931** | **52** | **1 862** |

L'analyse reconstruit pour chaque club les buts marqués/encaissés, différence de buts, points, victoires/nuls/défaites et clean sheets, par phase de saison et sur l'ensemble de la saison. Une comparaison descriptive entre les phases 1–2 et 5–6 est fournie dans les CSV. Elle n'est pas ajustée à la force des adversaires et ne constitue pas une preuve causale.

## Indicateurs globaux

| Championnat | Points moyens par équipe-match | Buts marqués / équipe-match | Buts encaissés / équipe-match |
|---|---:|---:|---:|
| Grèce | 1,3729 | 1,4854 | 1,4854 |
| Italie | 1,3526 | 1,3053 | 1,3053 |
| Turquie | 1,3714 | 1,1801 | 1,1801 |

## Certification pré-match

- Variables candidates examinées : **102** (comptées par championnat).
- Variables pré-match certifiées : **0**.
- Variables candidates non certifiées : **102**.
- Colonnes de résultat/score post-match conservées uniquement comme cibles : **15** (5 par championnat).
- Le champ `temporal_cutoff` indique une marge de trois heures, mais il s'agit d'une assertion interne. Il n'existe pas dans l'archive d'horodatages indépendants de publication/récupération pour chaque variable et chaque match. Cette marge ne prouve donc pas que la donnée était effectivement disponible avant le coup d'envoi.

**Décision : aucune variable ne reçoit le statut certifié pré-match.** Il faut récupérer des preuves temporelles indépendantes par source et par donnée avant toute autorisation d'entraînement.

## Contrôles d'intégrité

- Colonnes interdites odds/cotes/H2H détectées : **aucune**.
- Odds/cotes utilisées : non.
- H2H utilisé : non.
- Friendlies : exclus du périmètre.
- Écriture Neon : non.
- Entraînement KTE : non.
- Déploiement : non.

## Limites

1. Analyse rétrospective descriptive, pas entraînement.
2. Comparaison des phases non corrigée pour la qualité des adversaires.
3. Les dates de transfert ne figurent pas dans cette archive : aucun effet avant/après mercato ne peut être attribué.
4. La certification pré-match reste bloquée faute de journaux/horodatages de disponibilité.

## Résultats détaillés

L'artefact GitHub Actions `kte-2023-24-collective-and-pre-match-audit` contient :
- `audit_report.json` et `audit_report.md`
- `pre_match_certification_matrix.csv`
- `all_leagues_collective_by_club.csv`
- `all_leagues_collective_by_phase.csv`
- un CSV par championnat pour les tableaux club et phase.

L'artefact est téléchargeable depuis la page du [run GitHub Actions #1](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49342066826).

**Aucune autorisation d'entraînement n'est déduite de cette analyse.**
