# Procédure de référence — pipeline KPE vers KTE

## 1. Objet

Ce document décrit la procédure réalisée sur le Genoa (Serie A, saison 2023/24) pour transformer des données individuelles de joueurs en variables collectives historiques utilisables comme candidates dans la matrice d'entraînement du KTE.

La procédure doit servir de modèle reproductible pour les autres clubs. Elle ne signifie pas que toutes les données sont automatiquement certifiées, ni que le KTE est prêt à être réentraîné.

## 2. Périmètre et règles obligatoires

- Club pilote : Genoa, identifiant équipe 59.
- Championnat : Serie A, identifiant 4.
- Saison pilote : 2023/24.
- Saison de championnat : traiter séparément chaque club, chaque championnat et chaque saison.
- Bzzoiro est la source de collecte utilisée pour cette procédure. La provenance Bzzoiro ne suffit pas, à elle seule, à certifier la signification de chaque champ.
- Ne jamais utiliser les cotes, le H2H, les matchs amicaux ou des informations postérieures au coup d'envoi comme variables prédictives.
- Pour chaque match cible, ne retenir que les informations disponibles avant son coup d'envoi. Exclure les statistiques du match cible et toute donnée future.
- Contrôler la chronologie et l'absence de fuite temporelle. Ne pas imposer de marge H-3 comme condition de certification.
- Conserver les valeurs manquantes comme nulles. Ne pas inventer, compléter silencieusement, ni imputer une statistique absente.
- Ne pas calculer une agrégation partielle lorsqu'une valeur manquante rendrait l'agrégat trompeur.
- Séparer clairement les données brutes, les données normalisées, les résultats du moteur KPE et les variables candidates KTE.
- Ne pas écrire dans Neon, ne pas déployer en production et ne pas lancer un nouvel entraînement KTE sans validation et autorisation explicites.

## 3. Étape 1 — Inventorier le club et la saison

1. Identifier les identifiants exacts du club, du championnat et de la saison auprès des sources disponibles.
2. Établir la liste des rencontres du club dans le championnat pour la saison ciblée.
3. Vérifier le nombre de rencontres attendues et rapprocher les identifiants de matchs avec l'archive du championnat.
4. Inventorier l'effectif et les mouvements de mercato : joueurs entrants, sortants, dates et clubs concernés.
5. Conserver le mercato comme une source de rapprochement d'identités et de périodes d'appartenance. Un transfert ne prouve pas à lui seul le niveau ou l'impact d'un joueur.
6. Signaler les identités ambiguës, les changements de club et les éventuels doublons avant la collecte détaillée.

**Contrôles de sortie :**
- identifiants club/championnat/saison documentés ;
- liste des matchs et effectif rapprochés ;
- liste des mouvements de mercato conservée séparément ;
- anomalies d'identité consignées.

## 4. Étape 2 — Collecter les données joueur-match

1. Collecter les statistiques individuelles pour les rencontres de la saison.
2. Conserver une granularité joueur-match : une ligne représente un joueur pour un match donné.
3. Conserver les identifiants de match et de joueur, le club, la saison, la date et les informations de participation.
4. Collecter les champs disponibles, sans supposer qu'ils sont tous renseignés ou comparables :
   - minutes jouées, titularisation et entrée en jeu ;
   - buts et passes décisives ;
   - xG et xA ;
   - tirs, passes et passes réussies ;
   - passes clés et occasions créées ;
   - tacles, duels, interceptions, dégagements, récupérations et pertes ;
   - note/ratings et postes déclarés, si présents.
5. Préserver la réponse source et sa provenance pour permettre un audit ultérieur.
6. Ne pas relancer une collecte coûteuse ou consommatrice de quota sans autorisation.

**Contrôles de sortie :**
- couverture des matchs et des joueurs mesurée ;
- champs absents identifiés ;
- données brutes conservées ;
- source et méthode de collecte traçables.

## 5. Étape 3 — Vérifier la participation et rapprocher l'effectif

Classer les joueurs et leurs lignes selon la participation réelle :

- minutes positives : joueur ayant participé ;
- zéro minute sur une feuille de match : joueur présent dans la feuille mais non entré ;
- zéro minute sur toute la saison : joueur sans participation observée dans l'archive ;
- statut inconnu : ne pas le transformer en zéro minute si l'information est absente.

