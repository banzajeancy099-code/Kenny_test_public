# Marque italienne — segmentation des registres

Date : 2026-12-17

## Résultat

L'extraction dédiée `marque_italienne_archive.zip` a été partitionnée en fichiers JSONL compressés par `season` explicite et `record_type`. Aucun enregistrement n'a été supprimé, dédupliqué, imputé ou affecté à une saison par inférence.

- Total source : **164 066 enregistrements**.
- Total après segmentation : **164 066 lignes**.
- Partitions : **21 fichiers JSONL.GZ**.
- Vérification ZIP : réussie.
- Vérification des flux GZIP et comptage des lignes : 164 066, égal au total du manifeste.

Archive complète : `marque_italienne_registres_par_saison.zip`, conservée dans la Bibliothèque ChatGPT à `/Kenny Football/marque_italienne_registres_par_saison.zip`.

## Répartition par saison explicite

| Saison supérieure | Enregistrements |
|---|---:|
| 2023/24 | 1 156 |
| 2024/25 | 1 190 |
| 2025/26 | 1 197 |
| Saison absente (`null`) | 160 523 |
| **Total** | **164 066** |

Les lignes dont la saison est absente sont conservées sous `season_unknown/`. Elles ne sont pas réparties artificiellement entre les saisons.

## Répartition par type

| Type | Lignes |
|---|---:|
| DERIVED_AUDIT_RECORD | 160 202 |
| POST_MATCH_OBSERVATION | 2 351 |
| MATCH_SOURCE_RECORD | 1 140 |
| SOURCE_ARCHIVE_RECORD | 210 |
| TRANSFER_OBSERVATION | 63 |
| SQUAD_SNAPSHOT | 60 |
| RETROSPECTIVE_AGGREGATE | 40 |
| **Total** | **164 066** |

## Organisation

- `2023/24/<record_type>.jsonl.gz`
- `2024/25/<record_type>.jsonl.gz`
- `2025/26/<record_type>.jsonl.gz`
- `season_unknown/<record_type>.jsonl.gz`
- `manifest.json` : décomptes, absences de champs et SHA-256 par partition.
- `README.md` : règles de lecture.

## Lacunes structurelles au niveau supérieur

| Champ | Absent sur 164 066 |
|---|---:|
| `source_available_at_utc` | 164 066 |
| `source_published_at_utc` | 164 066 |
| `source_observed_at_utc` | 164 066 |
| `target_fixture_event_id` | 164 066 |
| `target_fixture_kickoff_utc` | 164 066 |
| `h3_evidence_reference` | 164 066 |
| `source_match_id` | 596 |
| `source_player_id` | 160 516 |
| `source_team_id` | 1 510 |

Les champs de preuve H-3 manquent dans tous les enregistrements au niveau supérieur. Cela ne permet aucune certification pré-match.

## Statut H-3

| Statut | Lignes |
|---|---:|
| DERIVED_AUDIT_ONLY | 160 202 |
| POST_MATCH_ONLY | 2 351 |
| PENDING_EVIDENCE | 1 350 |
| REVIEW_REQUIRED | 123 |
| EXCLUDED_RETROSPECTIVE | 40 |

**Lignes certifiées H-3 : 0.**

## Règles

- Ne pas utiliser les observations post-match pour prédire le match correspondant.
- Ne pas traiter les agrégats rétrospectifs comme des observations pré-match.
- Ne pas inférer une saison à partir d'un nom de fichier ou d'un texte du payload.
- Garder les originaux et la provenance.
- Pas de cotes, H2H, amicaux, coupe ou montants financiers de mercato.
- Aucun entraînement KTE, écriture Neon, appel Bzzoiro ou déploiement.

## Avertissement de périmètre

Cette segmentation partitionne les **164 066 enregistrements déjà présents dans la file d'audit Italie**. Elle ne constitue pas une collecte nouvelle ni une reconstitution des données sources absentes. La très grande majorité des lignes n'a pas de saison explicite. Il faut retrouver leurs métadonnées et leurs fichiers sources avant de les affecter à une saison ou à un match.
