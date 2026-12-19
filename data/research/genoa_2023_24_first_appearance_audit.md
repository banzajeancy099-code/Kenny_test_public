# Genoa CFC — premières apparitions en Serie A, saison 2023/24

## Portée et état
Cette note est un registre de travail documentaire. Elle ne certifie ni la date de signature, ni le dépôt FIGC, ni le visa d'exécutivité, ni la première date légale d'éligibilité.

Le précédent audit de la liste de 704 arrivées a isolé pour Genoa 50 lignes de mouvement correspondant à 45 identifiants joueurs distincts. Les lignes répétées sont conservées comme événements source, mais ne sont pas comptées comme joueurs supplémentaires. **Limite de reproductibilité :** le fichier source de ces 704 lignes et le classeur qui a servi au décompte ne sont pas présents aux chemins GitHub contrôlés pendant cette passe. Le chiffre 50/45 est donc repris de l'audit antérieur et devra être recalculé depuis un fichier source versionné dans ce dépôt.

## Règles appliquées
- Compétition cible : Serie A 2023/24 uniquement.
- Coppa Italia, amicaux, Primavera et autres compétitions restent séparés.
- Première apparition = premier match de Serie A où le joueur a effectivement joué, avec minutes positives.
- Une annonce de transfert, une date Transfermarkt ou une date de mercato ne prouve pas la date de dépôt ou de visa FIGC.
- La première apparition prouve une participation sportive au match concerné, mais ne remplace pas le dossier fédéral individuel.
- Les statistiques d'un match ne sont pas des variables pré-match pour ce même match.
- Aucun champ manquant n'est imputé. Les doublons source sont conservés et réconciliés par identifiant joueur + événement.
- Aucune cote, aucune donnée Bzzoiro, aucune écriture Neon, aucun entraînement, aucun déploiement.

## Premières apparitions actuellement rapprochées

| Joueur | Première apparition Genoa en Serie A | Minutes | État |
|---|---|---:|---|
| Mateo Retegui | 2023-08-19 vs Fiorentina | 90 | Match log FBref |
| Aarón Martín | 2023-08-19 vs Fiorentina | 58 | Match log FBref |
| Morten Thorsby | 2023-08-19 vs Fiorentina | 90 | Match log FBref |
| Ruslan Malinovskyi | 2023-08-27 vs Lazio | 69 | Match log FBref |
| Junior Messias | 2023-09-28 vs Roma | 15 | Match log FBref |
| Vitinha | 2024-02-03 vs Empoli | 14 | Date de début corroborée par Serie A; minutes à recouper avec le match log primaire |

### Références des journaux de match
- Mateo Retegui : https://fbref.com/en/players/e7695e6c/matchlogs/2023-2024/c11/summary/Mateo-Retegui-Match-Logs
- Aarón Martín : https://fbref.com/en/players/2f3e911a/matchlogs/2023-2024/c11/summary/Aaron-Martin-Match-Logs
- Morten Thorsby : https://fbref.com/en/players/d1b49282/matchlogs/2023-2024/c11/Morten-Thorsby-Match-Logs
- Junior Messias : https://fbref.com/en/players/f49c4ae9/matchlogs/2023-2024/summary/Junior-Messias-Match-Logs
- Ruslan Malinovskyi : https://fbref.com/en/players/48d5bd33/matchlogs/2023-2024/summary/Ruslan-Malinovskyi-Match-Logs (premier match de Serie A pour Genoa le 27/08/2023, 69 minutes).
- Vitinha : https://www.youtube.com/watch?v=YWwFXBwb_Mo (vidéo officielle Serie A identifiant ses débuts à Genoa contre Empoli; ne suffit pas à elle seule pour certifier les 14 minutes).

**Contrôle correctif important :** Morten Thorsby a joué contre Fiorentina le 19 août 2023; il ne faut pas le déplacer à son match contre Lazio. Les 90 minutes de Fiorentina sont retenues dans son journal de match.

