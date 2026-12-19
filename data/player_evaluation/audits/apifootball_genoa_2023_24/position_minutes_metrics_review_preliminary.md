# KPE — revue complémentaire Genoa 2023/24 (préliminaire)

Date de contrôle : 2026-12-19  
Source primaire : API-Football, capture brute du run 50494358978.  
Périmètre : Genoa, Serie A (league 135), saison 2023.  
Statut : **AUDIT_REQUIRES_REVIEW** — aucune certification, aucun entraînement, aucune écriture Neon.

## 1. Les 13 joueurs avec plusieurs codes de poste

Le champ contrôlé est `statistics[0].games.position` (G/D/M/F). Il décrit un code de poste fourni par API-Football, mais ne prouve pas à lui seul le poste tactique réellement occupé. Les codes présents sur les lignes de remplaçants non entrés rendent cette distinction particulièrement importante.

| Joueur (API ID) | Apparitions | Minutes connues | Répartition des codes observés (lignes / minutes) |
|---|---:|---:|---|
| Silvan Hefti (48475) | 17 | 127 | D 16 / 67 ; M 1 / 60 |
| Morten Frendrup (15881) | 37 | 3 146 | M 36 / 3 056 ; D 1 / 90 |
| Aarón Martín (25914) | 32 | 1 398 | M 15 / 1 177 ; D 17 / 221 |
| Albert Guðmundsson (2799) | 35 | 3 022 | F 31 / 2 663 ; M 4 / 359 |
| Johan Vásquez (35544) | 37 | 2 858 | D 35 / 2 726 ; M 2 / 132 |
| Koni De Winter (162141) | 34 | 2 379 | D 33 / 2 289 ; M 1 / 90 |
| Stefano Sabelli (31137) | 34 | 2 448 | M 27 / 2 136 ; D 7 / 312 |
| Ruslan Malinovskyi (1938) | 30 | 1 559 | M 27 / 1 306 ; F 3 / 253 |
| Alan Matturro (316517) | 21 | 123 | D 20 / 47 ; M 1 / 76 |
| Ridgeciano Haps (37144) | 29 | 770 | D 22 / 171 ; M 7 / 599 |
| Junior Messias (56396) | 19 | 1 070 | M 10 / 802 ; F 9 / 268 |
| Alessandro Vogliacco (31521) | 32 | 1 180 | D 31 / 1 091 ; M 1 / 89 |
| Djed Spence (19235) | 18 | 853 | M 8 / 630 ; D 10 / 223 |

### Cas à examiner en priorité
- Silvan Hefti : son unique ligne M correspond à Genoa–Fiorentina (19/08/2023, 60 min) ; les 16 lignes D sont toutes marquées remplaçant, dont 11 sans minute.
- Morten Frendrup : son unique ligne D est Salernitana–Genoa (21/01/2024, 90 min), contre 36 lignes M.
- Koni De Winter : son unique ligne M est Udinese–Genoa (01/10/2023, 90 min).
- Alan Matturro : son unique ligne M est Genoa–Roma (28/09/2023, 76 min) ; ses 20 lignes D sont toutes marquées remplaçant, dont 15 sans minute.
- Alessandro Vogliacco : son unique ligne M est Genoa–Lecce (28/01/2024, 89 min).
- Djed Spence : les 8 lignes M sont des titulaires ; les 10 lignes D sont toutes marquées remplaçant, dont 2 sans minute.
- Ridgeciano Haps : les 7 lignes M sont des titulaires ; les 22 lignes D sont toutes marquées remplaçant, dont 13 sans minute.

**Interprétation prudente :** certains changements de code semblent corrélés au statut titulaire/remplaçant. Ils ne peuvent pas être assimilés à des changements tactiques. Il faut les compositions et les positions de départ, puis les événements de remplacement, pour trancher.

## 2. Minutes — contrôle interne disponible

Sur 858 lignes Genoa :
- 578 lignes ont des minutes renseignées ;
- 280 ont des minutes nulles et sont toutes marquées `substitute=true` ;
- aucune minute nulle n'est classée comme non-remplaçant dans ce contrôle ;
- aucune valeur nulle n'a été convertie en zéro.

Cela confirme une cohérence interne du drapeau remplaçant, mais **ne valide pas les minutes réellement jouées**. Les feuilles de match/compositions et événements de substitution ne figurent pas dans l'archive initiale.

## 3. Cohérence buts joueur ↔ score final

Un rapprochement supplémentaire a été fait sur les 76 équipes-matchs (38 matchs × 2 équipes), en additionnant les valeurs non nulles de `goals.total` et en les comparant au score final.

| Match | Score final | Équipe | Buts joueur renseignés | Écart |
|---|---:|---|---:|---:|
| Udinese–Genoa (01/10/2023, fixture 1052322) | 2–2 | Udinese | 1 (Lorenzo Lucca) | 1 |
| AC Milan–Genoa (05/05/2024, fixture 1052596) | 3–3 | Genoa | 2 (Caleb Ekuban, Mateo Retegui) | 1 |
| Genoa–Sassuolo (12/05/2024, fixture 1052606) | 2–1 | Genoa | 1 (Milan Badelj) | 1 |

Ces écarts peuvent correspondre à des buts contre son camp ou à une statistique joueur absente. Sans événements du match, il est impossible de choisir entre ces explications. Ils sont donc **à investiguer**, pas à corriger automatiquement.

Les contrôles de bornes déjà exécutés n'ont pas détecté de contradiction sur tirs cadrés ≤ tirs, duels gagnés ≤ duels, ni dribbles réussis ≤ tentés. Cela ne remplace pas la comparaison aux statistiques collectives du match.

## 4. Limite de quota — compositions et événements

Le workflow GitHub de collecte des endpoints `fixtures/lineups` et `fixtures/events` a commencé par un seul appel `/status`. Résultat : quota journalier 100, déjà utilisé 73, restant 27. Il fallait 77 appels au maximum (38 lineups + 38 events + status).

Le garde-fou a arrêté le script **avant tout appel aux 38 matchs**. Aucune collecte partielle et aucun dépassement de quota n'ont été effectués.

Important : les lineups/events seraient des endpoints distincts du même fournisseur API-Football, pas une deuxième source fournisseur indépendante. Une véritable validation indépendante nécessitera ensuite une source officielle ou un autre fournisseur.

## 5. Conclusion / actions encore bloquées

1. Revue préliminaire des 13 joueurs effectuée ; aucune position tactique n'est certifiée.
2. Minutes cohérentes avec le statut remplaçant dans les données internes, mais pas encore confrontées à une feuille de match.
3. Trois écarts score final ↔ somme des buts joueurs nécessitent les événements (notamment pour identifier les buts contre son camp).
4. Couverture des métriques reste faible pour buts, tirs, interceptions, passes clés et dribbles ; les nulls restent nulls.
5. La collecte lineups/events doit être relancée lorsque le quota journalier API-Football sera renouvelé, avec un nouveau préflight. Ensuite seulement, comparer les 578 participations et les événements, puis chercher une source indépendante.

**Interdictions maintenues :** Bzzoiro exclu ; aucun odds/cotes, aucun H2H, aucune écriture Neon, aucun entraînement, aucun déploiement.
