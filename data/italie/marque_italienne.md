# Marque italienne — registre maître des données Serie A

> Dossier de conservation et de suivi des données italiennes de Kenny Football / KTE.
> Périmètre : Serie A, saisons historiques 2023/24, 2024/25 et 2025/26.
> Saison 2026/27 : suivi en direct séparé, jamais mélangé à l'historique d'entraînement.

## 1. Règles de conservation

- Conserver les enregistrements sources et leur provenance ; ne pas fusionner ni supprimer automatiquement les doublons.
- Garder les valeurs manquantes à `null` ; ne pas inventer, imputer ou déduire une valeur sans règle approuvée.
- Exclure les cotes, bookmakers, H2H, matchs amicaux et données de coupe du périmètre Serie A.
- Exclure les frais de transfert, valeurs marchandes, dépenses, recettes et soldes financiers.
- Séparer strictement les observations pré-match, post-match et les agrégats rétrospectifs.
- Une donnée n'est admissible comme prédicteur historique que si sa disponibilité avant le coup d'envoi est prouvée indépendamment à H-3 :
  `source_available_at_utc <= target_fixture_kickoff_utc - 3 hours`.
- Une date de collecte, un horodatage d'archive ou une simple assertion `temporal_cutoff` ne constitue pas une preuve H-3.
- Aucun entraînement KTE, aucune écriture Neon et aucun déploiement ne sont autorisés par ce dossier.

## 2. Archive source consolidée

- Dépôt source : `banzajeancy099-code/Kenny_test_public`
- Workflow de consolidation : [Build H-3 pending data queue](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50011002561)
- Artefact GitHub : [kte-h3-pending-data-queue](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50011002561/artifacts/17094639327)
- Artefact ID : `17094639327`
- SHA-256 du ZIP publié : `934345fd8f4c0ef054156e10ffcf4debff5d50515b0d2ba90745933bb07aa50`
- Taille publiée : 38 292 745 octets.
- L'archive contient la file consolidée multi-championnats. Le registre Italie doit être filtré par le champ supérieur `league = "Italy"`, et non par une simple occurrence du mot « Italy » dans un rapport multi-ligues.
- Inventaire de la file : 207 197 enregistrements de données annoncés par le workflow ; le manifeste JSONL est un enregistrement de contrôle supplémentaire lors de l'inspection locale.

**Important :** ce fichier est le registre maître et le point d'entrée documentaire. Il ne prétend pas remplacer l'archive brute consolidée ni contenir à lui seul les 164 066 enregistrements italiens. L'archive source doit rester conservée comme artefact brut jusqu'à la création et la vérification d'une extraction italienne dédiée.

## 3. Extraction italienne autonome créée

- Archive dédiée : `marque_italienne_archive.zip`, conservée dans la Bibliothèque ChatGPT sous `/Kenny Football/marque_italienne_archive.zip`.
- Contenu : `marque_italienne_records.jsonl.gz`, `marque_italienne_manifest.json` et `README_marque_italienne.txt`.
- Filtre exact : champ supérieur `league == "Italy"`.
- Enregistrements extraits : **164 066**.
- SHA-256 du JSONL décompressé : `86c4603c814e1d0ec35e0e0504d54d3086fec1086011196fbf0145b87f405451`.
- Types : 160 202 audits dérivés, 2 351 observations post-match, 1 140 enregistrements de matchs, 210 enregistrements d'archives sources, 63 observations de transfert, 60 instantanés d'effectifs, 40 agrégats rétrospectifs.
- Saisons présentes dans le champ `season` : 1 156 lignes 2023/24, 1 190 lignes 2024/25, 1 197 lignes 2025/26 ; **160 523 lignes n'ont pas de saison renseignée**.
- Identifiants de ligue : 3 535 lignes avec `league_id=4`, 3 lignes avec `league_id=IT1`, 160 528 sans identifiant.
- Certification H-3 : **0**.

L'extraction conserve les lignes sans déduplication, sans imputation et sans modification de leur payload. Elle ne remplace pas l'artefact multi-ligues d'origine.

## 4. Périmètre Italie constaté

- Enregistrements portant explicitement `league = "Italy"` dans l'archive inspectée : **164 066**.
- Matchs Serie A recensés : **1 140**.
- Saison 2023/24 : **380 matchs**.
- Saison 2024/25 : **380 matchs**.
- Saison 2025/26 : **380 matchs**.

Les volumes de matchs décrivent la couverture de l'inventaire, pas la certification des variables pré-match.

## 5. Résultats de l'audit initial à revalider par extraction dédiée

### 4.1 Statistiques collectives

L'audit initial a rapporté 21 094 clés absentes au total sur les trois saisons :