## Joueurs sans apparition en Serie A et cas en attente
L'état de travail antérieur répartissait les 45 joueurs distincts ainsi :
- 6 premières apparitions renseignées ci-dessus;
- 8 joueurs signalés sans apparition en Serie A dans les listes de saison consultées;
- 31 dossiers restant à rapprocher individuellement.

Cette répartition est **provisoire** tant que le fichier source complet des 45 identifiants et les journaux individuels ne sont pas versionnés dans le dépôt. « Sans apparition en Serie A » ne signifie pas absence de participation en Coppa Italia, Primavera ou autre compétition. Aucun zéro ne doit être propagé à ces compétitions.

## Étapes nécessaires pour clôturer Genoa
1. Versionner dans le dépôt le CSV source des 50 lignes Genoa, avec les 45 identifiants joueurs distincts et les événements source conservés.
2. Pour chaque identifiant, parcourir les journaux de match Serie A 2023/24 et retenir le premier match avec minutes strictement positives.
3. Vérifier les six lignes ci-dessus contre les journaux primaires; corriger Malinovskyi et Vitinha seulement après récupération du journal exact.
4. Pour les joueurs sans apparition, conserver un statut explicite « aucun match Serie A trouvé dans le périmètre vérifié », avec preuve et périmètre de recherche; ne pas assimiler cela à zéro minutes toutes compétitions.
5. Construire ensuite les statistiques individuelles après première apparition, match par match, en séparant Serie A et coupe.
6. Comparer l'évolution collective de Genoa avant/après les intégrations sans attribuer automatiquement une variation à un joueur. Distinguer changement immédiat, progressif, bref, persistant, stagnation ou déclin, et consigner les changements d'entraîneur/effectif comme contexte.

## Décision
**Genoa : PARTIEL — non certifié, non autorisé pour KTE.**
Les six premières apparitions constituent un point de départ de rapprochement, pas une clôture de l'audit des 45 joueurs. Aucun entraînement, aucune écriture Neon, aucun déploiement, aucune validation de production.


## Réconciliation du périmètre GitHub — 19/12/2026

Une archive GitHub Actions historique a été retrouvée :
- workflow run : `50378535617`
- artifact : `bzzoiro-serie-a-2023-24-readonly-audit`
- contenu : `bzzoiro_serie_a_2023_24_859_rows.csv` et son JSON d'audit.

Pour éviter de réutiliser Bzzoiro comme source de vérité, seul un sous-ensemble des colonnes candidates de mouvement (club Transfermarkt, identifiant Transfermarkt, joueur, club précédent/counterparty, sens, prêt, saison) a été extrait. Aucune colonne de statistiques, d'identifiant Bzzoiro, de statut Bzzoiro ou de date issue de l'audit Bzzoiro n'a été conservée.

Le sous-ensemble Genoa de cette archive donne :
- 30 lignes d'arrivée candidates ;
- 25 identifiants Transfermarkt distincts ;
- les répétitions et contreparties multiples restent visibles ;
- fichier : `data/research/genoa_2023_24_legacy_859_arrival_candidates_source_only.csv`.

**Écart de périmètre non résolu :** ce résultat (30/25) ne correspond pas au décompte antérieur de 50 lignes/45 joueurs issu du classeur des 1 427 mouvements et de la liste de 704 arrivées. Ces sources ne sont pas interchangeables. Le CSV 30/25 est un extrait d'archive historique de recherche, pas le remplacement du registre initial de 704 arrivées.

Le fichier source original du classeur 1 427 mouvements / liste 704 arrivées n'a pas encore été retrouvé dans l'arborescence GitHub contrôlée. Il faut le retrouver ou le versionner avant de prétendre clôturer les 45 dossiers du Genoa. En attendant, les 30 lignes/25 joueurs sont uniquement un périmètre alternatif documenté et restent non certifiés.

**Décision maintenue : PARTIEL — aucune ligne autorisée KTE.**


## Premières apparitions supplémentaires — périmètre alternatif 859 lignes

