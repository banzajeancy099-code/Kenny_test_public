# Inventaire des archives existantes — quatre domaines Serie A

Date de contrôle : 2026-12-17  
Périmètre : dépôts Kenny et artefacts GitHub Actions déjà identifiés pour la Serie A, saisons 2023/24, 2024/25 et 2025/26.  
Branche : `collection/italy-historical-availability-2023-2026`.

## Résumé exécutif

| Domaine | Données retrouvées | Couverture constatée | Disponibilité pré-match H-3 |
|---|---|---|---|
| Compositions | 27 fichiers de compositions, 54 équipes, titulaires, remplaçants, formations | 27/1 140 matchs du périmètre (2,37 %), uniquement un lot ciblé 2023/24 ; ce ratio décrit les archives retrouvées, pas un échantillon aléatoire | 0 certifiée |
| Blessures / suspensions | Aucun registre historique identifié ; les 27 fichiers de composition ont un tableau `unavailable_players` vide pour chacune des 54 équipes | 0 entrée d'indisponibilité prouvée dans le lot inspecté | 0 certifiée |
| Entraîneurs | Identifiants et objets entraîneurs dans les événements historiques | 2023/24 : 174/760 côtés-match renseignés (22,89 %) ; 2024/25 : 760/760 ; 2025/26 : 760/760. Une présence par match ne constitue pas une chronologie de mandat | 0 certifiée pour la date de disponibilité pré-match |
| Affiliations joueurs | 9 247 occurrences de transferts déclarées et 2 805 occurrences de snapshots/profils d'effectif ; 12 052 occurrences totales | Couverture documentaire importante, mais mouvements et périodes d'affiliation non certifiés | 0 date effective certifiée ; 0 H-3 |

Aucun pourcentage global des quatre domaines n'est calculé : les unités, dénominateurs et niveaux de preuve diffèrent.

## 1. Compositions officielles structurées

### Sources inspectées
- Workflow d'audit ciblé : [run 49988324436](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49988324436).
- Artefact : `kte-italy-targeted-player-matchday-audit`, ID `17086666010`, 55 fichiers dans le ZIP, 3 640 244 octets décompressés.
- SHA-256 du ZIP téléchargé : `d38ccda67df4f3fe1f736704720d5ec9f865947b025cf5c747f4b419fdae3586`.
- Appels du workflow : 54 tentés, 54 terminés.
- Rapport interne : `targeted_player_match_audit_report.json`.

### Comptage vérifié
- 27 matchs distincts, tous en Serie A 2023/24.
- 27/27 fichiers portent `lineup_status=confirmed`.
- 54 feuilles équipe (domicile/extérieur).
- 54/54 formations renseignées.
- 594 titulaires (11 par équipe).
- 680 places de remplaçants.
- 54/54 listes `unavailable_players` présentes mais vides.
- `updated_at` se situe entre `2026-12-09T01:31:47Z` et `2026-12-09T01:33:03Z`.

### Limites
Les 27 matchs ont été sélectionnés pour contrôler des cas ciblés de joueurs ayant changé de club ou de statut. Ils ne constituent pas une collecte exhaustive ni un échantillon représentatif des 1 140 matchs. Les horodatages `updated_at` prouvent une mise à jour de l'objet, pas la première publication historique de la composition. Le statut `confirmed` ne suffit donc pas à certifier une disponibilité H-3. Les listes d'indisponibles vides ne prouvent pas qu'aucun joueur n'était blessé ou suspendu.

État : données structurées réelles retrouvées, couverture très partielle et temporalité non certifiée.

## 2. Blessures, suspensions et indisponibilités

### Sources inspectées
- Les 1 140 enveloppes d'événements des trois saisons dans l'artefact Bzzoiro historique `17029916498`.
- Les 27 fichiers de composition du lot ciblé `17086666010`.
- Les index joueur-match et joueur-équipe-saison de l'artefact `17084998349`.

### Résultat
- Aucun champ ou registre d'événement correspondant explicitement à une blessure, suspension ou indisponibilité historique n'a été trouvé dans les enveloppes événement inspectées.
- Les 54 listes d'indisponibles des compositions ciblées sont présentes mais vides.
- Les minutes jouées, la non-présence sur une feuille de match et les absences de statistiques ne sont pas des preuves d'une blessure ou d'une suspension.
- Les données de joueurs disponibles sont principalement post-match ou rétrospectives.

État : aucune donnée historique d'indisponibilité certifiable retrouvée dans les artefacts inspectés. Une collecte dédiée par annonces officielles, rapports médicaux publics et décisions disciplinaires reste nécessaire. Les rumeurs ne doivent pas être converties en faits.

## 3. Chronologie historique des entraîneurs

### Sources inspectées
- Les 1 140 fichiers événement des trois saisons dans l'artefact `17029916498`.
- Champs `home_coach_id`, `away_coach_id`, `home_coach` et `away_coach` des objets `event_detail`.

