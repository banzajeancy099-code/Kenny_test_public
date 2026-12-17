# Audit approfondi GitHub — données candidates à la validation H-3

**Date : 2026-12-17**  
**Statut : INVENTAIRE ÉTENDU EFFECTUÉ — RUN DE COMPILATION NON LANCÉ**  
**Périmètre :** dépôts `Kenny_test_public` et `Kenny_football_v4`, branches accessibles, arbres Git et artifacts GitHub Actions.

## 1. Décision exécutive

L'inventaire confirme des données supplémentaires qui ne figurent pas dans la première file H-3 italienne. Le principal ensemble supplémentaire est le corpus Bzzoiro des quatre compétitions prioritaires (Grèce, Italie, Japon J1, Turquie), plus les archives mercato Transfermarkt et les datasets pré-calculés de résultats antérieurs.

**Aucune variable n'est certifiée H-3 à ce stade.** Les archives Bzzoiro de statistiques de match sont des observations post-match. Elles peuvent éventuellement devenir des variables d'historique pour des rencontres ultérieures, mais seulement après preuve que chaque valeur était disponible au plus tard à `kickoff_cible - 3 heures`.

**Ne pas lancer le workflow actuel tel quel.** Il ne télécharge que cinq artifacts du dépôt public, ne lit pas le dépôt source privé et ne sait pas décompresser récursivement les ZIP contenus dans les artifacts. Il omettrait donc une partie importante des données découvertes ci-dessous.

Aucune API Bzzoiro n'a été appelée pendant cet audit. Aucun workflow de compilation n'a été déclenché. Aucune écriture Neon, aucun entraînement, aucun déploiement.

## 2. Étendue de la recherche GitHub

Inventaire de l'API GitHub Actions :
- `Kenny_test_public` : 49 artifacts, 3 branches.
- `Kenny_football_v4` : 99 artifacts, 9 branches.
- Total visible : 148 artifacts. Les artifacts consultés sont encore disponibles au moment de l'audit.

Branches pertinentes :
- Public : `main`, `kte-training-engines-test`, `audit/italy-serie-a-2023-2026-consolidation`.
- Source : `nouveau-systeme-zero`, `main`, branches d'audit/collecte associées.

L'inventaire a couvert les arbres Git, les rapports source, les workflows, les artifacts de collecte historique, les audits de couverture et de sémantique, les rapports de transfert et les jeux de données préparés.

## 3. Découverte principale — disponibilité Bzzoiro par compétition

Artifact source : `16537656504`, run [48800133057](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48800133057). Le recensement contient 4 649 événements au total, dont 651 pour la Tunisie. La Tunisie reste exclue de ce périmètre conformément à la décision de projet.

| Compétition | Événements | Stats équipe | Compositions | Stats joueurs | xG | Incidents |
|---|---:|---:|---:|---:|---:|---:|
| Grèce — Stoiximan | 712 | 710 | 710 | 710 | 236 | 712 |
| Italie — Serie A | 1 140 | 1 140 | 1 140 | 1 140 | 1 140 | 1 140 |
| Japon — J1 | 1 066 | 1 066 | 1 066 | 1 066 | 380 | 1 066 |
| Turquie — 1. Lig | 1 080 | 1 080 | 1 080 | 1 080 | 0 | 1 080 |
| **Total hors Tunisie** | **3 998** | **3 996** | **3 996** | **3 996** | **1 756** | **3 998** |

Autres ressources recensées hors Tunisie :
- Positions moyennes : 3 991 événements.
- Momentum : 3 976 événements.
- Shotmap : 3 991 événements.
- Heatmaps et commentaires : 0 événement.

**Interprétation :** `availability_ok`, `available_stats`, `available_player_stats` et les nombres de clés indiquent que la ressource est accessible lors du recensement. Ils ne contiennent aucun `published_at`, `available_at` ou `observed_at`. Ils ne prouvent donc pas la disponibilité historique H-3.

## 4. Couche statistiques de match — 154 champs

