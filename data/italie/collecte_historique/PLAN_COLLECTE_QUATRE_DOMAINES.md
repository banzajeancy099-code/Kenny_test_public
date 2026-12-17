# Plan de collecte historique — quatre domaines Serie A

Date de création : 2026-12-17  
Périmètre initial : Italy / Serie A, saisons 2023/24, 2024/25 et 2025/26.  
Branche de travail : `collection/italy-historical-availability-2023-2026`.

## Objectif

Compléter les quatre familles qui ne sont pas actuellement certifiées :
1. compositions officielles structurées ;
2. blessures, suspensions et autres indisponibilités historiques ;
3. chronologie des entraîneurs par club ;
4. dates effectives d'affiliation des joueurs aux clubs.

La collecte doit d'abord réutiliser les archives déjà présentes dans les dépôts et artefacts GitHub. Toute nouvelle source doit être identifiée et évaluée avant téléchargement massif.

## Règles non négociables

- Ne jamais modifier les archives brutes existantes ; toute normalisation est dérivée, versionnée et traçable.
- Conserver les valeurs nulles et distinguer `VALUE`, `NULL_EXPLICIT`, `KEY_ABSENT`, `INVALID`, `NOT_APPLICABLE`, `NOT_CHECKED`.
- Conserver URL/source, dépôt, artefact, workflow, chemin interne, hash SHA-256, date de collecte et horodatage de publication/disponibilité lorsqu'ils existent.
- Ne jamais inventer une date ni déduire une blessure d'une absence dans une composition.
- Séparer date d'annonce, date d'enregistrement fédéral, date effective d'affiliation et date de snapshot.
- Une date de collecte ou un champ déclaratif `temporal_cutoff` n'est pas une preuve de disponibilité historique.
- Pour toute utilisation pré-match, exiger une preuve indépendante : `source_available_at_utc <= target_fixture_kickoff_utc - 3 hours`. Sans cette preuve, classer `NOT_CERTIFIED_H3`.
- Ne pas intégrer de cotes, H2H, amicaux, coupes, montants de transfert, salaires, valeurs marchandes ou données financières.
- Les données post-match et rétrospectives ne deviennent pas des prédicteurs pré-match.
- Aucun entraînement KTE, aucune écriture Neon, aucun déploiement et aucune promotion en production dans ce chantier.

## Domaine A — Compositions officielles structurées

### Unité
Une ligne par match, équipe, joueur et rôle dans la feuille de match.

### Champs requis
`match_id`, `season`, `competition`, `club_id`, `player_id`, `player_name_raw`, `status` (starter/substitute/not_selected si explicitement publié), `formation`, `position`, `captain`, `shirt_number`, `announced_at_utc`, `source_available_at_utc`, `source_url`, `source_document_id`, `source_hash_sha256`, `observed_at_utc`, `validation_status`.

### Preuves acceptées
Feuille de match officielle de ligue/fédération ou publication officielle du club, avec correspondance non ambiguë au match. Une composition `confirmed` sans première date de publication est conservée mais non certifiée H-3.

## Domaine B — Blessures, suspensions et indisponibilités

### Unité
Une ligne par joueur, club, intervalle d'indisponibilité et motif publié.

### Champs requis
`player_id`, `club_id`, `season`, `absence_type` (injury/suspension/illness/other/unknown), `body_area` (si publié), `status` (out/doubtful/available/returning), `valid_from_utc`, `valid_to_utc`, `announced_at_utc`, `source_available_at_utc`, `source_url`, `source_hash_sha256`, `observed_at_utc`, `confidence`, `validation_status`.

### Règles
Distinguer blessure confirmée, doute, suspension disciplinaire et simple non-sélection. Ne pas inférer un diagnostic, une durée ou un motif à partir des minutes, d'une absence de composition ou d'une rumeur. Conserver les contradictions entre sources.

## Domaine C — Chronologie historique des entraîneurs

### Unité
Une ligne par période d'exercice d'un entraîneur dans un club.

