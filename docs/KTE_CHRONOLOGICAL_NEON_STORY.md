# KTE — histoire chronologique persistante dans Neon

**Statut : schéma et writer ajoutés au dépôt ; migration Neon non appliquée ; aucun historique métier écrit.**

## Objectif

Kenny ne doit pas calculer les cinq mémoires séparément puis les enregistrer en bloc à la fin. Chaque moteur doit écrire son propre état à chaque étape chronologique. Les cinq écritures d'un checkpoint sont atomiques : soit les cinq moteurs ont écrit, soit aucune écriture de ce checkpoint n'est conservée.

Les moteurs sont indépendants par compétition :
1. championnat ;
2. clubs ;
3. mercato ;
4. joueurs ;
5. longitudinal (comparaison, changements, histoire consolidée).

Chaque moteur publie au moins un état à chaque checkpoint. Si une information n'est pas encore observable, il écrit explicitement un état comme `not_yet_observable` ou `insufficient_evidence`, jamais une valeur inventée. Un moteur peut publier plusieurs faits dans son domaine au même checkpoint (plusieurs clubs, joueurs, transferts, dimensions).

## Ordre obligatoire d'une saison historique

Pour chaque compétition et chaque saison, un run indépendant est créé. L'ordre initial est imposé par le writer :

| Ordre | Étape | Ce que Kenny raconte |
|---:|---|---|
| 0 | `preseason_mercato` | Mouvements mercato effectifs avant le premier match ; arrivées, départs, dates, clubs et preuves disponibles. |
| 1 | `post_mercato_club_baseline` | État initial des clubs après le mercato : effectif documenté, entraîneur et structure connus. Le transfert reste un fait, pas une preuve d'impact. |
| 2 | `season_day_001` | Première journée calendaire de championnat : premier état de la saison après les matchs réellement terminés ce jour-là. |
| 3–12 | `matchday_001` à `matchday_010` | Chaque journée officielle est traitée dans l'ordre, sans sauter une journée. |
| 13 | `checkpoint_first_10_matchdays` | Première histoire consolidée après les dix premières journées : championnat, clubs, joueurs, mercato et longitudinal. |
| 14+ | `matchday_011` à `matchday_038` | Chaque journée restante est ajoutée chronologiquement. |
| Final | `season_final` | Bilan de saison après la dernière journée, avec les preuves et les lacunes conservées. |

Les six phases (0–<10 %, 10–<25 %, 25–<50 %, 50–<65 %, 65–<90 %, 90–100 %) sont calculées par `src/kenny/kte/season_phases.py` à partir du nombre de journées officielles terminées et du calendrier certifié. Les bornes sont testées explicitement ; une phase insuffisamment documentée reste incomplète.

Le code expose maintenant `build_season_stage_plan(matchday_count)` : le nombre de journées est un paramètre obligatoire du writer Neon (`persist_step` et `persist_memory_checkpoint`) et doit provenir du calendrier certifié de la compétition. Le checkpoint des dix premières journées n'est créé que si la compétition possède au moins dix journées. La valeur 38 n'est donc plus codée comme règle universelle. La séquence ci-dessus est le plan initial de la Serie A italienne.

## Ce que chaque moteur écrit

- **Mercato** : registre des mouvements et leur date effective. Après transfert, le moteur conserve les fenêtres avant/après ; il écrit `insufficient_evidence` jusqu'à disposer d'assez de matchs comparables.
- **Clubs** : baseline après mercato, puis évolution après chaque journée : résultats, points, buts, forme, trajectoire et changements documentés. Les marqueurs entraîneur/effectif sont des proximités temporelles, pas des causes.
- **Joueurs** : club, minutes, titularisations et contributions observées par match/journée ; les sources xG/xA restent séparées.
- **Championnat** : tendances et comportements propres à la compétition, mis à jour au fil des journées et des phases.
- **Longitudinal** : histoire consolidée des preuves reçues, changements progressifs, améliorations courtes, ruptures observées et comparaisons entre saisons consécutives.

## Règles de temps et de provenance

Deux temps ne doivent jamais être confondus :
- `event_time` : quand le fait s'est produit dans l'histoire réelle ;
- `recorded_at` : quand Kenny l'a enregistré dans Neon.

Une reconstruction historique effectuée aujourd'hui est une reconstitution rétrospective, pas une collecte faite en direct à l'époque. Les données sans preuve de disponibilité historique sont marquées `retrospective_only` ou `availability_unknown`. Elles peuvent nourrir une histoire rétrospective, mais jamais une variable pré-match du passé.

Une écriture `pre_match_certified` exige `observed_at`, `available_at` et une disponibilité au moins trois heures avant l'instant de décision. Les données post-match ne sont jamais transformées en preuves pré-match.