Comparer les joueurs observés avec l'effectif et le mercato. Le mercato sert à expliquer les arrivées/départs et à vérifier les identités, mais ne remplace pas la preuve de participation sur le terrain.

**Résultat du cas Genoa 2023/24 :**
- 858 lignes joueur-match normalisées ;
- 41 joueurs distincts ;
- 578 lignes avec minutes positives ;
- 280 lignes à zéro minute ;
- 37 joueurs représentés dans les lignes à zéro minute ;
- 7 joueurs à zéro minute sur toute la saison dans l'archive : Faroukou Cissé, Léandre Kuavita, Massimo Coda, Mattia Aramu, Riccardo Arboscello, Simone Calvani et Tommaso Pittino.

Ces nombres sont les résultats de l'archive Genoa auditée et ne sont pas des valeurs attendues pour les autres clubs.

## 6. Étape 4 — Normaliser et auditer les données

Fichier normalisé utilisé pour le cas pilote : `normalized/player_match_metrics_corrected.csv`.

1. Normaliser les noms de champs, types, identifiants et formats.
2. Contrôler les doublons joueur-match.
3. Contrôler les minutes négatives, incohérentes ou hors limites.
4. Vérifier les identités joueur, équipe, match et saison.
5. Examiner les valeurs nulles et les valeurs extrêmes sans les remplacer automatiquement.
6. Traiter les changements de catégorie de poste d'une feuille de match à l'autre : ne pas rejeter automatiquement le joueur. Conserver les postes observés et distinguer poste déclaré, poste spécialisé et rôle tactique lorsqu'une preuve suffisante existe.
7. Ne pas déduire un rôle tactique précis à partir d'un simple code de poste général.
8. Vérifier que les métriques de sources différentes ne sont pas mélangées comme si elles avaient la même définition. En particulier, documenter la source et la définition de xG/xA et des ratings.
9. Produire un rapport d'audit avec les anomalies, les corrections déterministes et les champs non certifiés.

**Résultat du cas Genoa :** archive normalisée de 858 lignes et 68 colonnes. Les valeurs manquantes ont été conservées. Les changements de postes entre feuilles de match ont été traités au lieu de provoquer le rejet automatique des lignes.

## 7. Étape 5 — Exécuter le moteur d'évaluation KPE

Le moteur KPE fournit une évaluation descriptive des joueurs à partir des données disponibles. Ce résultat ne doit pas être présenté comme un modèle supervisé certifié.

Règles de qualité utilisées par le moteur porté dans KTE :

- couverture minimale d'une métrique : 80 % des apparitions éligibles ;
- nombre minimal d'observations : 3 ;
- calcul per90 uniquement lorsque les deux seuils sont atteints ;
- calcul d'un taux d'efficacité uniquement si numérateur et dénominateur sont tous deux suffisamment couverts ;
- conserver séparément les totaux observés et les indicateurs calculables ;
- si les seuils ne sont pas atteints, afficher la métrique comme insuffisamment couverte et laisser l'indicateur dérivé à null ;
- exclure des cohortes de calibration les métriques dont le statut qualité n'est pas `USABLE`.

Pour les comparaisons entre joueurs, utiliser la cohorte la plus étroite qui possède assez de pairs admissibles :

1. rôle tactique dominant ;
2. poste spécialisé dominant ;
3. famille de poste.

Le niveau de comparaison, le nombre de pairs et le percentile doivent être enregistrés. Les rôles inconnus ou non classés ne doivent pas être utilisés comme s'ils formaient une cohorte tactique fiable. La cohorte exige au moins quatre autres joueurs admissibles par défaut.

**Résultat du cas Genoa :** 30 joueurs sur 41 ont obtenu un score expérimental ; 11 n'ont pas été scorés en raison de la couverture ou de l'information de rôle insuffisante. Ces scores restent descriptifs et expérimentaux.

## 8. Étape 6 — Construire l'historique individuel disponible avant chaque match

Script du cas pilote : `scripts/build_kte_genoa_player_bridge_v2.py`.

