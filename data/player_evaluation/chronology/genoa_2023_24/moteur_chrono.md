# Moteur chronologique — Genoa — Serie A 2023/24

- **Club :** Genoa
- **Identifiant équipe :** 59
- **Championnat :** Serie A (competition/league ID 4)
- **Saison :** 2023/24
- **Périmètre :** récit historique du club, match après match, à partir des archives KPE/KTE disponibles.
- **Statut de ce document :** état des capacités et plan de complétion. Ce document ne prétend pas qu'un récit automatique complet a déjà été généré.

## 1. Niveau actuel de Kenny

**Niveau global : intermédiaire — histoire statistique partiellement reconstructible, récit complet non certifié.**

Kenny dispose d'une base suffisante pour décrire l'effectif observé, la participation des joueurs et plusieurs évolutions individuelles au fil de la saison. Il dispose aussi d'une reconstruction historique pré-match et d'une première agrégation collective candidate.

En revanche, Kenny ne peut pas encore raconter toute l'histoire du Genoa avec une explication tactique et causale fiable. Les lacunes de couverture, les rôles tactiques non attribués, le mercato dont certaines dates restent à confirmer et l'absence d'une validation narrative complète limitent le récit.

| Dimension narrative | Niveau | Ce que Kenny peut dire aujourd'hui |
|---|---|---|
| Identité et calendrier de la saison | Élevé | Identifier les 38 rencontres de Serie A, les adversaires, les dates et le statut domicile/extérieur. |
| Composition de l'effectif observé | Élevé | Décrire les 41 joueurs présents dans l'archive joueur-match. |
| Participation | Élevé, avec réserve | Distinguer 578 lignes avec minutes positives et 280 lignes à zéro minute dans l'archive. |
| Joueurs sans minute sur la saison | Élevé, limité à l'archive | Identifier les sept joueurs recensés à zéro minute sur toute la saison dans les données auditées. |
| Statistiques individuelles | Partiel | Décrire les métriques réellement présentes et leur couverture, sans transformer les champs absents en zéros. |
| Évolution individuelle dans le temps | Partiel | Reconstituer des tendances à partir des snapshots pré-match et des historiques disponibles. |
| Effet du mercato | Insuffisant pour conclure | Rapprocher des mouvements et des joueurs, mais pas attribuer automatiquement une amélioration ou une baisse à un transfert. |
| Évolution collective du Genoa | Partiel | Utiliser sept variables KPE candidates sur 37 matchs; le premier match reste incomplet. |
| Explication tactique | Non certifiée | Les rôles tactiques ne sont pas suffisamment établis pour raconter avec certitude les changements de système ou de comportement. |
| Récit complet des 38 journées | À construire | Les données existent en partie, mais la génération, la vérification et la validation du récit complet restent à faire. |

## 2. Base de données disponible

### 2.1 Archive joueur-match

- 38 matchs de championnat.
- 858 lignes joueur-match normalisées.
- 41 joueurs distincts.
- 0 identifiant joueur manquant dans l'audit de référence.
- 0 doublon joueur-match dans l'audit de référence.
- 858/858 lignes rapprochées avec les rencontres du club.
- 19 matchs à domicile et 19 à l'extérieur.
- 578 lignes avec minutes positives.
- 280 lignes à zéro minute.
- Sept joueurs à zéro minute sur l'ensemble de la saison dans l'archive auditée.

Les sept joueurs recensés à zéro minute sur toute la saison sont : Faroukou Cissé, Léandre Kuavita, Massimo Coda, Mattia Aramu, Riccardo Arboscello, Simone Calvani et Tommaso Pittino. Cette conclusion décrit l'archive disponible; elle ne prouve pas à elle seule leur statut contractuel ou leur absence de toute activité dans d'autres compétitions.

### 2.2 Couverture corrigée des métriques