Artifacts :
- `16564932542` — échantillon de payloads, run [48864513329](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48864513329).
- `16588760497` — catalogue de sémantique et payloads échantillonnés, run [48909117776](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48909117776).
- `16591075268` — couverture exhaustive, run [48909690344](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48909690344).
- `16603906332` — audit exhaustif corrigé, run [48936545817](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48936545817).
- `16600772111` — recontrôle ciblé des tirs, run [48936271413](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48936271413).

Résultats :
- 4 649 matchs dans le périmètre source complet.
- 4 474 payloads statistiques obtenus lors de l'audit cinq lots.
- 154 champs/mesures côté équipe dans le catalogue de couverture.
- 45 payloads détaillés conservés dans les artifacts d'échantillonnage ; le recensement de disponibilité n'est pas une archive complète des 4 474 payloads.
- Les 45 échantillons ne contiennent aucun timestamp explicite de publication/disponibilité ni unité explicitement attachée à chaque champ.
- L'audit final rapporte 17 anomalies résiduelles sur les contrôles d'identité des tirs. Le recontrôle ciblé séparé a sélectionné 20 cas avec incohérence persistante entre le total de tirs et ses composantes. Ne pas utiliser ces champs de tirs avant résolution de la divergence entre les rapports.
- Les nulls restent des valeurs inconnues, jamais des zéros.
- xG mesuré et xG estimé doivent rester séparés. Le xG est disponible sur 1 756 des 3 998 événements hors Tunisie, et pas du tout dans le lot turc de cet inventaire.
- La documentation Bzzoiro consultée indique que `/stats/` est alimenté autour du coup de sifflet final et peut être corrigé pendant plusieurs heures. Aucun snapshot pré-coup d'envoi n'est fourni.

**Décision H-3 :** les stats d'un match sont exclues comme prédicteurs de ce même match. Elles restent candidates pour l'historique d'une rencontre ultérieure uniquement, avec preuve d'heure de disponibilité après le match source et avant H-3 du match cible.

## 5. Données joueurs et compositions

Le recensement Bzzoiro annonce une ressource `player_stats` disponible pour 3 996 événements hors Tunisie et les compositions pour les mêmes 3 996 événements. Mais les indicateurs de disponibilité ne sont pas les payloads eux-mêmes.

Données effectivement archivées dans les dépôts :
- Italie : 2 290 journaux individuels de match dans l'archive publique 2023/24–2025/26.
- Italie : un audit ciblé distinct sur 27 matchs et 54 appels, avec statistiques joueurs et compositions, artifact `17086666010`, run [49988324436](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49988324436).
- Italie : 60 fichiers de statistiques joueur-équipe-saison (20 par saison) dans les artifacts de récupération.
- Grèce, Japon, Turquie : présence confirmée par le recensement des routes, mais les payloads individuels complets par match ne sont pas tous conservés dans les artifacts examinés.

Les statistiques individuelles de match sont post-match. Les compositions `confirmed` du lot ciblé n'ont pas de timestamp de première publication ; elles ne sont donc pas certifiées H-3. Les totaux joueur-saison sont rétrospectifs et ne sont pas des prédicteurs pré-match tels quels.

## 6. Mercato — données supplémentaires retrouvées