Le rapprochement des journaux FBref a permis d'ajouter trois joueurs présents dans l'extrait alternatif 30 lignes / 25 joueurs :
- Johan Vásquez : 19/08/2023 contre Fiorentina, 32 minutes.
- Davide Biraschi : 19/08/2023 contre Fiorentina, 90 minutes.
- Pablo Galdames : 26/11/2023 contre Frosinone, 3 minutes. Le journal indique qu'il était dans le groupe mais n'avait pas joué contre Roma le 28/09; le 26/11 est sa première apparition avec minutes positives dans ce journal.

Sources :
- Vásquez : https://fbref.com/en/players/5eaed77a/matchlogs/2023-2024/c11/summary/Johan-Vasquez-Match-Logs
- Biraschi : https://fbref.com/en/players/64cd167d/matchlogs/2023-2024/Davide-Biraschi-Match-Logs
- Galdames : https://fbref.com/en/players/dd403465/matchlogs/2023-2024/c11/summary/Pablo-Galdames-Millan-Match-Logs

Ces trois lignes sont marquées `LEGACY_859_SCOPE` dans le CSV : elles ne doivent pas être fusionnées silencieusement avec le périmètre historique 704/50/45 tant que le fichier source 704 n'est pas retrouvé.

Le journal de Yayah Kallon montre une apparition de 4 minutes avec Hellas Verona contre Inter le 06/01/2024, et non une apparition avec Genoa. Cette ligne suggère une direction/counterparty à réconcilier; elle ne constitue pas une première apparition de Kallon pour Genoa. Source : https://fbref.com/en/players/f95f49d2/matchlogs/2023-2024/c11/summary/Yayah-Kallon-Match-Logs


### Vérifications supplémentaires depuis les journaux de saison — périmètre 859

- Kevin Strootman : première apparition Serie A avec Genoa le 27/08/2023 contre Lazio, 69 minutes. Son match de Coppa Italia du 11/08 est distinct.
- Mattia Zennaro : journal 2023/24 observé à FeralpiSalò (Serie B), aucune apparition Genoa en Serie A repérée.
- Aleksander Buksa : journal 2023/24 observé à WSG Tirol puis Stal Rzeszów, aucune apparition Genoa en Serie A repérée.
- Giacomo Calò : journal 2023/24 observé à Cosenza (Serie B), aucune apparition Genoa en Serie A repérée.
- Francesco Cassata : journal 2023/24 observé à Spezia (Serie B), aucune apparition Genoa en Serie A repérée.
- Vittorio Parigini : journal 2023/24 observé à FeralpiSalò (Serie B), aucune apparition Genoa en Serie A repérée.
- Filippo Melegoni : journal 2023/24 observé à Reggiana (Serie B); ses matches de Coppa Italia restent hors du relevé Serie A.

Ces six lignes sont des contrôles de périmètre basés sur les journaux de saison consultés. Elles ne valent pas preuve de non-participation dans toutes les compétitions et ne doivent pas être converties en minutes nulles toutes compétitions.


## État quantifié après les contrôles du 19/12/2026

Pour le seul périmètre alternatif extrait de l'archive 859 :
- 30 lignes d'arrivée candidates ;
- 25 joueurs distincts ;
- 7 joueurs avec une première apparition Genoa en Serie A repérée (Malinovskyi, Pușcaș, Junior Messias, Vásquez, Biraschi, Galdames, Strootman) ;
- 8 joueurs sans apparition Genoa en Serie A rapportée ou repérée dans les sources consultées (Zennaro, Buksa, Calò, Cassata, Parigini, Melegoni, Boci, Yeboah) ;
- 1 dossier contradictoire (Simone Calvani : 0 ou 1 apparition selon les tableaux de saison) ;
- 9 joueurs restent à contrôler individuellement (Kallon, Besaggio, Rizzo, Fossati, Valietti, Petrelli, Parodi, Zielski, Gjini).

