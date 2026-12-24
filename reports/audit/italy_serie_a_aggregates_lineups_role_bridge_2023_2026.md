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


## 5. Suite KPE — rapprochement des IDs et profils rôle-premier

**Résultat d'analyse hors ligne :** `EXPLORATORY_CROSSWALK_AND_ROLE_PROFILES_BUILT_NOT_CERTIFIED`.

### Rapprochement des identifiants des compositions

Sur les 1 140 fichiers de compositions confirmées, 53 102 entrées joueurs (titulaires et remplaçants) ont été analysées :

| Méthode | Entrées |
|---|---:|
| ID déjà fourni par Bzzoiro | 38 152 |
| Correspondance exacte avec l'effectif saisonnier du même club | 14 545 |
| Alias explicite vérifié dans l'effectif saisonnier du même club | 405 |
| **IDs résolus** | **53 102 / 53 102** |
| Non résolus | **0** |
| Correspondances ambiguës | **0** |

Les 405 alias concernent les variantes de noms de la saison 2025/26. Chaque ID candidat a été contrôlé contre l'effectif agrégé du club concerné ; aucun rapprochement flou non vérifié n'a été utilisé. Les compositions brutes ne sont pas réécrites.

### Correction officielle de Monza–Milan

Le fichier Bzzoiro de l'événement `307372` ne contenait que 10 titulaires de Monza malgré la formation `3-4-2-1`. La feuille officielle de la Lega Serie A confirme Georgios Kyriakopoulos (ID 4200, numéro 77) dans le XI de départ. La correction est enregistrée séparément dans `confirmed_lineup_corrections.csv`, sans modifier le JSON source.

Source officielle : https://img.legaseriea.it/vimages/6726a150/2024-25_A_UNICO_UNI_11_MONMIL_ENG.pdf#page=2

### Profils joueur-saison KPE

| Saison | Profils agrégés |
|---|---:|
| 2023/24 | 788 |
| 2024/25 | 812 |
| 2025/26 | 803 |
| **Total** | **2 403** |

- 1 859 profils avec minutes jouées ; 544 fiches sans minute sont conservées avec le statut `NO_MINUTES`, sans score ni taux par 90.
- Groupes de rôle observés : 544 défenseurs, 696 milieux, 460 attaquants et 146 gardiens.
- 10 profils ont plusieurs groupes de rôle observés : ils sont signalés `MULTI_ROLE` et exclus des scores de comparaison par rôle.
- 3 profils avec minutes n'ont pas de groupe de rôle rapproché : ils restent `UNOBSERVED`.
- Les métriques saisonnières et taux par 90 sont produits avec couverture explicite. Les valeurs manquantes ne sont jamais remplacées par zéro.

Les indices exploratoires DEFENSE, DUELS, PASSES, RECOVERIES et CREATION sont des percentiles par saison et groupe de rôle, calculés uniquement à partir de métriques présentes et pour les joueurs ayant au moins 450 minutes. Pour les gardiens, DUELS et CREATION ne sont pas calculés. Ces indices ne sont ni calibrés ni certifiés et ne constituent pas un entraînement.

### Fichiers générés

- `artifacts/kpe_followup/lineup_player_id_crosswalk.csv` — 53 102 entrées.
- `artifacts/kpe_followup/confirmed_lineup_corrections.csv` — correction officielle Monza.
- `artifacts/kpe_followup/monza_307372_lineup_anomaly.json` — diagnostic.
- `artifacts/kpe_followup/player_season_role_profiles.csv` — 2 403 profils.
- `artifacts/kpe_followup/kpe_followup_report.json` — compteurs de contrôle.

Le générateur `scripts/build_kpe_serie_a_role_profiles.py` et le workflow `.github/workflows/kpe-serie-a-role-profiles-v2.yml` ont été ajoutés pour reproduire ces sorties depuis les trois artefacts historiques. Le workflow GitHub Actions de reproduction est terminé avec succès : [run 51546108301](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51546108301). L'artefact `kte-italy-kpe-crosswalk-role-profiles` (`17751376435`, 1 209 504 octets, rétention jusqu'au 24 mars 2027) a été téléchargé et contrôlé : 53 102 lignes de crosswalk, 2 403 profils et une correction officielle.

**Garde-fous maintenus :** aucune modification des données brutes, aucun XI prédit utilisé, aucun entraînement, aucune écriture Neon, aucun déploiement, aucun odds/cote ni H2H.


## 7. Sous-rôles tactiques KPE — extension exploratoire

La classification des sous-rôles tactiques et des trajectoires joueur est maintenant exécutée et vérifiée :
- 35 625 observations joueur-match ; 32 696 de confiance haute ou moyenne (91,78 %).
- 2 403 profils joueur-équipe-saison conservés, y compris les joueurs sans minutes.
- 963 profils avec un rôle principal stable ; 547 profils multi-rôles ; 308 échantillons faibles ; 38 profils à confiance faible uniquement ; 3 sans position moyenne ; 544 sans minute.
- 1 385 trajectoires par ID joueur sur les trois saisons.
- 35 observations joueur-match restent sans lien avec une entrée de composition et sont explicitement non classées.

Rapport détaillé : [Sous-rôles tactiques et trajectoires KPE](https://github.com/banzajeancy099-code/Kenny_test_public/blob/kte-training-engines-test/reports/kpe/serie_a_tactical_subroles_2023_2026.md).  
Workflow réussi : [run 51549141115](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51549141115).  
Artefact : `kte-italy-kpe-tactical-roles` (ID `17753525420`, rétention jusqu'au 24 mars 2027).

Les sous-rôles sont inférés à partir des formations et des positions moyennes ; ils restent exploratoires, pas certifiés. Aucun entraînement ni écriture Neon.


## 8. Revue externe KPE et correction des rôles de remplaçants

La revue externe a corrigé la confiance des rôles de remplaçants : aucun rôle inféré par proximité spatiale ne peut désormais être étiqueté confiance haute. Les profils de rôle principal et multi-rôles sont calculés uniquement à partir des titulaires confirmés.

- 25 065 titulaires ; 10 525 remplaçants ; 35 observations sans lien de composition.
- Confiance haute : 24 967 titulaires.
- Confiance moyenne : 98 titulaires + 7 631 remplaçants.
- Confiance faible : 2 894 remplaçants ; sous-rôle non résolu.
- Profils joueur-équipe-saison : 890 rôles principaux, 392 multi-rôles, 321 échantillons faibles, 253 utilisés uniquement comme remplaçants, 544 sans minute, 3 non observés.
- Dix sources officielles sont enregistrées dans `external_evidence_register.csv`, notamment trois rapports de la Lega Serie A et des publications officielles d'Inter, d'Atalanta et de l'AC Milan.

Rapport : [Revue externe des sous-rôles tactiques KPE](https://github.com/banzajeancy099-code/Kenny_test_public/blob/kte-training-engines-test/reports/kpe/serie_a_tactical_external_validation_2023_2026.md).  
Workflow : [run 51549925014](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51549925014).  
Artefact : `kte-italy-kpe-tactical-roles-external-review` (ID `17753061575`).

Les sources externes valident des formations et des cas de joueurs ciblés ; elles ne valident pas individuellement les 35 625 apparitions. Les 2 894 sous-rôles faibles restent ouverts. La classification reste exploratoire, sans entraînement ni écriture Neon.
