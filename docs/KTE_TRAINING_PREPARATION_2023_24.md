# Kenny KTE — préparation de l'entraînement historique 2023/24

**Statut : PRÉPARATION UNIQUEMENT — ENTRAÎNEMENT BLOQUÉ**

Ce document prépare le périmètre et les contrôles d'entrée. Il n'autorise ni l'entraînement, ni une écriture Neon, ni un déploiement.

## 1. Périmètre de la première saison

| Championnat | season_id | Matchs attendus |
|---|---:|---:|
| Grèce | 362 | 240 |
| Italie | 356 | 380 |
| Turquie | 2204 | 311 |
| **Total** | | **931** |

Chaque championnat reste un modèle indépendant. Aucun mélange de profils ou de championnats.

## 2. Cible et exclusions obligatoires

- Cible d'apprentissage : Over 2.5 (`target_over_2_5`).
- `target_result` et les champs de score/résultat sont des labels ou des champs de contrôle, jamais des variables d'entrée.
- Exclure toutes les colonnes H2H, y compris les agrégats et indicateurs de provenance.
- Exclure toutes les cotes, bookmakers et variables de marché.
- Exclure les amicaux. Séparer ligues et coupes.
- Conserver les valeurs manquantes comme nulles tant qu'une méthode d'imputation n'est pas justifiée et ajustée uniquement sur le train.
- Ne jamais utiliser une statistique calculée après le coup d'envoi du match cible.

## 3. Ordre de préparation

1. Geler les trois CSV sources et leurs empreintes SHA-256.
2. Reconstituer, pour chaque ligne, l'heure de coup d'envoi et la date/heure de disponibilité de chaque variable.
3. Réutiliser les audits temporels antérieurs lorsqu'ils couvrent exactement la même source, la même variable, la même saison et la même méthode de collecte. Un audit général ne certifie pas automatiquement un nouveau champ ou un nouvel instantané.
4. Construire une matrice de certification par feature : source, champ brut, transformation, horodatage disponible, marge avant coup d'envoi, preuve, décision (admis/exclu/en attente).
5. Écarter les features sans preuve pré-match. Ne pas remplacer les valeurs absentes par des valeurs futures ou post-match.
6. Vérifier les splits chronologiques sans mélange aléatoire : train antérieur, validation ultérieure, test final ultérieur. Aucun événement ni aucune période ne doit traverser les frontières.
7. Ajuster toute imputation, normalisation, sélection de variables ou calibration sur le seul train, puis appliquer sans réajustement à validation/test.
8. Générer un rapport de certification et le faire examiner avant toute exécution d'entraînement.

## 4. Réutilisation des audits temporels antérieurs

Les audits déjà réalisés doivent être récupérés et référencés, pas recommencés inutilement. Pour chaque audit, consigner son identifiant/run, commit, périmètre de données, features couvertes, marge temporelle, résultat et exclusions. Si la preuve correspond exactement au champ et à la source actuels, la réutiliser. Sinon, marquer uniquement l'élément non couvert comme « à certifier ».

## 5. Contrôles de sortie obligatoires avant entraînement

- 931 lignes attendues, IDs uniques et saison exacte par championnat.
- Zéro feature H2H et zéro feature de cotes/marché.
- Zéro amical et aucune confusion ligue/coupe.
- Toutes les features d'entrée ont une preuve de disponibilité pré-match applicable à chaque match.
- Splits strictement chronologiques et sans fuite entre train/validation/test.
- Labels Over 2.5 valides et construits indépendamment des features.
- Rapport reproductible : commit, empreintes SHA-256, exclusions, volumes par split et par phase de saison.
- Trois modèles séparés, un par championnat.

## 6. Blocages explicites

Tant que le statut temporel des features et les splits ne sont pas certifiés :
- ne pas lancer de fit, même « exploratoire » ;
- ne pas écrire dans Neon ;
- ne pas déployer ;
- ne pas présenter les résultats comme une performance validée.

Le workflow actuel `kte-first-season-exploratory.yml` reste un validateur de données uniquement. Il ne doit pas être renommé ou présenté comme un workflow d'entraînement. Le run #4 (49270615038) a validé la structure du lot, pas sa certification temporelle ni un modèle.

**Statut final de cette préparation : READY_FOR_CERTIFICATION_REVIEW — NOT_READY_FOR_TRAINING.**
