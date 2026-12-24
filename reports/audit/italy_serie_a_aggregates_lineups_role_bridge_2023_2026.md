# KTE — Reprise des agrégats, disponibilité des compositions et rôles joueurs (Serie A 2023/24–2025/26)

**Statut global :** `PARTIALLY_COMPLETED — API_STAGE_QUOTA_GATED`.
**Branche :** `kte-training-engines-test`.
**Workflow lancé :** [KTE Italy 2023-26 aggregates, lineups and role bridge](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51539183646).
**Aucune certification H-3, aucun entraînement prédictif, aucune écriture Neon ni déploiement.**

## 1. Agrégats joueurs 2023/24 : recherche locale terminée

Les deux artefacts déjà disponibles ont été inspectés :
- Archive principale, run `49833693697`, artifact `17029916498` : 3 440 fichiers, 1 140 enveloppes match, aucun fichier `*_player_season_stats.json`.
- Artifact de récupération, run `49889088657`, artifact `17039559991` : 40 fichiers agrégats, 20 pour 2024/25 et 20 pour 2025/26.

Les 40 fichiers récupérés ont été relus :
- 2024/25 : 20/20 clubs, 812 lignes joueur-saison, aucun JSON vide, compteurs `count` conformes.
- 2025/26 : 20/20 clubs, 803 lignes joueur-saison, aucun JSON vide, compteurs `count` conformes.
- Les identifiants d'équipes de ces fichiers correspondent exactement aux 20 équipes observées dans les enveloppes match de chaque saison.
- `league_id=4`, `season_id=357` pour 2024/25 et `season_id=358` pour 2025/26.

Pour 2023/24, les 20 équipes sont identifiées sans ambiguïté à partir des 380 enveloppes : `59, 60, 61, 62, 63, 65, 66, 67, 68, 70, 71, 73, 75, 76, 77, 78, 1276, 1277, 1284, 1286`. Chacune apparaît dans 38 matchs. Le rapport de collecte antérieur mentionne 20 réponses déjà sauvegardées, mais aucun fichier correspondant n'existe dans les deux artefacts inspectés. Il faut donc les récupérer de façon ciblée, pas refaire la collecte des matchs.

Le script existant `scripts/recover_italy_team_player_stats_all_seasons.py` a été réutilisé pour cette reprise ciblée, avec le contrat d'endpoint corrigé : `league_id` et `season_id` uniquement, sans `limit` ni `offset`.

## 2. Disponibilité des compositions : méthode implémentée, vérification API en attente du quota

La documentation Bzzoiro v2 indique :
- `/events/{id}/availability/` expose `lineup_status` et `available.lineups`.
- `/events/{id}/lineups/` peut renvoyer une composition confirmée, prédite ou indisponible.
- Pour un match terminé, une composition prédite ne doit pas être considérée comme une feuille officielle.

Le nouveau script `scripts/audit_bzzoiro_serie_a_lineup_coverage.py` :
- contrôle les 1 140 IDs uniques à partir des archives locales ;
- demande l'endpoint availability une fois par match ;
- appelle lineups uniquement si availability annonce explicitement `confirmed` et `available.lineups=true` ;
- conserve uniquement les compositions explicitement confirmées ;
- ne persiste jamais les XI prédits ;
- arrête la collecte sur erreur/429, sans boucle de retry.

## 3. Rôles joueurs : découverte importante dans les archives locales

Même si les enveloppes ne contiennent pas un endpoint `lineups` distinct, `team_match_stats.average_positions` inclut déjà des identifiants joueurs, coordonnées moyennes et codes de position observés (`G`, `D`, `M`, `F`). Le rapprochement a été recalculé avec `player_match_stats.player_stats` sur les 1 140 matchs.

| Saison | Apparitions avec minutes | Rôles observés rapprochés | Couverture |
|---|---:|---:|---:|
| 2023/24 | 11 910 | 11 865 | 99,62 % |
| 2024/25 | 11 887 | 11 866 | 99,82 % |
| 2025/26 | 11 920 | 11 894 | 99,78 % |
| **Total** | **35 717** | **35 625** | **99,74 %** |

Répartition des lignes joueur-match avec minutes et position observée :

| Saison | Défenseurs | Milieux | Attaquants | Gardiens |
|---|---:|---:|---:|---:|
| 2023/24 | 3 480 | 4 762 | 2 852 | 771 |
| 2024/25 | 3 326 | 4 783 | 2 988 | 769 |
| 2025/26 | 3 524 | 4 645 | 2 955 | 770 |

10 enregistrements joueur-équipe-saison présentent plus d'un groupe de position observé : 3 en 2024/25 et 7 en 2025/26. Ils ne sont pas rejetés ; ils sont marqués pour examen au niveau match. Cela respecte le besoin de gérer les changements de poste sans faire échouer tout le joueur.

Les champs xG/xA restent incomplets : ils ne sont jamais imputés à zéro. Le bridge permet des profils de performance par groupe de rôle, avec métriques par 90 minutes et couverture par métrique.

**Limite :** ces positions sont des observations moyennes post-match. Elles permettent les grands groupes GK/D/M/F, mais ne prouvent pas à elles seules les sous-rôles CB, latéral, sentinelle, relayeur, ailier ou avant-centre ; elles ne prouvent pas non plus titulaire/remplaçant. Les compositions confirmées sont nécessaires pour cette certification plus fine.

Le nouveau générateur `scripts/build_bzzoiro_player_position_bridge.py` produit :
- `player_match_position_bridge.csv` ;
- `club_season_role_profiles.csv` ;
- `player_multi_role_observations.csv` ;
- `position_bridge_report.json`.

## 4. Pipeline complet ajouté dans GitHub

Workflow : `.github/workflows/kte-italy-2023-26-lineup-role-recovery.yml`.

Ordre de sécurité :
1. restaure les artefacts existants ;
2. construit le bridge de rôles hors ligne ;
3. effectue un seul appel de pré-vérification du quota Bzzoiro ;
4. exige au moins 2 500 requêtes restantes (le plafond estimé du lot complet est inférieur à 2 300 : 20 agrégats + 1 140 disponibilités + au plus 1 140 compositions + pré-vérification) ;
5. récupère uniquement les 20 agrégats 2023/24 ;
6. contrôle la disponibilité des compositions et ne sauvegarde que les confirmées ;
7. publie les résultats comme artifact GitHub Actions, rétention 90 jours.

Le préflight lit le nouvel en-tête `RateLimit` documenté par Bzzoiro, et non les anciens en-têtes `X-RateLimit`. Si le quota est insuffisant, aucun appel de récupération n'est effectué. Si le compte est illimité et que les en-têtes sont absents, la documentation indique que l'absence correspond au compte illimité.

## Garde-fous

Aucun odds/cote, H2H, match amical ou coupe n'est demandé ni utilisé. Les lignes manquantes restent manquantes. Les données de rôle et compositions restent rétrospectives. Aucune donnée ne devient automatiquement une feature pré-match H-3.
