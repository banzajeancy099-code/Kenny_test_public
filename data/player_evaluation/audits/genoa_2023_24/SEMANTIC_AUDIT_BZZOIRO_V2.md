# KPE Genoa 2023/24 — audit sémantique de l'archive Bzzoiro v2

**Date de l'audit :** 22 décembre 2026  
**Statut :** `PASS_WITH_NORMALIZATION_DEFECTS` — intégrité structurelle et plusieurs métriques vérifiées; CSV initial défectueux; certification KPE globale non accordée.

## Source et périmètre

- Archive : artefact GitHub Actions `genoa_2023_24_bzzoiro_v2.zip`, artefact ID `17322195784`.
- Fournisseur : Bzzoiro API v2.
- Club : Genoa, team ID 59.
- Compétition : Serie A, league ID 4.
- Saison : 2023/24.
- Analyse hors ligne des réponses brutes archivées, sans nouvel appel API.

## Contrôles d'intégrité

| Contrôle | Résultat |
|---|---:|
| Matchs | 38/38 |
| Lignes joueur-match | 858 |
| Joueurs distincts | 41 |
| Doublons event/player | 0 |
| Lignes non résolues à la collecte | 0 |
| Identités rapprochées avec la composition ou les remplaçants du même match | 858/858 |
| Conflits d'identité joueur-ID/nom | 0 |
| Minutes renseignées | 858/858 |
| Minutes positives | 578 |
| Minutes à zéro | 280 |

Les 280 lignes à zéro minute ne sont pas des valeurs manquantes. Elles restent distinctes des 578 lignes à minutes positives.

## Défaut du CSV initial

Le normaliseur utilisait des alias qui ne correspondaient pas aux clés natives renvoyées par Bzzoiro. Des métriques réellement présentes dans les réponses brutes avaient donc été exportées comme null dans le CSV initial.

| Colonne initiale | Clé native Bzzoiro | CSV initial non-null | Réponse brute non-null |
|---|---|---:|---:|
| assists | `goal_assist` | 0 | 858 |
| key_passes | `key_pass` | 0 | 858 |
| passes_total | `total_pass` | 0 | 858 |
| passes_completed | `accurate_pass` | 0 | 858 |
| tackles | `total_tackle` | 0 | 858 |
| interceptions | `interception` | 0 | 858 |
| fouls_drawn | `was_fouled` | 0 | 858 |
| red_cards | `red_card` | 0 | 858 |
| yellow_cards | `yellow_card` | 0 | 858 |

**Conclusion :** les nulls du CSV initial sur ces colonnes provenaient de l'étape de normalisation, et non d'une absence de ces champs dans les réponses brutes.

## Couverture reconstruite depuis les champs natifs

| Métrique | Non-null / 858 | Couverture |
|---|---:|---:|
| Minutes | 858 | 100 % |
| Rating fournisseur | 559 | 65,2 % |
| BSD rating (distinct) | 542 | 63,2 % |
| Buts | 858 | 100 % |
| Passes décisives | 858 | 100 % |
| Tirs | 858 | 100 % |
| Tirs cadrés | 858 | 100 % |
| Passes clés | 858 | 100 % |
| Passes totales | 858 | 100 % |
| Passes réussies | 858 | 100 % |
| Tacles | 858 | 100 % |
| Interceptions | 858 | 100 % |
| Dégagements | 858 | 100 % |
| Récupérations | 858 | 100 % |
| Duels gagnés/perdus | 858 chacun | 100 % |
| Duels aériens gagnés/perdus | 858 chacun | 100 % |
| xG joueur | 313 | 36,5 % |
| xA joueur | 564 | 65,7 % |
| xGOT joueur | 263 | 30,7 % |

Une valeur non-null peut être zéro : la couverture mesure la présence d'une valeur, pas la fréquence de l'événement. Les nulls réels sont conservés.

### Autres champs à ne pas surinterpréter

- Les duels gagnés/perdus et duels aériens gagnés/perdus sont présents sous les noms natifs Bzzoiro; les totaux dérivés sont calculés uniquement lorsque les deux composantes sont renseignées.
- Les champs de blocage `outfielder_block` et `blocked_scoring_attempt` sont présents, mais gardés séparés.
- `total_contest` et `won_contest` sont présents sur 858 lignes, mais ne sont pas assimilés à des dribbles sans dictionnaire fournisseur.
- Les champs `ground_duels_total` et `ground_duels_won` n'ont pas d'équivalent natif identifié dans les réponses joueur; ils restent null.
- Les valeurs numériques contrôlées (minutes, compteurs, ratings, xG et xA) ne contiennent aucune valeur négative. Les ratings observés vont de 5,3 à 8,4; xG de 0 à 1,068 et xA de 0 à 0,761189.

## Réconciliation des totaux d'équipe

Les sommes des lignes individuelles Genoa ont été comparées aux statistiques d'équipe du même match dans l'archive Bzzoiro.

- Passes totales : 38/38 correspondances exactes.
- Passes réussies : 38/38.
- Tacles : 38/38.
- Interceptions : 38/38.
- Dégagements : 38/38.
- Récupérations : 38/38.
- Tirs : 38/38.
- Tirs cadrés : 38/38.
- Fautes : 38/38.
- Cartons jaunes : 38/38.
- Cartons rouges : 38/38.

**11 métriques × 38 matchs = 418 réconciliations exactes, sans écart.**  
Cette vérification croisée confirme que les clés natives choisies pour ces métriques sont cohérentes avec les totaux d'équipe du fournisseur.

## Réserves sémantiques conservées

- `total_contest` et `won_contest` sont conservés sous leurs noms non classés; ils ne sont pas renommés en dribbles sans dictionnaire fournisseur.
- `outfielder_block` et `blocked_scoring_attempt` restent deux champs distincts; ils ne sont pas additionnés dans un champ générique « blocks ».
- Les valeurs xG/xA/xGOT de la route joueur et celles du shotmap restent séparées.
- Les duels au sol ne sont pas calculés par soustraction des duels aériens.
- Les rôles tactiques ne sont pas déduits de la seule position de feuille de match.

## Correctif du collecteur

Le script `scripts/kpe_collect_genoa_bzzoiro_metrics_v2.py` sur la branche `kpe-bzzoiro-genoa-bench-audit` a été corrigé pour reconnaître les clés natives Bzzoiro, conserver séparément les métriques ambiguës et résoudre les noms absents à partir des compositions/remplaçants du même match.

Commit du correctif : `1657ec7de559bdb973bf32fb9676725b2f731db9`.

Le fichier CSV corrigé a été reconstruit hors ligne à partir de l'archive originale; il n'a nécessité aucun nouvel appel Bzzoiro.

## Décision

- **Intégrité de la collecte : PASS.**
- **Rapprochement d'identité : PASS, 858/858.**
- **Métriques centrales de passes, tacles, interceptions, dégagements et récupérations : PASS**, avec réconciliation exacte sur 38 matchs.
- **CSV initial : FAIL sur plusieurs alias de normalisation.**
- **CSV reconstruit : candidat corrigé et audité**, mais non certifié comme dataset KPE final.
- **KPE global : NOT CERTIFIED** tant que les définitions ambiguës, les rôles et la validation de toutes les familles de métriques ne sont pas finalisés.

Aucun entraînement KPE/KTE, aucune écriture Neon, aucun déploiement, aucun appel API et aucune donnée de cotes/H2H n'ont été utilisés.