1. Reprendre les rencontres du club dans l'ordre chronologique.
2. Pour chaque match cible, reconstruire l'historique des joueurs uniquement avec les matchs terminés avant le coup d'envoi du match cible.
3. Ne jamais inclure la performance du joueur dans le match cible.
4. Ne jamais inclure une rencontre future, une statistique corrigée après le match cible si sa disponibilité temporelle n'est pas établie, ou un champ post-match.
5. Construire les snapshots joueur-match et les indicateurs cumulés de saison et de forme récente.
6. Conserver la date de coupure temporelle et les références aux observations qui alimentent chaque snapshot.
7. Comparer les valeurs reconstruites aux colonnes KTE déjà présentes lorsqu'une comparaison sémantiquement équivalente est possible.

Variables historiques possibles selon disponibilité et qualité : minutes, titularisations, entrées en jeu, buts, passes décisives, xG, xA, passes réussies, tacles gagnés, duels gagnés et historique des postes.

**Résultat du cas Genoa :**
- 38 rencontres rapprochées avec les 38 lignes correspondantes du dataset KTE ;
- 1 277 snapshots joueur-match ;
- 41 joueurs distincts ;
- 504 valeurs comparables avec les colonnes KTE existantes ;
- 504 valeurs identiques et aucune divergence observée sur cette comparaison.

Une égalité de valeurs ne certifie pas automatiquement tous les champs : elle valide uniquement les comparaisons effectuées.

## 9. Étape 7 — Agréger les joueurs en variables collectives

Script du cas pilote : `scripts/build_kte_genoa_player_features.py`.

1. Pour chaque match cible, sélectionner uniquement les joueurs ayant déjà participé avant ce match.
2. Calculer les agrégats de saison et, lorsque possible, de forme récente (recent5).
3. Utiliser une règle de complétude stricte : si une métrique manque pour un joueur actif inclus dans l'agrégation, laisser l'agrégat de cette métrique à null plutôt que de produire une somme partielle trompeuse.
4. Ne pas transformer une absence de données en zéro.
5. Contrôler le nombre de joueurs inclus et la couverture de chaque métrique pour chaque match.
6. Produire un rapport de couverture par variable et par match.

**Résultat du cas Genoa :**
- 38 lignes de match ;
- 97 variables candidates ;
- couverture xG : 8/38 ;
- couverture xA saison : 14/38 ;
- couverture xA recent5 : 15/38 ;
- plusieurs statistiques générales avaient une couverture proche de 37/38.

Les faibles couvertures doivent rester visibles. Elles justifient l'exclusion de certaines variables du premier jeu compact, pas leur imputation.

## 10. Étape 8 — Construire la matrice compacte candidate KTE

Script du cas pilote : `scripts/build_kte_genoa_compact_training_matrix.py`.

Premier groupe compact de sept variables Genoa :

- `kpe_genoa_season_goals_per90`
- `kpe_genoa_season_assists_per90`
- `kpe_genoa_season_passes_completed_per90`
- `kpe_genoa_season_tackles_won_per90`
- `kpe_genoa_season_clearances_per90`
- `kpe_genoa_recent5_goals_per90`
- `kpe_genoa_recent5_tackles_won_per90`

xG et xA restent conservés dans les archives et rapports, mais ont été exclus de ce premier groupe compact en raison de leur couverture insuffisante.

Procédure de jointure :

1. Partir du dataset KTE du championnat et de la saison.
2. Joindre les variables KPE au moyen d'identifiants de match exacts, et non sur le seul nom du club ou la date.
3. Vérifier l'identité domicile/extérieur et le sens de chaque ligne.
4. Vérifier l'unicité des clés de jointure et l'absence de multiplication de lignes.
5. Ne remplir que les matchs du club pour lesquels les variables sont réellement calculables.
6. Laisser nulles les variables KPE pour les autres clubs tant que leurs propres données n'ont pas suivi la même procédure.
7. Contrôler les lignes complètes et les lignes incomplètes avant toute utilisation.

**Résultat du cas Genoa :**
- matrice candidate : 380 lignes et 113 colonnes ;
- 38 matchs Genoa joints exactement ;
- 7 variables disponibles sur 37 des 38 matchs Genoa ;
- le match d'ouverture reste incomplet faute d'historique antérieur ;
- les 342 matchs des autres clubs gardent les sept variables KPE à null.

Statut d'audit obtenu : `GENOA_COMPACT_KTE_CANDIDATE_MATRIX_BUILT`.