L'audit hors ligne de l'archive brute Bzzoiro v2 a révélé un défaut d'alias dans le CSV initial : plusieurs clés natives (goal_assist, key_pass, total_pass, accurate_pass, total_tackle, interception, etc.) n'étaient pas reconnues par le normaliseur. Les champs existaient dans les réponses brutes, mais le CSV initial les avait exportés comme null. Les taux ci-dessous remplacent donc les anciennes valeurs de couverture du CSV.

| Métrique | Lignes renseignées | Couverture |
|---|---:|---:|
| Minutes | 858 | 100 % |
| Rating fournisseur | 559 | 65,2 % |
| BSD rating (distinct) | 542 | 63,2 % |
| Buts | 858 | 100 % |
| Passes décisives | 858 | 100 % |
| Tirs | 858 | 100 % |
| Tirs cadrés | 858 | 100 % |
| Passes clés | 858 | 100 % |
| Passes totales | 858 | 100 % |
| Passes réussies | 858 | 100 % |
| Tacles | 858 | 100 % |
| Interceptions | 858 | 100 % |
| Dégagements | 858 | 100 % |
| Récupérations | 858 | 100 % |
| xG joueur | 313 | 36,5 % |
| xA joueur | 564 | 65,7 % |
| xGOT joueur | 263 | 30,7 % |

Les 858 lignes ont des minutes renseignées : 578 avec minutes positives et 280 à zéro. Un zéro est une valeur observée, pas un champ manquant. Une valeur non-null peut également être zéro; le taux de couverture ne mesure donc pas la fréquence réelle de l'événement.

Les métriques centrales (passes totales, passes réussies, tacles, interceptions, dégagements, récupérations, tirs, tirs cadrés, fautes et cartons) ont été réconciliées avec les totaux d'équipe Bzzoiro pour chacun des 38 matchs : 11 métriques × 38 matchs, 418 correspondances exactes.

Les champs xG/xA/xGOT et les ratings restent partiellement couverts. Les valeurs issues des stats joueur et celles du shotmap sont conservées comme familles de sources distinctes. Les dribbles, les blocks génériques et les duels au sol restent sous réserve sémantique; aucun champ ambigu n'est renommé par supposition. Les nulls réels restent null.

### 2.3 Évaluation KPE

- 30 joueurs sur 41 ont obtenu un score KPE expérimental.
- 11 joueurs n'ont pas été scorés, en raison d'une couverture ou d'informations de rôle insuffisantes.
- Les scores sont descriptifs et expérimentaux; ils ne constituent pas une évaluation certifiée de la valeur sportive des joueurs.
- Ces scores ne sont pas validés par le présent audit de normalisation; ils doivent être recalculés à partir du CSV corrigé avant toute certification KPE.
- Les catégories de poste observées peuvent varier d'une feuille de match à l'autre. Il faut conserver ces observations et ne pas inventer un rôle tactique.

## 3. Ce que la chronologie pré-match permet déjà

La reconstruction du Genoa a produit :

- 1 277 snapshots individuels pré-match;
- 41 joueurs distincts;
- 504 comparaisons exactes avec des valeurs KTE existantes;
- aucune divergence sur ces 504 comparaisons.

Cette concordance valide uniquement les champs et comparaisons effectués. Elle ne certifie pas automatiquement toutes les variables ni toute la chronologie des sources.

Pour chaque rencontre cible, l'historique doit être limité aux matchs terminés avant son coup d'envoi. La performance du match cible et toute information future sont exclues. Les agrégats de saison et de forme récente doivent être recalculés à la date de coupure de chaque rencontre.

## 4. Ce que Kenny peut raconter dès maintenant

À partir des éléments audités, Kenny peut produire un premier récit descriptif comprenant :

1. **Le point de départ :** le calendrier du Genoa, les 19 matchs à domicile et les 19 à l'extérieur, ainsi que les joueurs observés dans l'archive.
2. **La rotation :** les joueurs ayant des minutes positives, les présences sans minute et les joueurs sans minute observée sur l'ensemble de la saison.
3. **Les trajectoires individuelles disponibles :** les changements de participation et les évolutions des métriques effectivement renseignées.
4. **Les instantanés avant match :** ce que l'historique du club et de chaque joueur permettait de savoir avant chaque rencontre, sans utiliser le résultat ou les statistiques du match cible.
5. **Les indicateurs collectifs disponibles :** les variables KPE candidates calculables pour les rencontres couvertes, avec leurs limites.

