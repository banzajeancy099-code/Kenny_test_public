# Registres transversaux du mercato italien

Produits par le workflow GitHub Actions de récupération des artefacts existants.

- `transfer_occurrences.csv` : toutes les occurrences et leur provenance.
- `transfers_unique.csv` : vue dédoublonnée à clé composite, sans suppression des occurrences sources.
- `source_manifest.csv` : identifiants, tailles et SHA-256 des archives GitHub téléchargées.
- `italy_mercato_evidence.jsonl.gz` : justificatifs filtrés, compressés pour rester sous la limite GitHub.
- `summary.json` : volumes et limites.
- `recovery_errors.csv` : erreurs de récupération/lecture.

Les montants, frais, valeurs marchandes, dépenses, recettes et salaires sont exclus récursivement des dérivés. Les dates restent des dates déclarées par le fournisseur, sans certification automatique de date effective. Les snapshots d'effectifs, annonces officielles, mandats FIGC et transferts sont des catégories distinctes et ne prouvent pas à eux seuls une affiliation historique. Aucune preuve H-3 n'est accordée par ce registre.

Les archives sources GitHub restent immuables. Aucun entraînement, écriture Neon, déploiement, collecte API additionnelle ou promotion de production n'est effectué.