## 11. Étape 9 — Décider si les données sont suffisantes pour entraîner KTE

Ne pas lancer l'entraînement simplement parce qu'une matrice candidate a été générée.

Pour le cas Genoa, les 37 observations complètes étaient insuffisantes pour apprendre de manière robuste les 21 variables candidates envisagées. La procédure s'est donc arrêtée avant le nouvel entraînement KTE.

Avant de demander un entraînement multi-clubs, vérifier au minimum :

- plusieurs clubs du même championnat et de la même saison ont suivi les mêmes étapes ;
- les clés de jointure et l'identité domicile/extérieur sont vérifiées ;
- les variables ont une définition cohérente entre clubs ;
- la couverture est mesurée par variable, club et match ;
- les nulls restent visibles et aucune donnée n'a été inventée ;
- la disponibilité temporelle pré-match est démontrée ;
- les variables à faible couverture sont exclues ou explicitement conservées comme nulles ;
- la taille du jeu complet est suffisante pour un split chronologique train/validation/test ;
- un rapport d'audit documente les exclusions et les limites.

La validation multi-clubs sur données réelles est une étape obligatoire avant de considérer ces variables comme un enrichissement général du KTE.

## 12. Étape 10 — Reproduire la procédure pour chaque club

Pour chaque nouveau club de Serie A :

1. créer un dossier d'archive propre au club et à la saison ;
2. reprendre l'inventaire, le mercato et les identifiants ;
3. collecter ou retrouver les données joueur-match déjà archivées ;
4. auditer participation, identités, postes, doublons et valeurs nulles ;
5. exécuter le moteur KPE et produire les rapports de couverture ;
6. reconstruire les snapshots strictement pré-match ;
7. produire les agrégats saison et recent5 ;
8. générer les variables compactes candidates ;
9. joindre au dataset KTE avec contrôles d'intégrité ;
10. comparer les résultats entre clubs et documenter les différences de couverture ;
11. n'autoriser l'entraînement qu'après validation multi-clubs.

Ne pas supposer qu'un club possède des données suffisantes à partir du nombre de joueurs de son effectif, du nombre de mouvements de mercato ou du volume brut de lignes. La quantité utile se mesure notamment par le nombre de matchs disposant de statistiques joueur-match exploitables, le nombre de joueurs distincts, la couverture des métriques et la profondeur historique pré-match.

## 13. Traçabilité et livrables à conserver

Pour chaque club/saison, conserver au minimum :

- inventaire club/championnat/saison et liste des matchs ;
- effectif et rapprochement mercato ;
- réponses brutes et provenance de collecte ;
- table normalisée joueur-match ;
- rapport de qualité et de participation ;
- résultats KPE et qualité/couverture par métrique ;
- snapshots individuels pré-match ;
- audit de concordance avec les colonnes KTE ;
- agrégats collectifs saison/recent5 ;
- matrice compacte candidate ;
- rapport de jointure, de couverture et de fuite temporelle ;
- identifiants des workflows GitHub, commits et artefacts produits.

Les noms de fichiers, les scripts et les identifiants de runs doivent être consignés pour chaque exécution réelle. Ne jamais inscrire un run comme réussi sans vérifier son statut et ses artefacts.

## 14. État de référence du pilote Genoa

Le pilote a démontré qu'il est possible de passer des données joueur-match à une matrice candidate KTE, avec contrôles de jointure et de temporalité. Il n'a pas démontré que sept variables KPE sont déjà généralisables à toute la Serie A.

Derniers artefacts de référence :

- Archive moteur KPE Genoa : run `50544970909`, artefact `17332731364`.
- Audit bridge pré-match : run `50553352730`, artefact `17335328682`.
- Audit des agrégats collectifs : run `50553639181`, artefact `17335628800`.
- Matrice compacte candidate : run `50553742854`, artefact `17335654711`.
- Run matrice compacte : https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50553742854

**Conclusion opérationnelle :** reproduire ce pipeline sur plusieurs clubs avec les mêmes règles, comparer les couvertures et les définitions, puis seulement réévaluer la suffisance des données pour un entraînement KTE. Le pilote Genoa reste une preuve de faisabilité et un candidat expérimental, pas une certification de production.
