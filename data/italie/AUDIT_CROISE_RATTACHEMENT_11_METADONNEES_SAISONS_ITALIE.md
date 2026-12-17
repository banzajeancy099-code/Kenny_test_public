# Audit croisé — rattachement saisonnier des 11 métadonnées Italie

## Objet et méthode

Audit en lecture seule des 11 enregistrements restés sans saison unique dans le lot initial de 334. Les six artefacts GitHub sources ont été téléchargés et leurs fichiers internes examinés. Le contrôle a croisé les contenus avec les archives saisonnières déjà présentes, leurs chemins, leurs champs `season_label`, `season_year`, `season_id`, les inventaires de matchs et les rapports de couverture.

Aucune nouvelle collecte fournisseur n'a été lancée. Aucun appel Bzzoiro ou DataFC, aucune écriture Neon, aucun entraînement et aucun déploiement.

## Conclusion

Les 11 lignes ne doivent pas toutes recevoir une saison unique. L'audit améliore néanmoins leur rattachement documentaire :

- 5 métadonnées multi-saisons ont un périmètre saisonnier explicite et peuvent être reliées aux nœuds de saison concernés comme **documents de synthèse**.
- 6 métadonnées DataFC restent au niveau du championnat / de la tentative de découverte. Elles ne peuvent être rattachées à aucune saison récupérée, car le fournisseur a renvoyé HTTP 403 et aucun identifiant de saison ni jeu de données n'a été obtenu.
- Les documents multi-saisons ne sont pas dupliqués en nouvelles observations. Ils conservent une seule identité source et une relation vers plusieurs saisons.
- Un rattachement documentaire à une saison ne signifie ni que chaque ligne du document est une observation de match, ni que les données sont admissibles comme prédicteurs H-3.

## Vérifications sources

### 1. Journal de collecte historique — artifact 17029916498

Le rapport interne `collection_report.json` donne le championnat `italy_serie_a`, `league_id=4`, et trois saisons :

| Saison | season_id | Matchs / événements annoncés et archivés | Dossier |
|---|---:|---:|---|
| 2023/24 | 356 | 380 | `2023_24/` |
| 2024/25 | 357 | 380 | `2024_25/` |
| 2025/26 | 358 | 380 | `2025_26/` |

Le ZIP contient 3 440 fichiers, dont 1 140 fichiers événement JSON répartis exactement à 380 par dossier saison. Les payloads contrôlés portent les mêmes `league_id`, `season_id` et `season_label` que le rapport. Le journal `italy_historical_collection.log` est donc un journal multi-saisons couvrant les trois saisons, et non une observation autonome à assigner à une seule saison.

**Rattachement recommandé :** une entrée documentaire unique, `season_scope=[2023/24, 2024/25, 2025/26]`, liée aux trois dossiers saisonniers. Pour toute donnée sportive, utiliser les fichiers événement sous-jacents et leur propre saison, pas le journal.

Limite : la collecte est déclarée expérimentale et terminée avec erreurs. Les statistiques événementielles sont post-match ; ce rapport ne prouve aucune disponibilité H-3.

### 2. Journal de récupération équipe-joueur — artifact 17039559991

L'archive contient 43 fichiers. Les 40 fichiers d'équipe sont répartis ainsi :

| Saison | season_id | Fichiers d'équipe | Clubs |
|---|---:|---:|---:|
| 2024/25 | 357 | 20 | 20 |
| 2025/26 | 358 | 20 | 20 |

Les chemins des fichiers et leurs payloads concordent sur la saison. Le rapport de récupération confirme `league_id=4`, les libellés et les identifiants saisonniers. Le statut est `COLLECTED_EXPLORATORY_NOT_CERTIFIED`; les agrégats sont rétrospectifs.

**Rattachement recommandé :** une entrée documentaire unique avec `season_scope=[2024/25, 2025/26]`, reliée aux 20 fichiers équipe de chacune de ces deux saisons. Ne pas la relier à 2023/24 : aucun fichier de cette saison n'est présent dans cet artefact.

Limite : ces agrégats équipe-joueur ne sont pas des journaux joueur-match et ne prouvent pas l'impact causal d'un transfert ni une disponibilité avant un match.

### 3. Rapport d'audit typé — artifact 17045287054

Le rapport et les inventaires internes indiquent :

| Saison | Matchs uniques | Observations équipe-match | Clés statistiques distinctes |
|---|---:|---:|---:|
| 2023/24 | 380 | 760 | 67 |
| 2024/25 | 380 | 760 | 69 |
| 2025/26 | 380 | 760 | 73 |

Les fichiers `match_inventory.csv`, `team_match_field_inventory.csv` et `typed_metric_coverage.csv` contiennent des inventaires détaillés par saison. Le rapport peut donc être relié aux trois saisons comme synthèse, tandis que les lignes d'inventaire doivent conserver leur propre saison et leur clé match/équipe/métrique.

