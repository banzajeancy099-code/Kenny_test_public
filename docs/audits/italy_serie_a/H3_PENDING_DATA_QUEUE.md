# Registre central — données en attente de validation temporelle H-3

## Objet
Ce registre rassemble les archives GitHub Actions de la Serie A italienne pour les saisons 2023/24, 2024/25 et 2025/26 dans une file d'attente machine-readable. Il conserve les enregistrements d'origine et ajoute les champs nécessaires à la preuve de disponibilité avant le coup d'envoi.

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


## Mise à jour de périmètre — audit GitHub du 2026-12-17

L'audit étendu est publié ici :
`docs/audits/H3_GITHUB_DISCOVERY_AUDIT_2026-12-17.md`.

Il a retrouvé des artifacts supplémentaires dans le dépôt source privé `Kenny_football_v4` : recensement Bzzoiro de 4 649 événements, 154 champs de statistiques, ressources joueurs/compositions, lots historiques Grèce/Italie/Japon/Turquie, archives Transfermarkt, ainsi que des preuves OpenFootball et des audits Football Charts.

**Blocage : ne pas lancer le workflow actuel.** Le générateur présent ne lit que cinq artifacts du dépôt public ; il n'intègre pas les artifacts privés ni les ZIP imbriqués. Il doit d'abord être étendu pour lire le dépôt source via `KENNY_SOURCE_REPO_TOKEN`, conserver la provenance, déplier les tableaux JSON, exclure H2H/cotes et les champs financiers, puis séparer les observations post-match des candidates pré-match.

Le recensement de disponibilité Bzzoiro n'est pas une preuve H-3. Les statistiques de match sont post-match ; elles ne peuvent devenir des variables historiques que pour des matchs ultérieurs et après preuve de disponibilité au plus tard à H-3. Les datasets préparés 73 colonnes contiennent des colonnes H2H et une chaîne `temporal_cutoff` déclarative : ils ne doivent pas être réutilisés tels quels.

Aucun run de compilation n'a été lancé pendant l'audit. Aucune API, Neon, entraînement ou déploiement n'a été utilisé.
