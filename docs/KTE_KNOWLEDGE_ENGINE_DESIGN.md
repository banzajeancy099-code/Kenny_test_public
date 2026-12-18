# KTE — cinq mémoires et apprentissage longitudinal

**Statut : architecture des cinq mémoires implémentée ; premier constructeur descriptif championnat/clubs ajouté pour l'Italie 2023/24 ; comparaison multi-saison, complétion des lots métier et apprentissage prédictif non activés.**

## Architecture des mémoires

1. **Mémoire du championnat** : tendances et comportements par compétition, saison et six phases. Phases : 0–<10 %, 10–<25 %, 25–<50 %, 50–<65 %, 65–<90 %, 90–100 %. Une observation de championnat sans phase est refusée.
2. **Mémoire des clubs** : bilans certifiés adaptés en faits de connaissance par championnat et club. Les dimensions `club.*` comparent les trajectoires 2023/24, 2024/25 et 2025/26. Les dimensions `club.current_tracking.*` suivent 2026/27 dans un compartiment distinct, sans delta historique.
3. **Mémoire du mercato** : registre chronologique des arrivées/départs ; le mouvement est une information, pas une preuve d'impact. Les changements du joueur et du club ne sont comparés qu'avec des fenêtres avant/après suffisantes et des matchs de championnat certifiés.
4. **Mémoire des joueurs** : rôles, minutes, titularisations, contributions et importance, toujours séparés par joueur, club, compétition, saison et fournisseur xG/xA.
5. **Apprentissage longitudinal** : agrège les observations documentées, compare uniquement les saisons consécutives et phases correspondantes, identifie les changements et produit des snapshots identifiables. `build_five_memory_snapshot()` assemble les quatre mémoires métier et la vue longitudinale ; il compare les empreintes des preuves à l'instantané précédent et signale les preuves ajoutées, retirées ou corrigées. Une nouvelle preuve conduit à reconstruire un snapshot ; l'ancien n'est pas écrasé.

## Adaptation et certification

`knowledge_engine.py` fournit `build_five_memory_snapshot()` et `MemoryRevision` pour assembler les cinq mémoires, comparer les preuves entre versions et conserver un historique logique des révisions en mémoire.

`memory_layers.py` fournit :
- le calcul des six phases à partir de matchs terminés / calendrier de championnat ;
- une entrée normalisée `MemoryFact` pour les quatre familles factuelles ;
- l'adaptation en `KnowledgeObservation` en conservant compétition, entité, saison, phase et provenance ;
- `build_club_season_facts()` convertit les bilans de club en métriques certifiées (points/match, buts pour/contre par match, totaux, classement et matchs joués), en conservant les nulls ;
- `build_club_evolution_facts()` relie staff, absences, profondeur documentée, rôles/minutes, contributions individuelles, finances par devise, mouvements mercato et observations tactiques à la mémoire longitudinale ;
- les joueurs restent dans un scope `player`, tandis que les observations club/mercato/tactiques restent dans le scope `club` ; les xG/xA restent séparés par fournisseur ;
- l'impact du mercato n'est mémorisé que lorsque le moteur de fenêtres avant/après déclare les deux fenêtres comparables et que toutes les preuves se rattachent à une seule saison ; les deltas restent descriptifs ;
- la profondeur d'effectif par match exige la provenance certifiée du calendrier dans `league_fixture_provenance` ; sans cette preuve, aucun fait de profondeur n'est émis ;
- les observations tactiques utilisent uniquement le vocabulaire et les preuves admis par `tactical_behavior.py`.
- des contrôles stricts séparant les trois saisons historiques de 2026/27.

Les adaptateurs ne certifient pas une source. Ils exigent une `Provenance` auditée, et refusent une mémoire de championnat sans phase. Les faits non certifiés ou publiés après l'instant de décision ne sont pas intégrés.

## Règles d'interprétation

- Aucun mélange de championnats, coupes, amicaux, saisons, phases, clubs ou joueurs.
- Aucune cote, imputation ou valeur inventée.
- Les fournisseurs xG/xA restent distincts.
- Les transferts sont descriptifs ; aucun lien causal automatique entre transfert et résultat.
- Les connaissances sont révisables : toute nouvelle preuve certifiée nécessite un nouveau snapshot reproductible. Aucune mutation silencieuse d'un ancien snapshot.
- Les données post-match servent à la mémoire rétrospective seulement après leur publication ; elles ne deviennent pas des variables pré-match d'un match passé.