Ce récit doit rester factuel. Kenny peut signaler qu'une participation ou une statistique augmente ou diminue dans les données; il ne doit pas en déduire seul une cause, une blessure, une décision de l'entraîneur, une amélioration du niveau ou un effet du mercato.

## 5. Agrégation collective et limite actuelle

L'agrégation du pilote a produit 38 lignes de match et 97 variables candidates. La couverture connue est faible pour certaines métriques :

- xG : 8 matchs sur 38;
- xA saison : 14 matchs sur 38;
- xA recent5 : 15 matchs sur 38.

La première matrice compacte candidate contient 380 matchs et 113 colonnes. Sept variables KPE du Genoa sont renseignées sur 37 des 38 matchs du club; le match d'ouverture reste incomplet faute d'historique antérieur. Les 342 lignes des autres clubs conservent ces variables à null.

Les sept variables candidates sont :

- `kpe_genoa_season_goals_per90`
- `kpe_genoa_season_assists_per90`
- `kpe_genoa_season_passes_completed_per90`
- `kpe_genoa_season_tackles_won_per90`
- `kpe_genoa_season_clearances_per90`
- `kpe_genoa_recent5_goals_per90`
- `kpe_genoa_recent5_tackles_won_per90`

Cette matrice est candidate; elle ne signifie pas que ces variables sont certifiées pour tous les clubs ni qu'un nouvel entraînement KTE a été réalisé. Les 37 observations complètes du Genoa étaient insuffisantes pour entraîner de façon robuste le modèle avec les 21 variables envisagées.

## 6. Travail restant pour raconter toute la saison

### Priorité 1 — Produire la chronologie vérifiable des 38 journées

- Construire une fiche par match, dans l'ordre chronologique.
- Pour chaque fiche, séparer clairement : informations connues avant le coup d'envoi, observations historiques des joueurs, données du match terminé et informations ajoutées ultérieurement.
- Afficher l'effectif disponible dans l'archive, les joueurs avec minutes positives et les joueurs sans minute observée.
- Présenter les évolutions individuelles avec les valeurs et leur couverture.
- Relier chaque phrase importante à des lignes, identifiants de match ou sources archivées.
- Signaler explicitement les matchs et métriques incomplets.

### Priorité 2 — Compléter et certifier les données individuelles

- Auditer les 280 lignes à zéro minute pour distinguer présence sur feuille, absence de participation et éventuelles limites de collecte.
- Vérifier les métriques manquantes et leur sémantique auprès de la source d'origine.
- Établir la couverture par joueur, par match et par métrique.
- Ne pas remplir les valeurs nulles par zéro.
- Ne pas mélanger des fournisseurs ou définitions de xG, xA et ratings comme s'ils étaient équivalents.
- Conserver les changements de poste observés; attribuer un rôle tactique uniquement avec des éléments suffisants.

### Priorité 3 — Terminer le récit du mercato et des trajectoires

- Rapprocher chaque arrivée et chaque départ du joueur correspondant.
- Vérifier les dates effectives et les périodes d'appartenance au club.
- Distinguer transfert permanent, prêt, retour de prêt et mouvement interne.
- Comparer les périodes avant/après mouvement sans attribuer automatiquement un effet causal au transfert.
- Garder séparées les observations confirmées, secondaires et non résolues.

### Priorité 4 — Expliquer l'évolution collective

- Consolider les agrégats saison et recent5 pour chaque match.
- Documenter la couverture des sept variables compactes et des autres variables candidates.
- Compléter les statistiques collectives manquantes seulement si une source admissible et une disponibilité temporelle pré-match sont démontrées.
- Ajouter les indicateurs de style de jeu ou de comportement collectif uniquement après définition, preuve et validation.
- Ne pas raconter un changement tactique sur la seule base d'un changement de poste déclaré.