| État | 2023/24 | 2024/25 | 2025/26 |
|---|---:|---:|---:|
| Valeurs numériques | 40 930 | 45 942 | 46 695 |
| Clés absentes | 9 182 | 4 610 | 7 302 |
| Valeurs explicitement nulles | 46 | 36 | 52 |
| Valeurs booléennes | 760 | 760 | 759 |
| Valeurs textuelles | 2 | 1 092 | 672 |
| État non renseigné | 447 | 449 | 453 |

Les métriques signalées comme fréquemment absentes comprennent notamment les distances parcourues, les sprints, les arrêts sur penalty et les erreurs menant à un but ou à un tir. Le dictionnaire des métriques varie entre saisons ; aucune équivalence ne doit être supposée sans audit de schéma.

### 4.2 Matchs et métadonnées

L'audit initial indique que les scores finaux, scores à la mi-temps et dates de match sont présents pour les 1 140 matchs. Les champs entraîneur, arbitre et stade sont moins complets, surtout en 2023/24.

Anomalie signalée : `event_list_item.id` ne correspondrait pas au match détaillé dans 1 137 cas sur 1 140. L'identifiant du détail d'événement doit être privilégié provisoirement, puis chaque relation doit être vérifiée sur les sources.

Les compositions officielles ne sont pas considérées comme structurées et certifiées dans les enregistrements inspectés.

### 4.3 Statistiques individuelles

L'audit initial rapporte 53 177 lignes de statistiques individuelles :

| Saison | Lignes | Joueurs distincts signalés | Lignes à 0 minute |
|---|---:|---:|---:|
| 2023/24 | 17 698 | 753 | 5 788 |
| 2024/25 | 17 704 | 765 | 5 817 |
| 2025/26 | 17 775 | 772 | 5 855 |

Valeurs manquantes signalées :
- `rating` : 18 070 ;
- `xG` individuel : 35 627 ;
- `xA` individuel : 18 154 ;
- `bsd_rating` : 19 156.

Une ligne à zéro minute peut représenter un joueur non entré en jeu ; elle ne doit pas être automatiquement assimilée à une absence de donnée. Les statistiques d'un match sont post-match et ne peuvent pas servir à prédire ce même match.

### 4.4 Mercato et effectifs

L'audit initial rapporte 60 instantanés d'effectifs Transfermarkt (20 par saison), ainsi que des observations de transferts Transfermarkt et Bzzoiro. Les dates `joined` ne prouvent pas la date de publication ou la disponibilité de l'information. Les identités, clubs, dates effectives et mouvements doivent être recoupés.

Les montants et valeurs marchandes sont exclus. Aucun impact de recrutement ne doit être inféré à partir du seul historique de transfert : il faut mesurer les performances observées après l'arrivée.

## 6. Certification temporelle H-3

Statut initial : **aucune donnée de l'inventaire inspecté n'est certifiée H-3**.

Les champs de preuve attendus sont :
- `source_published_at_utc`
- `source_available_at_utc`
- `source_observed_at_utc`
- `source_collected_at_utc`
- `target_fixture_event_id`
- `target_fixture_kickoff_utc`
- `h3_cutoff_utc`
- `h3_evidence_reference`

Le statut `NOT_CERTIFIED` doit rester le défaut tant que la preuve indépendante n'a pas été contrôlée. Les statistiques post-match, agrégats rétrospectifs et observations sans correspondance fiable ne deviennent pas des prédicteurs par simple présence dans l'archive.

## 7. Registres à compléter

Créer et maintenir des sous-registres distincts, sans écraser les sources :
1. Matchs : un enregistrement par match, identifiants source, journée, date, équipes, score et statut de validation.
2. Statistiques d'équipe : une ligne par match, équipe, métrique et source ; valeur brute, unité, état et provenance.
3. Joueurs : une ligne par match et joueur ; minutes, titularisation/remplacement, statistiques et source.
4. Compositions/absences : joueurs disponibles, titulaires, remplaçants, blessés/suspendus, avec preuve de publication.
5. Mercato : joueur, club de départ, club d'arrivée, date effective, date d'annonce/publication, source et niveau de confiance.
6. H-3 : cible match, coup d'envoi UTC, cutoff UTC, horodatage de disponibilité et référence de preuve.
7. Anomalies : identifiants incohérents, doublons, valeurs nulles, unités, métriques non comparables et corrections proposées.

Pour chaque ligne, conserver au minimum : `source_repository`, `source_artifact_id`, `source_workflow_run_id`, `source_archive_path`, `source_member_sha256`, identifiants de match/joueur/équipe lorsqu'ils existent, saison, valeur brute et état de validation.

## 8. Prochaines opérations autorisées