## Limites actuelles

- Les adaptateurs normalisent les faits fournis ; ils ne collectent pas automatiquement les données des API et ne valident pas les documents sources.
- Les snapshots, révisions et consolidations sont persistés localement de façon versionnée et vérifiable. La persistance reste explicite et locale ; aucune persistance Neon, réseau, déploiement ni entraînement historique n'est activé.
- Les connaissances actuelles sont descriptives, pas une preuve de causalité.
- Les faits `club.current_tracking.*` de 2026/27 ne sont jamais comparés aux dimensions historiques `club.*` ; le suivi courant ne peut donc pas modifier les deltas 2023/24–2025/26.
- Le moteur prédictif reste bloqué jusqu'à certification complète, validation chronologique indépendante et autorisation explicite.


## Stockage versionné des cinq mémoires

`memory_store.py` fournit `FiveMemoryStore`, un stockage local explicite et append-only :
- chaque snapshot est écrit dans `snapshots/<snapshot_id>.json` ; les versions existantes ne sont jamais remplacées ;
- un manifeste conserve les observations complètes, y compris les preuves rejetées, avec source, date observée, date de disponibilité, certification et version de définition ;
- le payload possède une empreinte SHA-256 recalculée à la lecture ;
- les écritures utilisent un fichier temporaire, `fsync` puis remplacement atomique ; `latest.json` est lui aussi remplacé atomiquement ;
- `load(snapshot_id)` récupère une version précise ; `load()` récupère la dernière ;
- la lecture reconstruit les connaissances depuis le manifeste et vérifie l'identifiant, l'empreinte et la liste des preuves.

Le stockage ne s'active pas automatiquement : l'appelant doit fournir explicitement un répertoire local. Il ne fait aucun accès réseau, aucune connexion Neon et aucun chargement de données historiques. Le format porte un numéro de schéma pour permettre les migrations futures. Les fichiers doivent être protégés par les permissions du système hôte et sauvegardés hors du dépôt public si les données sont sensibles.


### Récupération ciblée des mémoires

`FiveMemoryStore.select()` permet de sélectionner un seul domaine métier :
- `championship` : connaissances d'un championnat ;
- `clubs` : faits du club, à l'exclusion des dimensions `mercato.*` ;
- `mercato` : uniquement les dimensions `mercato.*`, dans le scope club ;
- `players` : connaissances du joueur, dans son scope propre ;
- `longitudinal` : changements documentés entre saisons.

Les filtres facultatifs sont `competition_id`, `scope_id`, `season_id`, `phase` et `dimension_prefix`. Le résultat contient les connaissances sélectionnées, les changements correspondants et uniquement les observations dont les identifiants de preuve sont référencés par ces connaissances.

La sélection lit et vérifie un snapshot déterminé (la dernière version par défaut, ou une version demandée). Elle ne parcourt pas toutes les versions historiques du répertoire. Le format actuel reste un fichier par snapshot : le fichier sélectionné est vérifié dans son intégralité avant le filtrage. Ce n'est donc pas encore un stockage physique en fragments indépendants par club/joueur/championnat. Aucun résultat n'est automatiquement activé ni injecté dans un autre moteur.


### Fragments physiques indépendants

Le stockage local propose aussi `FiveMemoryStore.save_sharded()` et `select_sharded()`.

- Chaque connaissance d'un domaine métier est écrite dans un fragment indépendant, avec uniquement ses observations de preuve.
- Chaque changement longitudinal possède son propre fragment, relié aux observations des deux saisons comparées.
- Un manifeste versionné indexe les fragments par domaine, championnat, scope, saison, phase et dimension.
- Le pointeur `sharded-latest.json` identifie le manifeste courant. Les fragments et manifestes sont immuables pour un identifiant de snapshot.
- Une requête ciblée lit le manifeste puis uniquement les fragments qui satisfont les filtres. Elle ne charge pas le snapshot JSON complet.
- Le checksum du manifeste, celui de chaque fragment, les métadonnées de scope et les chemins relatifs sont vérifiés avant restitution.

Exemple d'utilisation locale :

