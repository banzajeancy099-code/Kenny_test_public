# Kenny — architecture des cinq sous-moteurs

Statut global : `ARCHITECTURE_CREATED; ONLY_KPE_DESCRIPTIVE_AND_KVE_STRUCTURAL_AUDIT_EXIST`

## Séparation des responsabilités

| Sous-moteur | Responsabilité | Entrées principales | Sorties attendues |
|---|---|---|---|
| KPE | Évaluation individuelle | Apparitions, statistiques joueur, poste et rôle prouvé | Profils individuels, forces/faiblesses, couverture |
| KTE | Apprentissage du comportement collectif | Matchs historiques chronologiques, compétition, étape de saison, informations pré-coup d'envoi | Profils d'équipe et comportements par étape |
| KAE | Analyse quotidienne des matchs | Rencontre, contexte actuel horodaté, disponibilités, compositions confirmées | Scénarios, contexte, incertitude |
| KME | Mercato et adaptation | Transfert daté, données avant/après, observations équipe et joueur | Chronologie mercato, adaptation, évolution collective |
| KVE | Vérification transversale | Audits de données, provenance, rapports moteurs et validations | Blocages, preuves, statut de fiabilité |

## Règles d'isolation

- Chaque sous-moteur possède son propre package, son contrat et ses entrées/sorties.
- Le registre central ne fait que découvrir les moteurs ; il ne fusionne pas leurs modèles.
- KTE (apprentissage historique des équipes) et KAE (analyse quotidienne des matchs) ont des fonctions distinctes.
- KME sépare l'événement mercato, l'impact du joueur après son arrivée et l'évolution de l'équipe.
- KVE est en lecture seule. Il ne corrige pas silencieusement les sources et ne certifie pas un modèle sur la seule base d'un workflow réussi.
- Aucun modèle, poids, score ou résultat n'est inventé lorsqu'il manque des données ou une validation.

## Statuts actuels

- KPE : moteur descriptif existant exposé par une façade ; expérimental, non certifié.
- KTE : structure et contrôle d'entrée créés ; apprentissage non implémenté.
- KAE : structure et contrôle d'entrée créés ; analyse quotidienne non implémentée.
- KME : structure et contrôle d'entrée créés ; analyse d'adaptation non implémentée.
- KVE : audit structurel basique des rapports implémenté ; certification sémantique et validation des modèles non implémentées.

## Garde-fous globaux

Aucune cote, aucun H2H, aucun match amical, aucune imputation silencieuse, aucune écriture Neon et aucun entraînement de production. Les features historiques de KTE doivent être disponibles avant le coup d'envoi. Les modèles de championnats restent indépendants.