- Extraire les enregistrements Italie de l'archive consolidée sans toucher aux sources originales.
- Vérifier les décomptes par saison, type d'enregistrement, source et championnat.
- Construire les registres match par match et métrique par métrique.
- Produire un rapport de complétude et un rapport de preuves H-3.
- Corriger les anomalies uniquement dans des fichiers dérivés versionnés, en conservant les originaux.

## 9. Opérations interdites sans autorisation explicite

- Entraîner ou réentraîner KTE.
- Écrire dans Neon ou modifier les données de production.
- Déployer, fusionner une PR ou modifier le modèle actif.
- Appeler Bzzoiro (quota signalé comme épuisé).
- Ajouter des cotes, du H2H, des amicaux, des données de coupe ou des valeurs financières de mercato.

---
Dernière mise à jour documentaire : 2026-12-17.
État : dossier initial créé ; extraction italienne dédiée et registres détaillés restent à produire et à vérifier.


Extraction autonome vérifiée le 2026-12-17. La copie complète est conservée dans la Bibliothèque ChatGPT ; le manifeste et le fichier JSONL compressé sont inclus dans l'archive ZIP.


## 10. Registres segmentés

- Archive : `marque_italienne_registres_par_saison.zip`, conservée dans la Bibliothèque ChatGPT sous `/Kenny Football/marque_italienne_registres_par_saison.zip`.
- Rapport : [SEGMENTATION_REGISTRES_ITALIE.md](SEGMENTATION_REGISTRES_ITALIE.md).
- 164 066 lignes partitionnées en 21 fichiers JSONL.GZ ; le total des lignes après segmentation correspond exactement au total source.
- Répartition du champ saison : 1 156 (2023/24), 1 190 (2024/25), 1 197 (2025/26), 160 523 sans saison explicite.
- Les lignes sans saison sont conservées dans `season_unknown/` ; aucune saison n'a été inférée.
- Les partitions sont classées par `record_type` : matchs, observations post-match, audits dérivés, archives sources, transferts, effectifs et agrégats rétrospectifs.
- ZIP et tous les flux GZIP vérifiés ; 164 066 lignes relues au total.
- Aucune ligne H-3 certifiée ; cette opération est une segmentation de la file d'audit existante, pas une nouvelle collecte de sources.


## 11. Récupération des saisons et relations match/équipe (GitHub)

- Rapport de contrôle : [RECUPERATION_SAISONS_MATCHS_EQUIPES.md](RECUPERATION_SAISONS_MATCHS_EQUIPES.md).
- Artefact source GitHub vérifié : `17045287054`, workflow `49896488398`.
- Le SHA-256 du fichier source `team_match_field_inventory.csv` a été recalculé après téléchargement et correspond au SHA enregistré dans la file consolidée.
- Parmi les 160 194 audits dérivés sans saison supérieure, **160 189 portent une saison structurée dans `payload.season`** : 158 840 lignes d'inventaire métrique match/équipe, 1 140 lignes d'inventaire match et 209 lignes de couverture métrique.
- Répartition des 160 189 lignes : 51 367 en 2023/24, 52 889 en 2024/25 et 55 933 en 2025/26.
- Contrôles : 1 140 matchs, 380 par saison ; exactement deux équipes par match ; chaque ligne métrique correspond à un match de l'inventaire ; aucune clé composite dupliquée sur saison/match/équipe/métrique.
- **334 enregistrements restent non classés** : 5 audits dérivés sans saison structurée, 208 archives sources, 60 instantanés d'effectifs, 60 observations de transfert et 1 journal post-match.
- Aucune saison n'a été inférée à partir d'un nom de fichier, d'un chemin ou d'un simple nombre d'année. Les originaux n'ont pas été réécrits ; la récupération est documentée dans le rapport. L'index ligne-par-ligne reste à générer comme artefact dérivé.
- Cette récupération d'identifiants ne certifie aucune variable H-3 : **0 donnée H-3 certifiée**. Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro et aucun déploiement.

## 12. Audit complémentaire des 334 enregistrements sans saison

Le contrôle du champ supérieur `season` vide a identifié 334 enregistrements. La lecture des payloads permet de retrouver une saison explicite pour 183 d'entre eux : 60 snapshots d'effectifs, 60 observations de transferts et 63 archives sources (60 fiches de club et 3 fiches de compétition). Les 151 autres restent sans saison attribuée : 145 archives sources, 5 rapports/journaux d'audit et 1 journal de récupération post-match.

Rapport détaillé : [AUDIT_334_ENREGISTREMENTS_SANS_SAISON.md](AUDIT_334_ENREGISTREMENTS_SANS_SAISON.md).

Cette récupération est une classification de provenance uniquement. Elle ne certifie pas la disponibilité H-3. Le total de données certifiées H-3 reste à 0. Aucun entraînement, écriture Neon, appel Bzzoiro ou déploiement n'a été effectué.