Les six joueurs de la première liste antérieure (Retegui, Aarón Martín, Thorsby, Malinovskyi, Junior Messias, Vitinha) restent consignés séparément, car ils proviennent du périmètre 704/50/45 et non tous de l'extrait 859. Vitinha conserve le statut de minutes provisoires.

Ces décomptes ne doivent pas être additionnés pour prétendre couvrir 45 joueurs tant que le fichier source des 704 arrivées n'est pas retrouvé.


## Nouvelle passe — Pușcaș, Boci, Yeboah et Calvani

- **George Pușcaș** : première apparition Genoa en Serie A repérée le 01/10/2023 contre Udinese. Le journal FBref indique 13 minutes, tandis que Datasport indique 12 minutes. La date est retenue; les minutes restent en conflit et ne sont pas normalisées tant que le rapport de match primaire n'est pas recoupé.
- **Brayan Boci** : le tableau de saison de la Repubblica indique 0 apparition en Serie A pour Genoa en 2023/24. Cela ne signifie rien sur Primavera ou les autres compétitions.
- **Kelvin Yeboah** : le récapitulatif FBref 2023/24 le situe à Montpellier puis Standard Liège; aucune apparition Genoa en Serie A n'a été repérée. Le dossier de mouvement doit encore être réconcilié avec cette trajectoire.
- **Simone Calvani** : contradiction entre Calcio Analytics (1 apparition) et la Repubblica (0). Le match exact et les minutes ne sont pas établis. Statut conservé comme contradictoire, sans inventer une apparition.

Sources complémentaires :
- Pușcaș, FBref : https://fbref.com/en/players/c23c8e0d/matchlogs/2023-2024/passing_types/George-Puscas-Match-Logs
- Pușcaș, Datasport : https://www.datasport.it/calcio/calciatori/Puscas-George-722.html
- Boci, la Repubblica : https://www.repubblica.it/sport/dirette/calcio/serie-a-2023/rosa/genoa-t990/
- Yeboah, FBref : https://fbref.com/en/players/ea0893d6/
- Calvani, Calcio Analytics : https://football.mhdmansouri.com/squadre/genoa?season=2024
- Calvani, la Repubblica : https://www.repubblica.it/sport/dirette/calcio/serie-a-2023/rosa/genoa-t990/

Le total provisoire du périmètre 25 joueurs est désormais : 7 apparitions repérées, 8 sans apparition rapportée/repérée, 1 dossier contradictoire et 9 non résolus. Les statuts ne sont pas une certification exhaustive des 25 joueurs.


## Clôture du premier passage sur les 25 identifiants du périmètre alternatif

La vérification individuelle des neuf dossiers restants est terminée au niveau du premier tri documentaire. Résultat du périmètre 25 identifiants :

- **7 apparitions Genoa en Serie A repérées** : Malinovskyi, Pușcaș, Junior Messias, Vásquez, Biraschi, Galdames, Strootman.
- **17 sans apparition Genoa en Serie A dans les sources consultées** : Zennaro, Buksa, Calò, Cassata, Parigini, Melegoni, Boci, Calvani, Yeboah, Besaggio, Rizzo, Fossati, Valietti, Petrelli, Parodi, Zielski, Gjini.
- **1 anomalie de périmètre** : Yayah Kallon. Son match de Serie A 2023/24 est pour Hellas Verona contre Inter le 06/01/2024 (4 minutes), pas pour Genoa. La ligne candidate ne doit pas être traitée comme une arrivée sportive de Genoa en 2023/24.