```python
from kenny.kte.memory_store import FiveMemoryStore

store = FiveMemoryStore("/chemin/local/protege/kte-memory")
store.save_sharded(snapshot, observations)
club_memory = store.select_sharded(
    "clubs", competition_id="league-id", scope_id="club-id", season_id="2023/24"
)
player_memory = store.select_sharded("players", scope_id="player-id")
```

Le format historique `save()` / `load()` reste disponible pour les snapshots complets et la reconstruction intégrale. Les fragments ne sont pas encore une sauvegarde distante ni une synchronisation multi-appareils. Le stockage doit rester hors du dépôt public s'il contient des données privées. Aucun accès Neon, entraînement historique, collecte API ou activation automatique n'est déclenché.


## Révision contrôlée des mémoires

Le dépôt local expose `FiveMemoryStore.revise(delta, decision_time, ...)` pour
appliquer des preuves nouvelles sans écraser l'historique.

- Un identifiant nouveau est une preuve ajoutée.
- Le même identifiant avec un contenu/provenance différent est une correction,
  enregistrée avec les empreintes avant/après.
- Une preuve existante n'est retirée que via
  `retracted_observation_ids`; la trace de rétractation conserve son identifiant
  et son empreinte précédente.
- Chaque révision produit un nouvel instantané immuable et un fichier
  `revisions/<snapshot_id>.json` avec checksum, parent, décision temporelle et
  périmètres touchés. Les instantanés antérieurs restent lisibles.
- Une mise à jour sans changement ne crée pas de nouvel instantané.
- Une base de révision qui n'est plus la tête courante est refusée pour éviter
  d'écraser une mise à jour concurrente.

Cette première version reconstruit le snapshot cohérent à partir des observations
actives, puis réécrit le manifeste des fragments du nouveau snapshot. Elle calcule
et journalise les périmètres touchés, mais ne prétend pas encore éviter le coût de
recalcul des domaines non touchés. Aucun accès réseau/Neon, entraînement ni
activation automatique n'est effectué.


## Révision incrémentale et réutilisation des fragments

Les révisions ciblent les séries définies par championnat, type et identifiant
d'entité, dimension et phase. Toutes les saisons d'une série touchée sont
recalculées ensemble afin de maintenir les comparaisons longitudinales
consécutives. Les connaissances et changements des autres séries sont repris
du snapshot parent sans réagrégation.

Le manifeste du nouveau snapshot référence directement les fragments immuables
des séries non touchées, avec leur `origin_snapshot_id`. Seuls les fragments
des séries touchées sont recalculés et écrits dans le nouveau répertoire. Le
lecteur vérifie l'intégrité du manifeste et l'origine de chaque fragment.
Un changement de l'instant de décision invalide également les séries dont
l'admissibilité temporelle change.

La reconstruction complète demeure un contrôle de cohérence. Les tests
comparent les résultats incrémentaux au constructeur complet et vérifient
que les fragments des autres clubs/joueurs ne sont ni recalculés ni réécrits.
Aucun apprentissage prédictif, appel externe ou accès Neon n'est déclenché.


## Consolidation des tendances récurrentes et temporaires

`build_consolidated_knowledge()` classe les séries descriptives à partir des
seules observations certifiées et disponibles avant l'instant de décision.
Les séries restent isolées par championnat, type d'entité, club/joueur,
dimension et phase.

- Une catégorie est récurrente uniquement si elle domine dans au moins deux
  saisons consécutives avec un volume minimal documenté.
- Une catégorie dominante sur une seule saison, puis remplacée, est classée
  temporaire ou changeante.
- Une mesure numérique peut être classée stable, croissante, décroissante ou
  changeante à partir des moyennes saisonnières et de seuils explicites.
- Les séries trop peu documentées restent `insufficient_evidence`.
- Chaque classification conserve les identifiants de toutes les preuves admises.
- Les saisons manquantes ne sont jamais sautées pour fabriquer une répétition.
- Les phases, clubs, joueurs, compétitions et dimensions ne sont jamais fusionnés.

Ces étiquettes sont descriptives et non causales. Les seuils sont configurables ;
ils doivent être adaptés à la définition et à l'unité de chaque métrique avant
tout usage opérationnel. Aucun moteur prédictif, collecte API, accès Neon,
écriture de données métier ou entraînement historique n'est déclenché.