### Comptage
| Saison | Matchs | Côtés-match attendus | Côtés-match avec identifiant entraîneur | Couverture |
|---|---:|---:|---:|---:|
| 2023/24 | 380 | 760 | 174 | 22,89 % |
| 2024/25 | 380 | 760 | 760 | 100 % |
| 2025/26 | 380 | 760 | 760 | 100 % |
| Total | 1 140 | 2 280 | 1 694 | 74,30 % |

Identifiants distincts observés dans les champs de l'objet événement : 21 en 2023/24, 22 en 2024/25 et 20 en 2025/26. Ces nombres ne sont pas des comptes de changements d'entraîneur : les mêmes entraîneurs apparaissent sur plusieurs matchs et des périodes d'intérim peuvent exister.

### Limites
Les identifiants présents sur un événement ne prouvent pas la date de nomination, la date effective de prise de fonction ou la date de départ. Les métadonnées tactiques du fournisseur ne remplacent pas les annonces officielles. La chronologie doit être reconstruite par club et par période avec des sources de nomination, de départ et d'intérim.

État : métadonnées d'entraîneurs exploitables comme pistes de rapprochement, chronologie des mandats non établie.

## 4. Dates effectives d'affiliation des joueurs

### Sources inspectées
- Artefact historique Bzzoiro `17029916498`, SHA-256 `7e652417d682f261a29dbd0ecdee9ddbcc13b0d7cd2c9fabbaa5823bcf5f49d4`.
- Artefact de récupération joueur-saison `17084998349`, SHA-256 `bc331f7000d92c541a65f6a12880279d4a44dc6ace824e6e061acf2a57996627`.
- Registres transversaux du mercato dans `data/italie/mercato_global/`, issus du workflow [run 50092358745](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50092358745).

### Volumes disponibles
- 9 247 lignes issues de fichiers `transfers.json` Bzzoiro.
- 2 805 occurrences issues de fichiers `squad.json` (snapshots/profils d'effectif, pas nécessairement des mouvements).
- 12 052 occurrences documentaires conservées.
- 11 777 lignes dans une vue de dédoublonnage technique provisoire ; les 275 regroupements ne sont pas des doublons métier prouvés.
- Les dates demeurent déclarées par le fournisseur. Les champs `joined`, les dates d'annonces, les snapshots d'effectif et les dates FIGC de mandat ne sont pas des dates effectives par défaut.

### Limites et réserve de nettoyage
Aucune date effective d'affiliation n'est certifiée à ce stade. Le registre de récupération du mercato signale aussi une valeur financière résiduelle dans une chaîne libre imbriquée des fichiers dérivés actuellement publiés. Ces fichiers ne doivent pas être réutilisés comme données assainies avant régénération et audit du filtre récursif. Les archives sources restent inchangées.

État : corpus documentaire volumineux mais sémantique des dates et périodes d'affiliation non certifiée.

## 5. Matrice de priorité de collecte

| Priorité | Domaine | Action requise |
|---|---|---|
| P0 | Blessures/suspensions | Construire un registre daté par joueur et match à partir de sources officielles/club ; séparer confirmé, douteux, suspendu, malade, retour et non sélectionné |
| P0 | Compositions | Étendre la collecte de 27 à tous les matchs des trois saisons ; capturer les deux équipes, formation, titulaires, banc et horodatage original de première publication |
| P1 | Entraîneurs | Compléter 2023/24 et établir les périodes de mandat officielles pour les trois saisons ; gérer intérims et chevauchements |
| P1 | Affiliations | Auditer les 9 247 occurrences, séparer transferts et snapshots, puis corroborer les dates effectives par enregistrements officiels et annonces de clubs |

## 6. Règles de certification

Pour toute observation associée à un match, une utilisation pré-match exige une preuve indépendante que :

`source_available_at_utc <= target_fixture_kickoff_utc - 3 hours`

L'horodatage de collecte, `updated_at`, la date d'un article sans première disponibilité vérifiée, un champ `joined` ou un simple `confirmed` ne satisfont pas cette exigence. À défaut, conserver la donnée mais la marquer `NOT_CERTIFIED_H3`.

Les états de données restent distincts : `VALUE`, `NULL_EXPLICIT`, `KEY_ABSENT`, `INVALID`, `NOT_APPLICABLE`, `NOT_CHECKED`.

## 7. Décision opérationnelle

- Inventaire des artefacts existants : effectué pour les artefacts identifiés ci-dessus.
- Nouvelles données sportives collectées pendant cet inventaire : aucune.
- Quota Bzzoiro : non sollicité ; aucune clé utilisée.
- Sources payantes ou authentifiées : non sollicitées.
- Archives sources : conservées sans modification.
- Écriture Neon : non effectuée.
- Entraînement KTE : non effectué.
- Déploiement : non effectué.

La prochaine phase est la collecte documentaire officielle et la récupération de nouvelles sources publiques accessibles, domaine par domaine. Toute dépendance à un abonnement, une clé ou une source privée doit être signalée avant de la solliciter.
