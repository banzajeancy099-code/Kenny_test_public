# Registre central — données en attente de validation temporelle H-3

## Objet
Ce registre rassemble les archives GitHub Actions des championnats de Grèce, d'Italie, du Japon et de Turquie pour les saisons 2023/24, 2024/25 et 2025/26 dans une file d'attente machine-readable. Il conserve les enregistrements d'origine et ajoute les champs nécessaires à la preuve de disponibilité avant le coup d'envoi.

## Source canonique et volumes connus
L'archive de récupération finale (artifact `17084998349`) contient les trois saisons. Inventaire relu depuis le dépôt :
- 1 140 fichiers de match (380 par saison).
- 2 290 fichiers de journaux individuels de match.
- 60 fichiers équipe-saison / joueurs-équipe (2 403 lignes joueurs-équipe).
- 9 247 lignes de transferts.
- Les CSV typés sont des sorties d'audit dérivées, pas des sources indépendantes.

Autres artifacts intégrés à la compilation : collection historique `17029916498`, audit de couverture typée `17045287054`, statistiques club-saison `17043851384`, audit ciblé matchday `17086666010`.

## Validation H-3 — règle bloquante
Pour un match cible dont le coup d'envoi est à `target_kickoff_utc`, la donnée n'est admissible que si une preuve fiable établit :
`source_available_at_utc <= target_kickoff_utc - 3 hours`.

Une date de match, une date de transfert, une date de collecte, un timestamp de création GitHub ou un timestamp de récupération ne prouvent pas la disponibilité publique de la donnée. Les champs de preuve absents restent `null`. Aucune donnée ne passe automatiquement en statut certifié.

## Statuts et traitement
- `PENDING_EVIDENCE`: preuve de disponibilité H-3 manquante.
- `EXCLUDED_RETROSPECTIVE`: agrégat saisonnier rétrospectif, non admissible tel quel.
- `DERIVED_AUDIT_ONLY`: CSV/rapport calculé à partir des données sources.
- `REVIEW_REQUIRED`: identité, doublon candidat ou sémantique source à examiner.

Les statistiques d'un match terminé ne peuvent être candidates que pour un match ultérieur, jamais pour prédire le match qui a produit ces statistiques. Les journaux individuels post-match suivent la même règle. Les agrégats de fin de saison restent descriptifs tant qu'une reconstruction historique horodatée n'est pas prouvée. La date d'un transfert ne vaut pas date d'annonce.

## Conservation et exclusions
- Aucune ligne brute supprimée, fusionnée ou dédupliquée.
- Les candidats doublons de transferts restent tous présents.
- Aucun H2H ni aucune cote ne sont inclus dans la file.
- Les valeurs manquantes restent manquantes.
- Aucun rattachement à un match cible n'est inventé : les champs de match cible restent vides jusqu'à preuve d'identité et de temporalité.

## Génération
Lancer manuellement le workflow **Build H-3 pending data queue** depuis GitHub Actions. Il télécharge les artifacts référencés, préserve chaque fichier source comme un enregistrement distinct et publie `kte_italy_h3_pending_queue.jsonl.gz` en artifact GitHub Actions. La file générée est un inventaire de travail, pas une certification de données.

## Limites actuelles
- Aucune preuve H-3 n'est établie par la récupération d'archives.
- xG côté extérieur pour `event_id=1428` reste manquant.
- Les accès DataFC testés ont retourné HTTP 403.
- Les 389 groupes / 411 lignes excédentaires de transferts restent des candidats à vérifier, pas des doublons confirmés.
- Aucun entraînement KTE, écriture Neon ou déploiement n'est autorisé par ce travail.


## Mise à jour — audit étendu et générateur H-3 v2 (2026-12-17)

L'audit étendu des archives est publié dans :
`docs/audits/H3_GITHUB_DISCOVERY_AUDIT_2026-12-17.md`.

Le générateur a été étendu dans `scripts/build_italy_h3_pending_queue.py` et le workflow manuel dans `.github/workflows/build-italy-h3-pending-queue.yml`.

### Périmètre d'ingestion déclaré
- Dépôt public `Kenny_test_public` : 12 artefacts ciblés, incluant les archives de matchs, joueurs, mercato, OpenFootball, Football Charts et les audits ciblés.
- Dépôt privé `Kenny_football_v4` : 13 artefacts ciblés, incluant le recensement Bzzoiro, les audits de statistiques, les datasets préparés des quatre championnats, les archives Transfermarkt et l'audit collectif.
- Le workflow utilise `GITHUB_TOKEN` pour le dépôt public et le secret `KENNY_SOURCE_REPO_TOKEN` pour le dépôt privé. Le secret n'est jamais écrit dans les artefacts ni affiché.

### Garanties du générateur v2
- Décompression récursive des ZIP imbriqués, avec limites de profondeur et de taille décompressée.
- Dépliage des tableaux JSON et des lignes CSV en enregistrements distincts ; aucune fusion ni déduplication automatique.
- Provenance par dépôt, identifiant/nom d'artefact, run, chemin d'archive, chaîne d'archives et empreinte SHA-256 du membre.
- Champs de preuve H-3 initialisés à `null` ; ni `fetched_at`, ni `created_at`, ni la chaîne déclarative `temporal_cutoff` ne sont promus en preuve.
- Classification distincte des observations post-match, agrégats rétrospectifs, transferts à examiner, sorties d'audit et candidates de fixtures.
- Exclusion récursive des clés H2H, cotes/bookmakers et valeurs financières du mercato.
- Le manifeste déclare explicitement qu'aucun entraînement ni écriture Neon n'est effectué.

### Tests et limites
Des tests de régression ont été ajoutés pour les ZIP imbriqués, tableaux JSON, lignes CSV, exclusions récursives et non-promotion des timestamps déclaratifs. Ils n'ont pas encore été exécutés dans GitHub Actions.

**Ne pas lancer le workflow avant revue et exécution contrôlée des tests.** La génération de la file ne certifiera toujours aucune variable H-3 : elle préparera uniquement les enregistrements à examiner. Les identités de match, les dates de publication/availability et les liens aux matchs cibles restent à établir par preuves indépendantes.

Aucun run de compilation n'a été lancé pendant cette modification. Aucune API football, Neon, entraînement ou déploiement n'a été utilisé. Le PR reste non fusionné.

### Vérification des références — 2026-12-17\n\nLe contrôle de l'index public GitHub confirme que les 13 identifiants publics configurés existent et ne sont pas expirés. L'artefact `16784802194` a été reclassé dans le dépôt public ; il ne doit pas être demandé au dépôt privé. Les 12 références privées nécessitent encore une vérification authentifiée au moment du préflight du workflow.\n\n### Complément v2 — rattachement des identifiants explicites
Le générateur extrait désormais, lorsqu'ils existent dans la ligne source, les identifiants explicites de match/événement, joueur, équipe et compétition, ainsi que le championnat lorsqu'il est explicitement identifiable dans le chemin. Ces champs restent `null` si absents ; aucun identifiant n'est reconstruit. Un test de régression couvre cette extraction.
