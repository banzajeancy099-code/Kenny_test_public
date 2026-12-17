# Rapprochement des registres Serie A — 2023/24 à 2025/26

Date de contrôle : 2026-12-17.
Source : paquet `italy_serie_a_registers_reconciled.zip`, dérivé des trois archives GitHub Actions déjà documentées dans `data/italie/marque_italienne.md`.

## Résultats par saison

| Saison | Matchs | Lignes métriques équipe | Journaux joueur-match | Paires joueur-équipe-saison | Transferts |
|---|---:|---:|---:|---:|---:|
| 2023/24 | 380 | 50 920 | 17 698 | 788 | 2 889 |
| 2024/25 | 380 | 52 440 | 17 704 | 812 | 2 930 |
| 2025/26 | 380 | 55 480 | 17 775 | 803 | 3 428 |
| **Total** | **1 140** | **158 840** | **53 177** | **2 403** | **9 247** |

## Contrôles de clés et de correspondance

- Inventaire canonique et index secondaire : 1 140 identifiants d'événement communs; aucun événement orphelin d'un côté ou de l'autre.
- Joueur-match vers inventaire canonique : 53 177 lignes contrôlées, 0 événement absent.
- Joueur-équipe-saison vers joueur-match : 2 403 paires contrôlées, 2 403 correspondances; 0 paire sans journal et 0 paire de journal sans agrégat.
- Clés composites contrôlées sans doublon : `(season,event_id)`, `(season,player_id,event_id)`, `(season,player_id,team_id)`, `(season,transfer_id)`, et `(season,event_id,team_id,metric)`.
- Les 158 840 lignes de métriques équipe-match se répartissent en 50 920 / 52 440 / 55 480. Chaque match possède les deux observations équipe-match attendues dans l'inventaire typé.

## Rapprochement transferts — limite d'interprétation

Par saison, le nombre de joueurs distincts du registre transfert qui ont aussi au moins un journal joueur-match dans cette même saison est de 391 / 412 / 364. C'est un rapprochement d'identité et de saison uniquement : il ne certifie pas la date effective du mouvement, le club auquel rattacher une performance à un instant donné, ni un effet causal du transfert. Les identifiants d'équipe manquants restent explicitement conservés : 606 lignes sans `from_team_id` et 348 sans `to_team_id`.

## Correction de synthèse

Le précédent `register_summary.csv` contenait des compteurs erronés (zéros de comptage et lignes saisonnières absentes dans certaines colonnes). Il est remplacé dans le paquet reconcilié par les comptes recalculés ci-dessus. Les registres détaillés eux-mêmes ne sont pas modifiés.

## Admissibilité KTE

Les statistiques équipe-match et joueur-match restent post-match; les agrégats joueur-équipe-saison restent rétrospectifs. Les dates transfert sont déclarées et non certifiées comme dates effectives. H-3 certifié : **0**. Aucun entraînement, aucune écriture Neon, aucun déploiement et aucun nouvel appel Bzzoiro.