**Rattachement recommandé :** une entrée de rapport avec les trois relations saisonnières ; les lignes d'inventaire sont rattachées individuellement selon leur colonne saison, sans dupliquer le rapport.

Limite d'intégrité : pour 2025/26, `xg.estimated` et `xg.actual` ne couvrent que 759 observations sur 760 ; les contrôles échouent. L'intégrité globale n'est pas validée. Le rapport n'a effectué aucun appel API et ne certifie pas H-3.

### 4–5. Audit Football Charts et son journal — artifact 17049769296

Le JSON de contrôle décrit 1 140 résultats, exactement 380 dans chacune des saisons 2023/24, 2024/25 et 2025/26. Le champ `season_counts` permet donc un rattachement au niveau **agrégat de saison**.

Cependant, les 1 140 lignes ont un identifiant de match absent ; le rapport ne détecte pas de mi-temps, de temps de but, de statistiques détaillées ou de date de publication. Les clés de rapprochement stables nécessaires à une jointure match par match manquent. Le fichier journal est une seconde représentation du même audit, pas une seconde collecte indépendante.

**Rattachement recommandé :** une entrée de rapport unique liée aux trois saisons au niveau agrégat seulement. Conserver le journal comme pièce jointe / trace du même audit, sans le compter comme nouvelle source ni tenter une jointure match par match.

### 6–11. Six fichiers DataFC — artifacts 17045228366 et 17046341561

Chaque artefact contient les mêmes trois types de fichiers : `pilot_report.json`, `search_results.json`, `search_signature.json`. Ils proviennent du même pilote / run 49897710313. Les deux artefacts sont des copies de traces du pilote, pas deux collectes saisonnières indépendantes.

Les rapports indiquent le périmètre déclaré « Italy / Serie A / tournament discovery and season listing ». L'appel de recherche Serie A a échoué avec HTTP 403. Le second rapport indique explicitement `provider_access_blocked` et une requête réseau effectuée. Aucune réponse de recherche valide, aucun `tournament_id`, aucun `season_id` et aucun fichier de saison n'ont été récupérés. Les signatures décrivent les fonctions disponibles ; elles ne sont pas la preuve que ces fonctions ont livré des données.

**Rattachement recommandé :** rattacher les six fichiers à une seule entrée de registre de découverte au niveau championnat, avec `season_status=NOT_RETRIEVED` et `season_scope=[]`. Ne pas les attacher aux saisons 2023/24, 2024/25 ou 2025/26. Les saisons étaient un objectif de recherche, pas un résultat acquis.

## Schéma de rattachement à retenir

Pour éviter de forcer une saison unique dans le champ `season` :

- `season` : valeur unique uniquement pour une observation appartenant réellement à une saison.
- `season_scope` : liste de saisons pour un rapport ou journal couvrant plusieurs saisons.
- `season_status` : `SINGLE_SEASON`, `MULTI_SEASON` ou `NOT_RETRIEVED`.
- `attachment_level` : `MATCH`, `TEAM_SEASON`, `SEASON_SUMMARY` ou `COMPETITION_DISCOVERY`.
- `source_artifact_id`, `source_workflow_run_id`, `source_archive_path` : provenance immuable.
- `duplicate_of` : référence logique quand deux artefacts sont des copies du même pilote ou du même audit.

Le rattachement des documents multi-saisons doit être relationnel : un document source, plusieurs liens saisonniers. Il ne faut pas créer plusieurs copies de l'enregistrement source.

## Décision finale pour les 11 lignes

| Groupe | Nombre | Rattachement |
|---|---:|---|
| Journal de collecte historique | 1 | 2023/24, 2024/25, 2025/26 — synthèse multi-saisons |
| Journal de récupération équipe-joueur | 1 | 2024/25, 2025/26 — synthèse multi-saisons |
| Rapport typé | 1 | 2023/24, 2024/25, 2025/26 — synthèse ; inventaires détaillés par saison |
| Rapport Football Charts | 1 | 2023/24, 2024/25, 2025/26 — agrégat uniquement, pas de jointure match |
| Journal Football Charts | 1 | Pièce jointe du même audit, même périmètre ; pas une source indépendante |
| Métadonnées DataFC | 6 | Championnat uniquement ; aucune saison récupérée |

**Bilan :** les 5 documents multi-saisons sont désormais reliables aux saisons qu'ils couvrent, mais ne doivent pas être convertis en observations saisonnières dupliquées. Les 6 fichiers DataFC restent sans saison attribuable. Les 11/11 sont examinés et leur mode d'attache est défini.

## Sécurité et certification

Cet audit ne change pas le statut H-3 : **0 variable certifiée H-3**. Il ne modifie aucun payload brut et ne rend aucune donnée admissible à l'entraînement. Aucun entraînement KTE, aucune écriture Neon, aucun déploiement et aucun nouvel appel Bzzoiro ou DataFC n'ont été effectués. Les cotes, H2H, amicaux, coupes et valeurs financières de mercato restent exclus.