Éléments importants de réconciliation :
- Simone Calvani : la Repubblica donne 0 apparition en équipe première; Opta Analyst distingue 0 match de Serie A, 28 matches de Primavera 1 et 0 en Coppa Italia. Le conflit initial est résolu en faveur de 0 Serie A.
- Michele Besaggio : FBref le situe à Brescia en Serie B en 2023/24.
- Nicholas Rizzo : la Triestina annonce son arrivée définitive depuis Genoa le 13/07/2023; la ligne de candidat arrivée Genoa est donc incohérente avec la chronologie.
- Daniel Fossati : prêté par Genoa à Pontedera en juillet 2023, puis redirigé vers Sestri Levante en janvier 2024; aucun match Serie A Genoa repéré.
- Federico Valietti : journal de saison consulté ne montre qu'une apparition de Coppa Italia avec Vicenza; ne pas la mélanger à la Serie A Genoa.
- Elia Petrelli : prêté à Pro Sesto puis Fermana en Serie C; pas d'apparition Genoa en Serie A repérée.
- Gianluca Parodi : retour administratif à Genoa début juillet, puis transfert à Lumezzane le 27/08/2023; aucun match Genoa Serie A repéré.
- Kacper Zielski : l'historique de transfert indique fin du prêt Genoa au 30/06/2023 et passage à Raków II à partir du 01/07/2023; l'entrée candidate 2023/24 est une anomalie de date/périmètre.
- Elmando Gjini : aucun match de Serie A Genoa repéré; ses activités seniors identifiées sont hors Genoa.

Sources supplémentaires :
- Kallon, FBref : https://fbref.com/en/players/f95f49d2/matchlogs/2023-2024/c11/summary/Yayah-Kallon-Match-Logs
- Besaggio, FBref : https://fbref.com/en/players/6fcfe7e8/Michele-Besaggio
- Rizzo, annonce Triestina : https://www.friuligol.it/articolo/triestina---un-biennale-per-rizzo
- Fossati, prêt Pontedera : https://www.calciotoscano.it/pontedera/2023-07-pontedera-il-punto-su-entrate-e-uscite-di-luglio.html
- Valietti, FBref : https://fbref.com/en/players/97e52135/matchlogs/2023-2024/Federico-Valietti-Match-Logs
- Petrelli, Opta Analyst : https://theanalyst.com/players/6221/elia-petrelli/career
- Parodi, Datasport : https://www.datasport.it/calcio/calciatori/Parodi-Gianluca-31200.html
- Zielski, Sofascore : https://www.sofascore.com/football/player/kacper-zielski/1068992
- Gjini, fiche de carrière : https://en.wikipedia.org/wiki/Elmando_Gjini
- Calvani, la Repubblica : https://www.repubblica.it/sport/dirette/calcio/serie-a-2023/rosa/genoa-t990/
- Calvani, Opta Analyst : https://theanalyst.com/players/6283/simone-calvani/career

**Limite persistante :** ce tri ferme le premier contrôle des identifiants de l'extrait 859, pas l'audit de la liste historique 704/50/45. Les mouvements d'arrivée de l'archive 859 ne prouvent pas les enregistrements légaux ni la date réelle d'intégration à l'équipe première.

## Deuxième phase — premières mesures de performances et contexte collectif

### Limite méthodologique
Les pages de saison FBref fournissent des agrégats sur toute la saison 2023/24. Ils ne sont pas automatiquement des agrégats « après première apparition » : certains joueurs ont débuté dès la première journée, d'autres sont arrivés plus tard, et les absences/blessures changent l'exposition. Les chiffres ci-dessous sont donc des **repères de saison**, pas une mesure causale ni une extraction complète des matchs post-début. Les minutes et événements par match doivent être recalculés depuis les lignes individuelles avant certification.

### Repères saison disponibles — Serie A uniquement
| Joueur | Matchs | Titularisations | Minutes | Buts | Passes décisives | Lecture prudente |
|---|---:|---:|---:|---:|---:|---|
| Mateo Retegui | 29 | 26 | 2 216 | 7 | 2 | Volume d'utilisation élevé; sa saison inclut des absences et des périodes sans titularisation. |
| Ruslan Malinovskyi | 28 | 18 | 1 544 | 4 | 1 | Usage de rotation important; 4 buts dans les agrégats Serie A. |
| Aarón Martín | 22 | 17 | 1 376 | 0 | 1 | Volume de titularisation régulier; contribution offensive directe limitée dans ces deux indicateurs. |
| Kevin Strootman | 27 | 15 | 1 207 | 0 | 2 | Utilisation significative mais non systématiquement titulaire. |
| Junior Messias | 18 | 13 | 1 053 | 1 | 0 | Entrée tardive dans la saison; première apparition documentée le 28/09. |
| Morten Thorsby | 24 | 12 | 1 157 | 2 | 2 | Participation régulière, titularisations moins nombreuses que les apparitions. |