### Priorité 5 — Générer et contrôler le récit complet

- Générer un récit chronologique complet, de la première à la dernière journée.
- Séparer faits observés, tendances statistiques, hypothèses et inconnues.
- Faire contrôler automatiquement les dates, identifiants, valeurs et références cités dans le récit.
- Vérifier qu'aucune statistique du match cible n'est utilisée dans le paragraphe « avant-match ».
- Faire relire le récit par rapport aux archives sources et corriger toute affirmation non soutenue.
- Publier un statut de complétude par section et par match.

## 7. Structure attendue du récit final

Le récit final du Genoa 2023/24 devra suivre cette structure :

1. **Avant la saison :** effectif de départ, mouvements documentés et limites des données de mercato.
2. **Début de saison :** situation observable au départ et premières rotations.
3. **Première partie :** évolution des participations, des performances disponibles et de la forme récente.
4. **Mercato hivernal :** arrivées, départs, retours de prêt et changements d'effectif documentés.
5. **Deuxième partie :** nouvelles trajectoires individuelles et évolution des indicateurs collectifs.
6. **Fin de saison :** état des joueurs et du collectif à la dernière journée.
7. **Bilan :** ce que les données démontrent, ce qu'elles suggèrent et ce qu'elles ne permettent pas de conclure.

## 8. Règles de vérité et de sécurité des données

- Aucune cote, aucun H2H, aucun match amical.
- Aucune fuite temporelle : les informations d'un match cible ne peuvent pas expliquer son propre résultat dans une analyse pré-match.
- Aucune statistique post-match utilisée comme prédicteur pré-match sans preuve de disponibilité antérieure.
- Les valeurs manquantes restent nulles; aucune imputation silencieuse.
- Une source fiable n'est pas automatiquement une donnée sémantiquement certifiée.
- Ne pas confondre corrélation, évolution statistique et causalité.
- Ne pas présenter un score expérimental comme une vérité sportive.
- Ne pas lancer de nouvel entraînement KTE, écrire dans Neon ou déployer sans validation et autorisation explicites.
- Conserver les fichiers, commits, workflows, artefacts et rapports permettant de reproduire chaque conclusion.

## 9. Critères pour déclarer le récit complet

Le récit Genoa 2023/24 ne pourra passer au statut **COMPLET ET AUDITÉ** que lorsque :

- les 38 matchs ont chacun une fiche chronologique vérifiée;
- les données joueur-match, effectifs et mouvements utilisés sont traçables;
- les couvertures et valeurs manquantes sont visibles;
- les agrégats sont recalculables et strictement pré-match lorsqu'ils sont présentés comme tels;
- les conclusions individuelles et collectives sont soutenues par des observations;
- les rôles tactiques et explications causales non prouvés sont exclus ou clairement étiquetés comme hypothèses;
- le récit généré a été relu contre les sources et ne contient aucune affirmation non vérifiée.

**Statut actuel : PARTIEL — base historique solide, narration complète et validation finale à terminer.**

## 10. Références internes du pilote

- Procédure reproductible : `procedures.md`.
- Archive normalisée : `normalized/player_match_metrics_corrected.csv`.
- Snapshots pré-match : `scripts/build_kte_genoa_player_bridge_v2.py`.
- Agrégats collectifs : `scripts/build_kte_genoa_player_features.py`.
- Matrice compacte : `scripts/build_kte_genoa_compact_training_matrix.py`.
- Rapport de procédure et résultats : sections Genoa de `procedures.md` et les audits associés dans `data/player_evaluation/audits/`.

Les chemins et résultats ci-dessus décrivent les artefacts du pilote déjà documentés. Toute nouvelle génération du récit doit ajouter son propre identifiant d'exécution, ses fichiers de sortie et son rapport de validation.