### Persistance et récupération de la consolidation

Chaque appel de sauvegarde d'un snapshot via `FiveMemoryStore.save()`,
`save_sharded()` ou la révision incrémentale écrit également une consolidation
immuable dans `consolidations/<snapshot_id>.json`. Le fichier contient la
classification, les valeurs saisonnières et les identifiants des preuves,
avec un checksum SHA-256 lié au snapshot.

`load_consolidated(snapshot_id)` vérifie le checksum puis reconstruit la
consolidation depuis les observations du snapshot pour contrôler son contenu.
`select_consolidated()` permet de filtrer par championnat, type d'entité,
identifiant de club/joueur, dimension, phase ou classification. Une correction
ou une nouvelle preuve produit une nouvelle consolidation associée au nouveau
snapshot ; les versions antérieures restent inchangées.

Les tendances numériques et catégorielles sont évaluées sur des saisons
suffisamment documentées et strictement consécutives. Une saison manquante ou
insuffisamment documentée interrompt la série ; aucune comparaison ne saute
une saison absente. Cette consolidation reste descriptive, sans causalité,
prédiction ni activation automatique.


## Détection des tendances, styles durables et ruptures temporelles

`trend_detection.py` ajoute `detect_longitudinal_patterns()`, qui travaille sur
des fenêtres chronologiques explicites et des preuves certifiées disponibles
avant `decision_time`.

- **Championnat** : détecte une évolution progressive d'un indicateur lorsque
  plusieurs fenêtres consécutives documentent une variation de même sens.
- **Club** : distingue une amélioration soutenue d'un déclin soutenu ; une seule
  mauvaise fenêtre ne suffit pas à qualifier un déclin.
- **Style tactique** : identifie un changement durable lorsqu'une catégorie
  nouvelle remplace le comportement de référence et se maintient sur plusieurs
  fenêtres consécutives.
- **Amélioration courte** : signale une progression suivie d'un retour proche
  du niveau initial comme `short_lived_improvement`, sans la transformer en
  tendance durable.
- **Rupture structurelle** : les marqueurs `coach_change` et `squad_change`
  peuvent être rapprochés dans le temps d'une rupture observée. La classe
  `observed_break_near_structural_change` signifie uniquement une proximité
  temporelle ; elle ne signifie jamais « causé par ».

Les fenêtres doivent être construites à partir de matchs de championnat
uniquement, sans coupes ni amicaux. Une fenêtre insuffisamment documentée
interrompt la continuité. Les dimensions, championnats et clubs restent isolés.
Les observations tardives ou non certifiées sont rejetées ; les identifiants
des preuves retenues et les événements associés sont conservés dans le résultat.

Pour un indicateur de club, le sens « meilleur » doit être fourni explicitement
avec `club_metric_directions` (`higher_is_better` ou `lower_is_better`). Sans
cette définition, le moteur signale seulement `progressive_club_metric_change`
et ne l’appelle ni amélioration ni déclin. Les améliorations temporaires exigent
également cette définition. Les seuils par défaut sont des garde-fous techniques,
pas des seuils universellement valides : ils doivent être calibrés séparément
pour chaque indicateur et sa définition avant toute interprétation opérationnelle. Ce
moteur est descriptif : il ne collecte aucune donnée, n'entraîne aucun modèle,
n'écrit pas dans Neon et n'établit aucune causalité.


### Connexion des tendances aux cinq mémoires

`build_memory_trend_patterns()` relie maintenant les faits normalisés
`MemoryFact` des mémoires championnat et clubs au détecteur de tendances.

- L'adaptateur ne prend que les couches `championship` et `club` ; les faits
  de joueurs et de mercato ne sont pas transformés en métriques de performance.
- Chaque fait doit avoir une fenêtre explicite fournie par
  `window_bounds[(season_id, phase)] = (start, end)`. L'adaptateur ne déduit
  jamais les bornes d'une saison à partir d'une date de collecte.
- Les dimensions de championnat sont séparées par phase ; les dimensions de
  club restent isolées par compétition et club.
- Les faits 2026/27 sont préfixés `current_tracking.` et ne peuvent pas
  prolonger une série historique 2023/24–2025/26.
- Les événements certifiés d'entraîneur ou d'effectif sont transmis séparément
  comme `StructuralChangeMarker`. Leur proximité avec une rupture est
  descriptive et n'établit aucune causalité.