Source agrégée : FBref, effectif Genoa Serie A 2023/24 : https://fbref.com/en/squads/658bf2de/2023-2024/c11/Genoa-Stats-Serie-A

Ces agrégats ne donnent pas ici une valeur homogène de xG/xA pour tous les joueurs. Je ne mélange donc pas des sources ou définitions xG différentes. Les données de tirs et tirs cadrés doivent être extraites du même jeu de logs et contrôlées avant calcul.

### Contrôles individuels post-première apparition déjà visibles
- Retegui : son journal montre un but contre Lazio le 27/08, puis deux autres buts visibles contre Napoli (16/09) et Roma (28/09). La séquence ne doit pas être interprétée comme un effet du mercato sans contexte d'équipe et d'adversaire. Journal : https://fbref.com/en/players/e7695e6c/matchlogs/2023-2024/c11/summary/Mateo-Retegui-Match-Logs
- Malinovskyi : après ses débuts contre Lazio (27/08), le journal fait apparaître notamment deux buts consécutifs contre Frosinone (26/11) et Empoli (02/12), puis un but contre Atalanta (11/02). Ce sont des événements individuels observés, pas une preuve de causalité. Journal : https://fbref.com/en/players/48d5bd33/matchlogs/2023-2024/summary/Ruslan-Malinovskyi-Match-Logs
- Junior Messias : son entrée du 28/09 contre Roma dure 15 minutes et se conclut par un but; il apparaît ensuite de façon intermittente puis joue davantage en titulaire à partir de décembre. Journal : https://fbref.com/en/players/f49c4ae9/matchlogs/2023-2024/summary/Junior-Messias-Match-Logs
- Johan Vásquez : le match log indique 32 minutes le 19/08; il ne réapparaît dans le relevé Serie A affiché qu'en décembre dans les lignes consultées. Il faut vérifier l'intégralité du log et les périodes d'absence avant d'évaluer sa continuité. Journal : https://fbref.com/en/players/5eaed77a/matchlogs/2023-2024/c11/summary/Johan-Vasquez-Match-Logs
- Davide Biraschi : 90 minutes contre Fiorentina le 19/08, puis non utilisé contre Lazio; les mouvements de départ doivent être rapprochés avant de parler d'intégration durable. Journal : https://fbref.com/en/players/64cd167d/matchlogs/2023-2024/Davide-Biraschi-Match-Logs
- Pablo Galdames : 3 minutes contre Frosinone le 26/11; sa titularisation de 90 minutes contre Lazio le 05/12 est en Coppa Italia et reste exclue des statistiques Serie A. Journal : https://fbref.com/en/players/dd403465/matchlogs/2023-2024/summary/Pablo-Galdames-Millan-Match-Logs
- George Pușcaș : il joue notamment 12 minutes contre Udinese le 01/10 selon Datasport, puis des apparitions de rotation jusqu'en décembre. FBref et Datasport divergent sur certaines minutes; ne pas agréger avant résolution. Journal : https://www.datasport.it/calcio/calciatori/Puscas-George-722.html
- Vitinha : la vidéo officielle Serie A confirme ses débuts de championnat contre Empoli le 03/02/2024. La minute exacte reste à confirmer par un relevé de match primaire cohérent; les logs secondaires consultés affichent aussi une première entrée ultérieure, donc le champ minutes reste provisoire. Source officielle : https://www.youtube.com/watch?v=YWwFXBwb_Mo

