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

## 3. Récupération des audits antérieurs — résultat de la vérification

Les sources consultées ont permis de retrouver des règles et du code de séparation temporelle, mais pas une preuve d'audit achevé avec marge de trois heures et horodatages de disponibilité par feature pour les 931 matchs.

### Éléments retrouvés

- `kenny_training/validation/temporal_split.py` dans `Kenny_football_v4` : séparation chronologique sur dates distinctes, ratio par défaut 70/30, groupes par match, aucune date partagée entre train et test. C'est un mécanisme de split, pas une validation de la disponibilité pré-match des variables.
- `kenny_training/validation/dataset_checks.py` : contrôle des identifiants et dates, sans preuve de timestamp de disponibilité des features.
- `kenny_training/validation/pipeline.py` : exécute le contrôle qualité avant le split, sans certifier les sources ni les horodatages des features.
- Les audits historiques Neon de `k_team_matches` (54 260 lignes, 27 134 matchs, 3 484 équipes) sont des audits de contenu/couverture. Ils ne prouvent pas à eux seuls qu'une feature était connue avant le coup d'envoi.
- Les conversations retrouvées de novembre/décembre établissent les exigences anti-fuite et des risques identifiés (classements courants, statistiques d'équipe sans date limite, météo/compositions/arbitres, statistiques post-match). Elles ne fournissent pas ici un rapport exécutable établissant la marge de trois heures pour le lot actuel.

### Portée non démontrée

- Aucun identifiant de run ni rapport d'audit temporel complet avec preuve de marge de trois heures n'a été retrouvé dans les fichiers du dépôt consultés.
- Aucune matrice acceptant/rejetant chaque feature avec timestamp de publication n'a été retrouvée pour les saisons/compétitions de ce lot.
- Aucune preuve retrouvée ne relie explicitement ces audits aux 240 matchs grecs (362), 380 italiens (356) et 311 turcs (2204).
- Le split par date existant ne remplace pas cette preuve : il évite certains mélanges train/test, mais ne détecte pas une variable calculée après le match cible.

**Décision :** ne pas refaire les contrôles historiques déjà réalisés. Les règles et mécanismes retrouvés sont réutilisables comme références. En revanche, faute de rapport et de correspondance exacte démontrés, ils ne peuvent pas être déclarés comme certification du lot 931.

## 4. Ordre de préparation

1. Geler les trois CSV sources et leurs empreintes SHA-256.
2. Associer les rapports antérieurs à leurs identifiants de run, commits, source, saison et features couvertes dès qu'ils sont retrouvés.
3. Réutiliser une preuve antérieure seulement si elle couvre exactement la même source, variable, transformation, saison et méthode de collecte.
4. Pour les seuls champs non couverts, construire une matrice : source, champ brut, transformation, horodatage disponible, marge avant coup d'envoi, preuve, décision (admis/exclu/en attente).
5. Écarter les features sans preuve pré-match. Ne pas remplacer les valeurs absentes par des valeurs futures ou post-match.
6. Vérifier les splits chronologiques sans mélange aléatoire : train antérieur, validation ultérieure, test final ultérieur. Aucun événement ni aucune période ne doit traverser les frontières.
7. Ajuster toute imputation, normalisation, sélection de variables ou calibration sur le seul train, puis appliquer sans réajustement à validation/test.
8. Générer un rapport de certification et le faire examiner avant toute exécution d'entraînement.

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

**Statut final : READY_FOR_CERTIFICATION_REVIEW — NOT_READY_FOR_TRAINING.**


## 7. Correction du script exploratoire et nouveau préflight fail-closed

Le script historique `scripts/train_first_season_exploratory.py` a été retiré : il entraînait et évaluait le même ensemble de matchs, utilisait `target_result` (1/N/2) au lieu de `target_over_2_5`, et n'établissait pas la disponibilité pré-match des variables. Son exécution doit maintenant s'arrêter sans ajuster de modèle.

Le remplacement est `scripts/kte_training_preflight.py`. Il ne fait aucun `fit()` et ne calcule aucune performance prédictive. Il :
- vérifie que `target_over_2_5` est binaire et correspond exactement à la somme des buts finaux strictement supérieure à 2 ;
- prépare trois partitions disjointes et chronologiques, en regroupant les matchs d'une même date : 60 % des dates les plus anciennes pour train, 20 % suivantes pour validation, dernières dates pour test ;
- exige un fichier de preuves par variable et par match, avec horodatage de disponibilité, source, référence de preuve et indicateur de certification ;
- rejette les preuves sans marge minimale de trois heures avant le coup d'envoi ;
- garde l'état de certification à `NOT_CERTIFIED_UNTIL_INDEPENDENT_REVIEW`, car la présence d'une référence ne prouve pas que son contenu a été vérifié indépendamment ;
- produit des statistiques rétrospectives du championnat et des clubs par phase de saison, exclusivement à partir des résultats finaux. Ces statistiques sont une mémoire descriptive, jamais des prédicteurs pré-match ni des explications causales.

### Registre canonique de preuves `--evidence`

Le préflight et l'audit temporel utilisent désormais le même schéma plat. Le registre contient les variables attendues et une ligne de preuve par match, variable, rôle et source :

```json
{
  "schema_version": 1,
  "expected_features": ["home_form"],
  "evidence": [
    {
      "evidence_id": "proof-unique-001",
      "event_id": "EVENT_ID",
      "feature_name": "home_form",
      "role": "pre_match_feature",
      "source": "source-auditee",
      "evidence_ref": "URL-ou-identifiant-de-document-verifiable",
      "available_at": "2023-08-01T10:00:00Z",
      "observed_at": "2023-08-01T10:05:00Z",
      "certified": false
    }
  ]
}
```

Champs obligatoires : `evidence_id`, `event_id`, `feature_name`, `role`, `source`, `evidence_ref`, `available_at`, `observed_at`, `certified`. Les deux timestamps doivent être timezone-aware. `observed_at` ne peut pas être postérieur à `available_at`. Pour `retrospective_fact`, ajouter `source_match_id` et `source_match_kickoff_utc`; le match source doit précéder le match cible. Les rôles de prédicteur autorisés sont `pre_match_feature` et `retrospective_fact`; une cible post-match reste exclusivement `target_label` dans l'audit temporel et ne peut pas figurer dans `expected_features`.

Le préflight vérifie l'absence de preuves manquantes, les identifiants uniques, les références renseignées, la cohérence des horodatages et la limite `available_at <= kickoff_utc - 3 heures`. Il ne vérifie pas lui-même le contenu externe pointé par `evidence_ref` : `evidence_refs_independently_verified` reste toujours `false` et le statut n'autorise jamais l'entraînement.

Exemple de commande de contrôle (aucun entraînement) :
```bash
python scripts/kte_training_preflight.py \
  --input training_dataset.csv \
  --evidence pre_match_evidence.json \
  --season 362 \
  --output kte_preflight_report.json
```

## 8. Correction du jeu de données canonique — 15 décembre 2026

La récupération directe des trois artefacts sources privés GitHub Actions a confirmé que chaque archive source contient deux matrices distinctes :
- `training_dataset.csv` : données originales, avec les valeurs manquantes conservées ;
- `training_dataset_model.csv` : matrice pré-imputée, même si l'imputation a été ajustée sur le split train.

Le premier bundle public avait sélectionné `training_dataset_model.csv`. Cela masquait les valeurs manquantes dans l'audit structurel et ne respectait pas le principe de conserver les nulls pendant la certification.

**Correction :** le générateur utilise désormais uniquement `training_dataset.csv`, retire les colonnes H2H, conserve les cellules vides et documente explicitement `imputation_applied=false`. La matrice pré-imputée n'est plus incluse dans le bundle canonique. Le validateur et l'audit collectif attendent désormais `training_dataset.csv`.

Les archives sources retrouvées ne contiennent aucun horodatage indépendant de publication, de disponibilité ou de récupération par feature et par match. Leur champ `temporal_cutoff` contient uniquement la chaîne `prior_results_available_at_least_3h_before_kickoff`. Cette chaîne est une assertion textuelle, pas un timestamp. La date limite réelle doit être calculée séparément à partir de `kickoff_utc - 3 heures`, puis comparée à un véritable `available_at` issu d'une preuve vérifiable.

Les trois artefacts sources sont accessibles en lecture dans le dépôt privé `Kenny_football_v4`; leurs identifiants sont respectivement 16506505694 (Grèce), 16505049568 (Italie) et 16505505500 (Turquie). Leur présence permet de reconstruire le bundle brut, mais ne certifie toujours aucune feature pré-match.

**Statut : données brutes récupérées et génération corrigée dans le dépôt de test ; bundle corrigé à reconstruire et valider ; certification temporelle et entraînement toujours bloqués.**

**Décision actuelle : ENTRAÎNEMENT TOUJOURS BLOQUÉ.** Les fichiers 2023/24 actuellement présents ne contiennent pas les preuves indépendantes de disponibilité par variable et par match. Le split chronologique est préparé, mais aucun modèle ne peut être ajusté ni évalué tant que les preuves ne sont pas vérifiées et qu'une autorisation explicite n'est pas donnée.
