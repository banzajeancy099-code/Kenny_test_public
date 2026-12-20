# KTE — Port du moteur individuel KPE

Statut : `PORTÉ DANS KTE — CALIBRATION HIÉRARCHIQUE IMPLÉMENTÉE, VALIDATION AUTOMATISÉE À CONFIRMER`

## Pourquoi

KTE possédait déjà une passerelle historique Genoa vers ses variables pré-match, mais ne contenait pas le moteur descriptif individuel complet de KPE. Ce port ajoute cette capacité dans le paquet `kenny.kte`, sans dépendance d'exécution vers la branche KPE.

## Modules ajoutés

- `src/kenny/kte/player_evaluation.py` : profils joueurs, statistiques par match et saison, totaux observés, per-90, taux avec dénominateurs explicites, couverture, stabilité descriptive et contrôles qualité.
- `src/kenny/kte/player_role_taxonomy.py` : famille de poste, poste spécialisé et rôle tactique séparés ; résolution pondérée par minutes ; gabarits d'indicateurs par poste.
- `src/kenny/kte/player_calibration.py` : rattachement des percentiles expérimentaux par identifiant joueur, équipe, saison et famille de poste.
- `src/kenny/kte/player_cohort_calibration.py` : recalcul générique des percentiles leave-one-player-out à partir des profils KTE, sans hypothèse Genoa ni nombre fixe de lignes.
- `src/kenny/kte/player_engine.py` : façade qui peut produire les profils seuls, construire une calibration de cohorte ou rattacher un rapport de calibration existant.
- `src/kenny/kte/player_engine.py` : façade KTE pour exécuter le rapport et, facultativement, rattacher une calibration.
- `tests/test_kte_player_evaluation.py` : tests de calcul per-90, taux, nulls, doublons et taxonomie.
- `.github/workflows/kte-player-engine-tests.yml` : exécution des tests ciblés sur les changements de ces modules.

## Capacités reproduites

1. Profil individuel et historique match par match.
2. Minutes, titularisations, statistiques observées, totaux de saison et indicateurs par 90 minutes.
3. Taux de passes, duels, duels aériens et arrêts seulement si numérateur et dénominateur sont valides.
4. Couverture par métrique, nombre de matchs observés et nulls conservés.
5. Contrôles d'identifiants, doublons, minutes invalides, joueurs inconnus et statistiques sans apparition.
6. Famille de poste, poste spécialisé et rôle tactique séparés ; les codes génériques G/D/M/F ne sont pas transformés en rôles tactiques.
7. Profils d'indicateurs adaptés au poste et régularité match par match avec seuil minimal d'observations.
8. Calcul optionnel de percentiles empiriques leave-one-player-out avec hiérarchie rôle tactique → poste spécialisé → famille de poste, puis attachement au profil joueur.

## Limites à ne pas masquer

- Le rapport individuel est descriptif : les gabarits de poste ne sont pas des poids appris.
- Les percentiles sont relatifs à la cohorte de référence, pas une note absolue, une probabilité ou une prédiction.
- Le minimum de quatre pairs par métrique et les dimensions multi-indicateurs limitent fortement les petits groupes. Le calcul générique utilise quatre autres joueurs par métrique par défaut.
- La calibration calculée sur une seule équipe/saison reste une comparaison interne étroite ; elle ne constitue pas une norme générale de Serie A.
- La résolution du poste spécialisé dans KTE utilise 60 % des minutes jouées et exige un gagnant unique. Le seuil de 50 % du script KPE expérimental historique concernait une autre décision de regroupement ; il n'est pas repris comme règle de résolution du poste dans KTE.
- Les rôles tactiques exigent une preuve au niveau du match. Les codes D/G/M/F seuls ne suffisent pas.
- Les indicateurs per90 et taux d'efficacité exigent désormais 80 % de couverture et au moins 3 observations. Les totaux observés restent visibles séparément ; les valeurs absentes ne sont jamais remplacées par zéro.
- La calibration exclut les métriques qui ne satisfont pas ces seuils. La calibration hiérarchique par rôle tactique, poste spécialisé puis famille est implémentée mais reste expérimentale ; elle doit être validée sur une cohorte multi-clubs avant usage général.
- Les données Bzzoiro déjà archivées restent distinctes des données KTE ; ce port n'effectue aucun nouvel appel API.

## Intégration avec les features pré-match KTE

La passerelle `build_kte_genoa_player_bridge_v2.py` continue de produire les snapshots individuels strictement antérieurs au match cible. Le module de profils décrit les joueurs à partir des apparitions fournies ; il ne doit pas être alimenté avec les statistiques du match cible pour fabriquer des prédicteurs pré-match.

La couche collective KTE existante agrège les joueurs actifs et conserve les métriques nulles lorsque la couverture n'est pas complète. Ce port ne remplace pas cette logique et ne remplit pas les autres clubs avec les données Genoa.

## Garde-fous

Aucune cote, aucun H2H, aucun match amical, aucune imputation, aucune écriture Neon, aucun appel Bzzoiro, aucun entraînement KTE et aucun déploiement ne sont exécutés par ce port. L'ordre chronologique et l'exclusion des informations postérieures au match cible restent obligatoires.

## Règles de couverture et calibration

- Une statistique brute reste affichée comme total observé, avec son nombre d'observations et sa couverture.
- Une métrique insuffisamment couverte ne produit ni taux per90 ni percentile de cohorte.
- Seuil minimal actuel : 80 % de couverture et 3 matchs observés par métrique.
- Le percentile est leave-one-player-out et sélectionne, métrique par métrique, le niveau le plus précis disposant d’au moins quatre autres joueurs valides : rôle tactique, puis poste spécialisé, puis famille. Le niveau effectivement utilisé et le nombre de pairs sont enregistrés pour chaque métrique.
- Les postes spécialisés et rôles tactiques sont conservés dans le profil ; aucun rôle tactique n'est inféré à partir d'un simple code de famille.

## Validation

Le workflow ciblé `kte-player-engine-tests.yml` doit réussir sur le dernier commit avant que le port soit considéré comme testé. Même après réussite, le port technique ne certifie ni la sémantique de chaque statistique source, ni la calibration multi-équipes/saisons, ni un modèle de prédiction.