### Évolution collective de Genoa — repères descriptifs
Sur l'ensemble de la Serie A 2023/24, Genoa termine 11e avec 49 points, 12 victoires, 13 nuls, 13 défaites, 45 buts marqués et 45 encaissés (1,29 point par match). Ce bilan de saison ne mesure pas à lui seul une rupture associée à une arrivée.
- Début de saison : défaite 1-4 contre Fiorentina, victoire 1-0 à Lazio, défaite 0-1 à Torino, nul 2-2 contre Napoli, défaite 0-1 à Lecce.
- Séquence suivante : victoire 4-1 contre Roma, nul 2-2 à Udinese, défaite 0-1 contre Milan, défaite 0-2 à Atalanta, victoire 1-0 contre Salernitana.
- La victoire 4-1 contre Roma intervient le même jour que la première apparition de Junior Messias, qui marque après être entré en jeu. Le résultat collectif ne peut pas être attribué à Messias seul : Genoa avait déjà marqué trois buts avant son entrée et d'autres joueurs ont contribué.
Sources calendrier/résultats : https://www.repubblica.it/sport/dirette/calcio/serie-a-2023/calendario/genoa-t990/ ; https://fbref.com/en/squads/658bf2de/2023-2024/matchlogs/c11/schedule/Genoa-Scores-and-Fixtures-Serie-A

### Conclusion intermédiaire
- Il existe des contributions individuelles nettes et observables (ex. buts de Retegui, Malinovskyi, Messias), mais les volumes de saison ne suffisent pas à isoler l'effet post-intégration.
- Les premières apparitions très courtes de Galdames et les cas Biraschi/Vásquez nécessitent un contrôle des mouvements, blessures et disponibilité.
- La comparaison collective doit être calculée en fenêtres fixes (par exemple 5 matchs avant/après chaque première apparition), avec points, buts pour/contre, différence de buts, niveau des adversaires, domicile/extérieur et entraîneur. Les fenêtres se chevauchent entre joueurs; elles ne constituent pas des expériences indépendantes.
- **Statut : recherche descriptive partielle.** Aucun entraînement, aucune écriture Neon, aucune validation KTE.



## Troisième phase — fenêtres collectives de cinq matchs autour des débuts (19/12/2026)

### Méthode exécutée par GitHub Actions
Le workflow `.github/workflows/genoa-2023-24-player-windows.yml` a exécuté le script `scripts/genoa_2023_24_player_windows.py` en lecture seule. Exécution réussie : [run 50462976944](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50462976944).

- Source des résultats : Football-Data.co.uk, fichier Italie Serie A 2023/24 (`I1.csv`).
- 38 matchs de Genoa chargés et contrôlés; aucune fixture du club manquante dans le périmètre attendu.
- 11 dates de première apparition vérifiées ont été rapprochées d'une fixture de Genoa.
- Fenêtre « avant » : les cinq matchs de Serie A de Genoa précédant strictement le match de début.
- Match de début : affiché séparément, jamais ajouté aux fenêtres avant/après.
- Fenêtre « après » : les cinq matchs de Serie A de Genoa suivant strictement le match de début.
- Pour les cinq joueurs ayant débuté le 19/08/2023 contre Fiorentina, il n'existe aucun match de Serie A de Genoa antérieur dans la saison : la fenêtre avant contient donc 0 match, sans imputation.