Les règles historiques restent inchangées :
- 2023/24, 2024/25, 2025/26 sont les saisons historiques, traitées dans cet ordre ;
- 2026/27 est un run de suivi courant distinct, jamais fusionné aux deltas historiques ;
- matchs de championnat uniquement, coupes séparées, amicaux exclus ;
- aucune cote, aucun marché, aucun H2H ;
- aucune valeur manquante inventée ;
- aucune fusion automatique entre championnats.

## Garanties de persistance

Le fichier `src/kenny/kte/neon_story.py` apporte `ChronologicalStoryWriter` et `build_season_stage_plan(matchday_count)` :
- le run est lié à une compétition, une saison, une piste historique/courante et une empreinte du manifeste source ;
- chaque checkpoint exige les cinq domaines moteurs ;
- plusieurs faits par moteur sont autorisés ;
- toutes les écritures du checkpoint sont effectuées dans une seule transaction ;
- un verrou transactionnel sérialise les écritures d'un run ;
- l'ordre des checkpoints est strict, sans saut, et les dates d'événement ne peuvent pas reculer ;
- le premier checkpoint doit être le mercato, puis baseline clubs, premier jour et journées ;
- le checkpoint des dix premières journées est obligatoire après la journée 10 lorsque le calendrier certifié comporte au moins dix journées ;
- chaque écriture reçoit le nombre réel de journées du calendrier certifié ; la séquence est vérifiée contre l'index exact du checkpoint, pas seulement contre le nom de l'étape précédente ;
- les empreintes rendent les répétitions idempotentes ;
- chaque run possède un `run_version` ; une correction de manifeste ouvre une nouvelle version de run, sans écraser la précédente ;
- les corrections produisent une nouvelle empreinte et un nouvel historique, jamais une modification silencieuse ;
- les écritures métier et événements narratifs sont append-only ;
- les payloads contenant des clés de cotes/marchés ou H2H sont refusés ;
- aucune connexion Neon n'est créée par défaut : le programme reçoit une factory DB-API explicite.

Le schéma est défini dans `migrations/20261216_kte_chronological_story_pipeline.sql`. Le trigger PostgreSQL refuse de terminer une étape si son prédécesseur immédiat ou une dépendance déclarée n'est pas terminée.

## Ce qui reste à raccorder avant la première écriture

1. Adapter les archives Bzzoiro normalisées vers les sorties des cinq moteurs.
2. Construire le calendrier certifié et les journées officielles de chaque saison.
3. Produire le manifeste et les empreintes de preuves pour chaque étape.
4. Brancher la factory DB-API sur la branche Neon dédiée à l'historique.
5. Appliquer la migration sur cette branche dédiée, après vérification qu'il ne s'agit ni de la base de production ni de la base d'observation.
6. Exécuter d'abord les tests et un run de démonstration contrôlé, puis vérifier dans Neon l'ordre des étapes et les cinq écritures par checkpoint.

**Important :** le projet Neon `kenny-football-history` (`round-dust-37702197`) était encore sur sa branche `main` archivée et sans tables applicatives lors de l'inspection du 16 décembre 2026. La migration ci-dessus n'a donc pas été appliquée et aucune écriture réelle dans Neon n'a été effectuée. Ne pas rediriger cette intégration vers une autre base `DATABASE_URL` par défaut.


## Détection des changements déjà disponible

Le dépôt contient aussi `src/kenny/kte/trend_detection.py`, qui complète les cinq mémoires sans fusionner leurs responsabilités :
- `gradual_championship_change` pour une tendance progressive du championnat ;
- `sustained_club_improvement` et `sustained_club_decline` lorsque le sens de l'indicateur est défini ;
- `durable_style_change` pour un changement catégoriel persistant ;
- `short_lived_improvement` lorsqu'une amélioration revient près de son niveau initial ;
- `observed_break_near_structural_change` lorsqu'un changement est temporellement proche d'un changement d'entraîneur ou d'effectif, sans établir de causalité ;
- `insufficient_evidence` lorsque les fenêtres sont trop peu documentées ou interrompues.

Les fenêtres doivent être consécutives, datées, certifiées et comparables. Les métriques sans sémantique directionnelle ne sont pas qualifiées automatiquement d'amélioration ou de déclin. Les événements structurels restent des marqueurs de contexte, jamais des causes démontrées.


## Phases saisonnières déterministes

`season_phase_for_matchdays(completed_matchdays, total_matchdays)` convertit le progrès du calendrier de championnat en phase 1 à 6. Le calcul n'inclut que les journées officielles de ligue et ne doit pas intégrer les coupes ni les amicaux. La fonction accepte les formats de championnat différents (par exemple 38 ou 34 journées) sans supposer une saison de 38 matchs.