- Les métriques de club exigent toujours une définition explicite de leur sens
  favorable via `club_metric_directions`.

L'appelant doit fournir les bornes temporelles officielles correspondant aux
fenêtres et ne doit construire ces faits qu'à partir de matchs de championnat
terminés, sans coupes ni amicaux. Cette connexion est un adaptateur en mémoire :
elle ne modifie aucun snapshot, ne persiste rien automatiquement et n'active
aucune prédiction. Pour conserver les résultats, l'appelant doit créer une
nouvelle révision/snapshot avec le mécanisme existant après contrôle des preuves.


## Révisions dérivées de la mémoire longitudinale

`TrendRevisionStore` transforme les sorties validées de `detect_longitudinal_patterns()`
en artefacts de révision append-only rattachés à l'identifiant exact d'un snapshot
parent. Chaque révision porte son horodatage de génération, ses patterns, le domaine
`longitudinal`, la liste des identifiants de preuves d'origine et un checksum SHA-256.

Les patterns ne sont **pas** convertis en `KnowledgeObservation`, ne reçoivent
aucune certification et ne sont jamais réinjectés comme preuves dans le détecteur.
Le stockage vérifie que chaque identifiant de preuve existe dans le manifeste
certifié du snapshot parent, refuse les interprétations causales et conserve les
événements structurels comme simples marqueurs temporels. Les artefacts sont
écrits sous `trend_revisions/<snapshot_id>/<revision_id>.json` ; les anciennes
révisions et le snapshot parent ne sont jamais remplacés. `load(snapshot_id)`
vérifie le checksum, le lien parent et le manifeste des preuves avant restitution.

Exemple local explicite :

```python
from kenny.kte import FiveMemoryStore, TrendRevisionStore

memory = FiveMemoryStore("/chemin/local/protege/kte-memory")
revision_store = TrendRevisionStore(memory)
revision = revision_store.save(snapshot_id, detected_patterns, generated_at)
history = revision_store.load(snapshot_id)
```

Cette révision enrichit uniquement la cinquième mémoire descriptive. Elle ne
modifie pas les quatre mémoires métier, n'altère pas le snapshot source et
n'active ni prédiction, ni entraînement, ni collecte, ni écriture Neon.


## Verrou temporel pré-match de trois heures

`longitudinal_engines.py` expose désormais `prematch_cutoff(target_kickoff)` et
`admissible_for_target_match(provenance, target_kickoff)` :

- la limite est fixée à exactement trois heures avant le coup d'envoi du match à prédire ;
- la disponibilité doit être strictement antérieure à cette limite ; une donnée publiée exactement à la limite est refusée ;
- la provenance doit être certifiée et ses horodatages doivent être munis d'un fuseau ;
- le coup d'envoi passé à cette fonction est celui du match cible, pas celui du match historique ayant produit la statistique ;
- les fonctions d'agrégation qui reçoivent `decision_time` doivent recevoir cette limite pré-match calculée pour le match cible. Le helper évite de recalculer ou d'interpréter cette règle différemment selon les moteurs.

Des tests couvrent la donnée disponible juste avant la limite, exactement à la limite, après la limite, ainsi que les sources non certifiées et les dates sans fuseau. Ce verrou est une règle d'admissibilité logicielle ; il ne certifie pas à lui seul la véracité des horodatages fournis par une source.

## Adaptateur Neon vers observations KTE

`neon_event_adapter.py` expose `read_neon_raw_events(connection, run_ids, decision_time)`.
Il effectue une lecture SQL seule sur les identifiants de collecte explicitement
fournis, puis convertit uniquement les enveloppes normalisées et certifiées en
`KnowledgeObservation`. Il ne crée aucune connexion, n'écrit rien dans Neon,
ne certifie aucune source et ne lance aucun entraînement.

Le contrat canonique attendu dans chaque événement source est :

- `competition.id` identique à `kte_raw_events.league_id` ;
- `competition.competition_type = "league"` ; les coupes et amicaux sont refusés ;
- `kte_observations` est une liste d'observations normalisées ;
- chaque observation porte `observation_id`, `scope_type`, `scope_id`,
  `dimension`, `value`, `season_id`, `season_order` et une provenance ;