Artifact Transfermarkt : `16603426733`, run [48941047372](https://github.com/banzajeancy099-code/Kenny_football_v4/actions/runs/48941047372).

Archive de trois saisons calendaires (2023, 2024, 2025) pour :
- Grèce : 42 fichiers club-saison.
- Italie : 60.
- Japon J1 : 60.
- Turquie : 58.
- Total hors Tunisie : 220 fichiers club-saison, chacun avec fichiers `record`, `squad` et `transfers` lorsqu'ils sont présents.

Champs utiles dans les effectifs : identifiant joueur, nom, poste, âge, nationalités, club, `joined`, fin de contrat, club précédent et informations d'effectif. Les réponses portent un `fetched_at` de collecte en décembre 2026 ; ce timestamp n'est pas la date de publication historique de chaque mouvement.

Limites :
- Les objets `transfers.json` inspectés exposent arrivées/départs et identifiants de transfert, mais pas un champ de date de transfert dans chaque ligne.
- Les dates `joined` d'effectif peuvent servir de candidates à contrôler, pas de preuve de publication ni d'annonce H-3.
- Les frais, valeurs de marché, dépenses, recettes et soldes sont hors périmètre KTE et doivent être écartés.
- Les lignes brutes ne doivent pas être fusionnées ou dédupliquées automatiquement.

Artifact d'arrivée croisée : `16665665017`, run [49077699076](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49077699076).
- 5 600 joueurs uniques ciblés ; 9 414 lignes d'effectif au total.
- 5 620 lignes traitées, résultat incomplet.
- 1 029 dates d'arrivée candidates issues de rapprochements inter-sources.
- 4 591 dates nulles ou non confirmées.
- Le rapport contient aussi des cas d'identité à revue manuelle et des arrêts HTTP 429.
- Les 1 029 dates restent des candidates : une date d'arrivée effective n'est pas une date d'annonce/publi­cation.

## 7. Datasets pré-calculés — candidats, mais non certifiés

Les artifacts `16506505694` (Grèce), `16505049568` (Italie), `16505074698` (Japon) et `16505505500` (Turquie) contiennent des datasets préparés sur trois saisons propres à chaque compétition, avec calendrier, phase de saison, forme et résultats antérieurs.

Leur schéma contient 73 colonnes, dont :
- identifiants et kickoff UTC ;
- six phases de saison et progression ;
- matchs antérieurs, points par match, buts pour/contre ;
- forme des cinq derniers matchs ;
- cibles post-match ;
- indicateurs de valeurs manquantes.

Deux blocages :
1. Le champ `temporal_cutoff` est la chaîne littérale `prior_results_available_at_least_3h_before_kickoff`, pas un timestamp ni une preuve de source.
2. Le schéma contient des colonnes H2H (`h2h_prior_*`, `h2h_last5_*`). Il est interdit de réutiliser ces datasets tels quels. Toute reprise doit exclure toutes les colonnes H2H, les cibles post-match des prédicteurs, les champs de marché et les colonnes non autorisées.

Le rapport de l'analyse collective 2023/24 dans l'artifact public `16784802194` indique 102 colonnes candidates examinées et **0 variable pré-match certifiée** faute de timestamps indépendants par match/variable.

Un ancien artifact `16294049697` contient 15 datasets candidats et 6 387 lignes acceptées au total ; il indique `ready_for_model_training=false`. Les fichiers Italie/Grèce/Japon/Turquie y sont partiels ou couvrent moins que les trois saisons complètes. Ils sont secondaires et ne remplacent pas les lots plus récents.

## 8. Calendriers et résultats externes déjà sur GitHub

### OpenFootball
Artifacts `17051040990` et `17049683635`, runs [49908594282](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49908594282) et [49910690320](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49910690320).

- 1 140 matchs Serie A sur 2023/24–2025/26, 380 par saison.
- Aucun identifiant stable de match, aucune statistique de match, aucun timestamp de publication par ligne.
- 10 scores FT manquants et 104 scores HT manquants dans l'audit ; les nulls restent nulls.
- L'audit historique Git a une politique T-1h, pas T-3h. Les commits ne prouvent pas le contenu exact de chaque ligne à la date du commit ; les snapshots historiques du contenu n'ont pas été téléchargés.
- Les horaires 2023/24 et 2024/25 ne déclarent pas explicitement le fuseau dans les fichiers examinés.

Candidat limité : calendrier/identité/horaires après récupération d'un snapshot antérieur à H-3 et résolution fiable du fuseau. Pas une source de statistiques avancées.

### Football Charts
Artifact `17049769296`, run [49907539030](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49907539030).

- 1 140 lignes, 380 par saison.
- Le CSV public examiné ne contient aucun champ statistique détecté, aucun identifiant de match, aucun HT, aucun temps de but, aucun `published_at`.
- Le rapport est explicitement `NOT_CERTIFIED`.
- La documentation API décrit d'autres statistiques, mais elles n'ont pas été récupérées dans les artifacts ; les statistiques détaillées nécessitent un accès payant selon l'audit existant.

Conclusion : pas de donnée avancée supplémentaire effectivement disponible dans GitHub via cet artifact.

### DataFC
Les artifacts de découverte `17046341561` et `17045228366` sont des diagnostics. L'accès Sofascore/DataFC a retourné HTTP 403 ; aucun historique supplémentaire n'a été découvert. Pas de relance.

## 9. Registre des données candidates à ajouter à la file H-3

| Source / couche | Données candidates | Traitement avant H-3 |
|---|---|---|
| Bzzoiro résultats antérieurs | scores, statut FT, forme, buts pour/contre, points, phases | reconstruire uniquement depuis matchs terminés antérieurs ; prouver disponibilité avant H-3 |
| Bzzoiro stats équipe | 154 champs, xG mesuré/estimé séparés, possession, passes, tirs, duels, etc. | post-match ; seulement pour matchs cibles ultérieurs après preuve de disponibilité |
| Bzzoiro joueurs | minutes, notes, buts, passes, xG/xA, tirs, passes clés, duels, tacles | payloads manquants à récupérer plus tard si quota disponible ; post-match et disponibilité à prouver |
| Bzzoiro lineups | joueurs titulaires/remplaçants, formation | timestamp de première publication indispensable ; ne pas présumer H-3 |
| Transfermarkt / APISH | effectifs, dates `joined`, arrivées/départs, prêts, postes, nationalités | confirmer identité, club et date effective ; date d'annonce distincte |
| OpenFootball | calendrier, round, équipes, kickoff | snapshot du contenu avant H-3 et fuseau fiable |
| Football Charts | résultats historiques | pas de champ avancé utile dans le CSV examiné ; pas de preuve temporelle |

## 10. Problèmes à corriger avant de lancer la compilation

Le workflow actuel `.github/workflows/build-italy-h3-pending-queue.yml` et le script `scripts/build_italy_h3_pending_queue.py` ne couvrent que les artifacts publics suivants : `17084998349`, `17029916498`, `17045287054`, `17043851384`, `17086666010`.

Ils ne couvrent pas :
- le dépôt privé `Kenny_football_v4` ;
- le recensement 4 649 événements et ses CSV de couverture ;
- les 45 payloads statistiques détaillés et les audits de sémantique ;
- les lots préparés Grèce/Japon/Turquie ;
- l'archive mercato Transfermarkt et les dates d'arrivée candidates ;
- les preuves OpenFootball T-1h et les audits Football Charts/DataFC.

Autres corrections requises :
1. ajouter une lecture du dépôt privé via un token dédié `KENNY_SOURCE_REPO_TOKEN` ; ne jamais exposer le secret ;
2. décompresser récursivement les ZIP contenus dans les artifacts ;
3. enregistrer une provenance distincte par dépôt, artifact, run, fichier, événement et joueur ;
4. déplier les tableaux JSON en enregistrements individuels sans fusionner les sources ;
5. filtrer les clés interdites H2H/cotes et les champs financiers de mercato ;
6. séparer cibles post-match, agrégats rétrospectifs, observations post-match et vrais candidats pré-match ;
7. garder `source_available_at_utc`, `source_published_at_utc`, `observed_at_utc` et la référence de preuve à null lorsqu'ils sont absents ;
8. ne jamais transformer `fetched_at`, `created_at`, un timestamp d'artifact ou le texte `temporal_cutoff` en preuve H-3.

## 11. Décision finale avant run

**RUN BLOQUÉ — NE PAS DÉCLENCHER LE WORKFLOW ACTUEL.**

Le prochain changement doit étendre le constructeur à ces artifacts privés et publics, avec les filtres ci-dessus. Ensuite seulement, un run de compilation en lecture seule pourra produire une file complète. Ce run ne certifiera pas automatiquement les variables : il ne fera que rassembler les candidates et les preuves manquantes.

Toujours interdits sans autorisation distincte : appels API Bzzoiro, écritures Neon, entraînement KTE, déploiement, intégration production, cotes et H2H.
