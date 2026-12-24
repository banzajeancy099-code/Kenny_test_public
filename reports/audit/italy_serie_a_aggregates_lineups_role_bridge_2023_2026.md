# KTE — Agrégats, compositions et pont des rôles joueurs (Serie A 2023/24–2025/26)

**Statut :** `COLLECTE_TERMINÉE — CONTRÔLES DE CONTENU PARTIELS`  
**Branche :** `kte-training-engines-test`  
**Workflow :** [Run 51539183646](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51539183646) — terminé avec succès.  
**Artefact :** `kte-italy-2023-26-lineups-role-bridge` (3 006 371 octets, rétention jusqu'au 24 mars 2027).  
**Aucune certification H-3, aucun entraînement prédictif, aucune écriture Neon ni déploiement.**

## 1. Agrégats joueurs 2023/24 récupérés

- 20/20 clubs récupérés ; `league_id=4`, `season_id=356`.
- 20 fichiers JSON présents, aucun échec et aucun club en attente.
- 788 lignes joueur-saison au total ; les compteurs `count` correspondent aux longueurs des listes dans les 20 fichiers.
- Aucun identifiant joueur dupliqué à l'intérieur d'un même club.
- Les fichiers contiennent 72 champs de statistiques. `avg_rating` est absent pour 179 lignes ; ces valeurs restent manquantes, elles ne sont pas remplacées par zéro.
- Les deux saisons précédentes restent présentes dans l'archive de récupération : 2024/25 (812 lignes) et 2025/26 (803 lignes), chacune sur 20 clubs.

Les 20 fichiers 2023/24 se trouvent dans `data/raw/bzzoiro_historical/italy_serie_a/2023_24/teams/`. Les identifiants d'équipes correspondent aux 20 clubs des 380 enveloppes de matchs.

## 2. Disponibilité et récupération des compositions

Le contrôle API est terminé sur les 1 140 matchs :

| Indicateur | Résultat |
|---|---:|
| Matchs attendus | 1 140 |
| Disponibilités vérifiées | 1 140/1 140 |
| Statut API `confirmed` | 1 140 |
| Compositions confirmées sauvegardées | 1 140 |
| Disponibilités non confirmées / indisponibles | 0 |
| Conflits entre disponibilité et composition | 0 |
| Compositions prédites utilisées ou sauvegardées | 0 |
| Appels API terminés | 2 280 (1 140 availability + 1 140 lineups) |

Répartition : 380 matchs par saison (2023/24, 2024/25, 2025/26). Les fichiers sont dans `data/raw/bzzoiro_historical/italy_serie_a/lineup_audit/`, avec un JSONL de disponibilité et un rapport de synthèse.

### Contrôles de contenu complémentaires

Les 1 140 fichiers de composition sont des réponses marquées `confirmed`, mais le contenu n'est pas parfait :

- 1 anomalie de XI : Monza, événement `307372` (2024/25), n'a que 10 joueurs dans la liste des titulaires ; formation déclarée `3-4-2-1`. Ce match doit être mis en quarantaine pour le XI de départ jusqu'à vérification/correction.
- Les fichiers contiennent 53 102 entrées joueur (25 079 titulaires + 28 023 remplaçants). Parmi elles, 14 950 n'ont pas d'identifiant joueur renseigné (7 040 titulaires + 7 910 remplaçants). Les noms et numéros de maillot sont présents pour le rapprochement, mais un crosswalk fiable avec les IDs joueurs reste à faire avant jointure automatique.
- Les 1 140 statuts `confirmed` attestent le statut renvoyé par l'API ; ils ne signifient pas que chaque champ individuel est complet.

**Conclusion compositions :** couverture de statut API 100 %, mais intégrité individuelle à contrôler. Ne pas annoncer « 1 140 XI complets certifiés ».

## 3. Pont de postes et profils joueurs

Le pont construit hors ligne depuis `average_positions` et les statistiques joueur-match couvre :

| Saison | Apparitions avec minutes | Positions observées rapprochées | Couverture |
|---|---:|---:|---:|
| 2023/24 | 11 910 | 11 865 | 99,62 % |
| 2024/25 | 11 887 | 11 866 | 99,82 % |
| 2025/26 | 11 920 | 11 894 | 99,78 % |
| **Total** | **35 717** | **35 625** | **99,74 %** |

Codes disponibles : gardien (G), défenseur (D), milieu (M), attaquant (F). Dix enregistrements joueur-équipe-saison présentent plusieurs groupes de poste observés ; ils sont conservés et signalés, pas rejetés.

Limites :
- `average_positions` est une observation moyenne post-match ;
- les grands groupes GK/D/M/F sont exploitables à titre descriptif ;
- les sous-rôles tactiques (CB, latéral, sentinelle, relayeur, ailier, avant-centre) ne sont pas encore certifiés ;
- les compositions fournissent des listes de titulaires/remplaçants, mais les IDs manquants imposent un rapprochement prudent ;
- les positions et compositions rétrospectives ne prouvent pas la disponibilité H-3.

Les sorties du bridge sont `player_match_position_bridge.csv`, `club_season_role_profiles.csv`, `player_multi_role_observations.csv` et `position_bridge_report.json`.

## 4. Garde-fous et décision d'usage

- Aucun odds/cote ni H2H demandé ou utilisé.
- Aucune imputation des valeurs manquantes.
- Aucun entraînement prédictif, aucune écriture Neon, aucun déploiement.
- Ces agrégats et compositions sont rétrospectifs ; ils ne sont pas automatiquement admissibles comme variables pré-match.
- Avant une jointure KPE complète : résoudre les IDs joueurs manquants, traiter l'anomalie Monza et mesurer la couverture des champs par métrique.
- Avant KTE : maintenir la séparation chronologique, le cutoff H-3 et les partitions train/évaluation sans fuite.

**Verdict :** les quatre opérations de collecte et de construction prévues par le workflow ont été exécutées avec succès. La collecte des compositions est complète au niveau du statut API, mais les compositions ne sont pas encore certifiées au niveau de chaque XI ni des identifiants joueurs. Les données restent exploratoires, sans entraînement ni certification.