- la provenance porte `source`, `observed_at`, `available_at`,
  `certified = true`, une `certification_ref` non vide et une
  `definition_version` ;
- la source de la provenance doit correspondre au champ `source` de la ligne
  Neon ; les horodatages doivent être explicites, munis d'un fuseau et
  disponibles avant `decision_time` ;
- les saisons sont limitées à 2023/24, 2024/25, 2025/26 et 2026/27 avec un
  ordre fixe ; 2026/27 reste une mémoire de suivi distincte ;
- les dimensions liées aux cotes sont refusées.

Les événements `synthetic_test` sont rejetés avant toute conversion, même si
leur contenu ressemble à une observation valide. Une valeur booléenne
`certified` seule ne suffit pas : une référence de certification est également
obligatoire et un `certification_validator` indépendant doit être fourni à
l'appel. Sans ce validateur, ou si celui-ci ne confirme pas la référence,
l'événement est rejeté. Le validateur doit consulter le registre ou le rapport
d'audit indépendant ; il ne doit pas simplement faire confiance au texte de la
référence. L'adaptateur ne certifie jamais lui-même une source.

L'adaptateur renvoie séparément les observations acceptées et les événements
rejetés avec leur motif. L'appelant peut ensuite construire un snapshot avec
`build_five_memory_snapshot()` et le persister avec `NeonMemoryStore` au
statut `draft` ou `awaiting_evidence` uniquement. Les événements rejetés ne
sont pas inclus dans le manifeste du snapshot. Aucun snapshot vide ne doit être
persisté pour faire croire qu'une mémoire a été construite.

Les tests couvrent les événements synthétiques joueurs/mercato, l'absence de
certification indépendante, les dates tardives, les sources incohérentes, les
coupes/amicaux, les dimensions de cotes, les doublons et la lecture limitée aux
runs explicitement fournis.


## Premier moteur opérationnel de caractère championnat / clubs

`seasonal_character_engine.py` introduit `build_season_character_memory()`. Contrairement au classificateur Over 2.5, ce moteur n'utilise pas la cible Over/Under : il apprend une mémoire descriptive à partir des résultats de championnat terminés.

Pour la première expérimentation Italie Serie A 2023/24, il construit :

- le profil du championnat : buts, répartition domicile/extérieur, victoires domicile/nuls/victoires extérieur et fréquence des deux équipes qui marquent ;
- les six profils de phase du championnat, sans remplir les phases vides ;
- une mémoire individuelle par club : bilan, attaque, défense, régularité, matchs à domicile et à l'extérieur ;
- les profils de chaque club dans chacune des six phases ;
- une trajectoire chronologique cumulative par club, conservée comme observation rétrospective et non comme feature pré-match.

Le script `scripts/build_italy_2023_24_season_character_memory.py` produit un JSON de mémoire et un rapport de couverture. Le workflow `.github/workflows/kte-italy-season-character-memory.yml` exécute les tests, construit les artefacts et les conserve comme artefacts GitHub Actions. Aucune écriture Neon ni aucun déploiement n'est réalisé.

Cette première mémoire ne prétend pas apprendre ce que les données ne contiennent pas : mercato, identité et contribution individuelle des joueurs, changements d'entraîneur et faits tactiques sont explicitement marqués comme indisponibles dans cet input. Les comparaisons 2024/25 et 2025/26 attendent des matrices structurées correspondantes. Une seule saison ne suffit pas à qualifier une évolution de durable.

Le statut `EXPERIMENTAL_DESCRIPTIVE_MEMORY_NOT_CERTIFIED` rappelle que l'usage expérimental autorisé des données existantes n'est pas une certification indépendante des horodatages H-3. Aucun classificateur Over 2.5 n'est entraîné par ce moteur et aucune prédiction n'est activée.

### Séparation stricte du classificateur Over 2.5

Le fichier `scripts/train_italy_2023_24_experimental.py` et son workflow historique entraînent un classificateur binaire Over 2.5. Ils ne constituent pas le moteur central de connaissance KTE et leur exécution ne doit jamais être présentée comme l'apprentissage du caractère d'un championnat ou d'un club. Le moteur central est `seasonal_character_engine.py` et ses mémoires descriptives ; la cible Over 2.5 pourra être raccordée ultérieurement comme consommateur de ces connaissances, dans un pipeline distinct.