### Champs requis
`club_id`, `coach_id`, `coach_name_raw`, `role`, `tenure_start_date`, `tenure_end_date`, `appointment_announced_at_utc`, `departure_announced_at_utc`, `source_url_start`, `source_url_end`, `source_hash_start`, `source_hash_end`, `observed_at_utc`, `validation_status`.

### Règles
Les dates d'annonce ne sont pas automatiquement les dates de prise de fonction ou de fin de contrat. Enregistrer séparément intérim, entraîneur principal et adjoint. Contrôler les chevauchements, intérims et changements pendant une saison. Les identifiants d'entraîneur dans les métadonnées de match sont des indices, pas une chronologie complète.

## Domaine D — Dates effectives d'affiliation des joueurs

### Unité
Une ligne par événement d'affiliation joueur-club.

### Champs requis
`player_id`, `club_id`, `season`, `event_type` (join/leave/loan_start/loan_end/registration/renewal), `announcement_date`, `registration_date`, `effective_from_date`, `effective_to_date`, `date_semantics`, `source_url`, `source_document_id`, `source_hash_sha256`, `observed_at_utc`, `corroboration_count`, `validation_status`.

### Règles
Ne pas convertir `joined`, la date d'un article, une date FIGC de mandat d'agent ou un snapshot d'effectif en date effective sans preuve explicite. Privilégier les documents d'enregistrement officiels et annonces de club recoupées. Garder les dates candidates et certifiées dans des colonnes/statuts séparés.

## Schéma commun de preuve

Chaque observation doit porter :
- `source_name`, `source_type`, `source_url`, `source_repository`, `source_artifact_id`, `source_workflow_run_id`, `source_archive_path`, `source_member_sha256` ;
- `published_at_utc`, `source_available_at_utc`, `observed_at_utc` ;
- `target_fixture_id`, `target_fixture_kickoff_utc`, `h3_cutoff_utc`, `h3_evidence_reference` lorsque la donnée est liée à un match ;
- `data_state`, `validation_status`, `review_notes`.

Statuts minimaux : `DISCOVERED`, `DOWNLOADED`, `PARSED`, `IDENTITY_MATCHED`, `SEMANTICS_VERIFIED`, `CORROBORATED`, `H3_CERTIFIED`, `REJECTED`, `NOT_CERTIFIED`.

## Ordre d'exécution

1. Inventorier les artefacts et fichiers existants dans les deux dépôts Kenny et les runs associés ; calculer les manques réels par saison, club, match et joueur.
2. Rechercher les documents officiels de la Lega Serie A, FIGC et des clubs ; enregistrer les URL candidates sans les présenter comme des preuves tant que leur contenu n'est pas inspecté.
3. Télécharger les seules sources publiques accessibles et autorisées ; conserver les réponses originales et leurs hashes.
4. Parser chaque domaine séparément et produire des registres bruts/dérivés avec les états de données.
5. Rapprocher identifiants joueurs, clubs, matchs et entraîneurs ; isoler les correspondances ambiguës.
6. Auditer les dates et la preuve H-3 indépendamment.
7. Publier un rapport de couverture par saison et domaine : présents, explicites nuls, clés absentes, invalides, non applicables, non vérifiés, corroborés et H-3 certifiés.

## Livrables attendus

- `compositions_officielles_raw.jsonl` et `compositions_officielles.csv`
- `indisponibilites_raw.jsonl` et `indisponibilites_historiques.csv`
- `chronologie_entraineurs_raw.jsonl` et `chronologie_entraineurs.csv`
- `affiliations_joueurs_raw.jsonl` et `affiliations_effectives.csv`
- `source_manifest.csv`, `coverage_by_season.csv`, `h3_evidence_register.csv`, `collection_errors.csv`
- `RAPPORT_COUVERTURE_QUATRE_DOMAINES.md`

## État initial

Ce commit crée le protocole et les schémas cibles ; il ne prétend pas que de nouvelles données ont déjà été collectées. Les archives historiques existantes restent les seules données actuellement disponibles. Les quotas API signalés comme épuisés ne doivent pas être sollicités. Toute source payante, authentifiée ou nécessitant une clé non disponible doit être signalée avant usage.