### Résultats agrégés
| Joueur | Début | Match de début | Avant : matchs, points, buts pour-contre, V-N-D | Après : matchs, points, buts pour-contre, V-N-D |
|---|---|---|---|---|
| Mateo Retegui | 19/08/2023 | Fiorentina (défaite) | 0, non disponible | 5, 7 pts, 7-5, 2-1-2 |
| Aarón Martín | 19/08/2023 | Fiorentina (défaite) | 0, non disponible | 5, 7 pts, 7-5, 2-1-2 |
| Morten Thorsby | 19/08/2023 | Fiorentina (défaite) | 0, non disponible | 5, 7 pts, 7-5, 2-1-2 |
| Johan Vásquez | 19/08/2023 | Fiorentina (défaite) | 0, non disponible | 5, 7 pts, 7-5, 2-1-2 |
| Davide Biraschi | 19/08/2023 | Fiorentina (défaite) | 0, non disponible | 5, 7 pts, 7-5, 2-1-2 |
| Ruslan Malinovskyi | 27/08/2023 | Lazio (victoire) | 1, 0 pt, 1-4, 0-0-1 | 5, 5 pts, 8-7, 1-2-2 |
| Kevin Strootman | 27/08/2023 | Lazio (victoire) | 1, 0 pt, 1-4, 0-0-1 | 5, 5 pts, 8-7, 1-2-2 |
| Junior Messias | 28/09/2023 | Roma (victoire) | 5, 4 pts, 4-8, 1-1-3 | 5, 4 pts, 4-7, 1-1-3 |
| George Pușcaș | 01/10/2023 | Udinese (nul) | 5, 7 pts, 7-5, 2-1-2 | 5, 6 pts, 3-5, 2-0-3 |
| Pablo Galdames | 26/11/2023 | Frosinone (défaite) | 5, 6 pts, 3-5, 2-0-3 | 5, 6 pts, 5-5, 1-3-1 |
| Vitinha | 03/02/2024 | Empoli (nul) | 5, 9 pts, 6-4, 2-3-0 | 5, 4 pts, 7-10, 1-1-3 |

Les fenêtres identiques pour plusieurs joueurs qui débutent le même jour ne sont pas des résultats individuels : elles décrivent exactement les mêmes matchs de Genoa. Les fenêtres de dates rapprochées se chevauchent également.

### Interprétation autorisée
- Les cinq matchs après le début de Retegui, Aarón Martín, Thorsby, Vásquez et Biraschi donnent collectivement 7 points et un différentiel de +2. Il n'y a pas de fenêtre avant dans la saison, donc aucune comparaison avant/après possible pour ces cinq joueurs.
- Après les débuts de Malinovskyi et Strootman, Genoa prend 5 points sur les cinq matchs suivants, contre 0 point sur le seul match de la saison précédant leur début. La fenêtre avant n'a qu'un match : elle n'est pas comparable à une fenêtre de cinq matchs.
- Pour Messias, les deux fenêtres de cinq matchs donnent chacune 4 points; les buts encaissés passent de 8 à 7. Le match de début contre Roma est isolé et exclu des deux fenêtres.
- Pour Pușcaș, Genoa passe de 7 à 6 points entre les deux fenêtres; les buts marqués passent de 7 à 3.
- Pour Galdames, les deux fenêtres donnent 6 points; le bilan passe de 3-5 à 5-5 en buts pour/contre et de 2-0-3 à 1-3-1 en victoires-nuls-défaites.
- Pour Vitinha, les cinq matchs précédents donnent 9 points et les cinq suivants 4 points; les buts encaissés passent de 4 à 10.

### Limites et décision
Ces différences ne prouvent pas un effet des joueurs. Les résultats sont ceux du club, et non les résultats lorsque le joueur était effectivement sur le terrain. Les minutes, blessures, disponibilités, force des adversaires, entraîneur, domicile/extérieur, calendrier et changements d'effectif ne sont pas contrôlés. Les fenêtres se chevauchent et ne sont pas indépendantes. Les dates de première apparition ne prouvent pas les dates légales d'enregistrement. Les périmètres source 704 et legacy 859 restent distincts.

**Statut maintenu : PARTIEL — descriptif seulement, non causal, non certifié, non autorisé pour KTE.** Aucun entraînement, aucune écriture Neon, aucun déploiement.


### Fichiers persistés dans le dépôt après exécution
- `data/research/genoa_2023_24_serie_a_match_log.csv` — 38 matchs Serie A de Genoa.
- `data/research/genoa_2023_24_five_match_windows.csv` — 11 lignes joueurs/fenêtres avant-après.
- `data/research/genoa_2023_24_five_match_windows_summary.json` — résumé de l'exécution et limites.
- Workflow réussi : https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50462976944
