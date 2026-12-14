# Préparation du mercato KTE — saison 2023/24

## Statut

**PREPARATION_ONLY_NOT_CERTIFIED** — ce registre prépare le contexte mercato. Il ne déclenche aucun entraînement, aucune écriture Neon, aucun déploiement ni aucune intégration en production.

## Périmètre retenu

| Championnat | Clubs couverts | Arrivées | Départs | Mouvements |
|---|---:|---:|---:|---:|
| Grèce — Super League 1 | 14 | 303 | 302 | 605 |
| Italie — Serie A | 20 | 704 | 723 | 1 427 |
| Turquie — 1. Lig | 18 | 580 | 592 | 1 172 |
| **Total** | **52** | **1 587** | **1 617** | **3 204** |

## Champs conservés

- Saison, championnat, club concerné et identifiant du club
- Sens du mouvement : arrivée ou départ
- Identifiant et nom du joueur
- Poste, âge et nationalités
- Autre club tel que rapporté par la source
- Statut de prêt lorsqu'il est connu (true, false ou null)

## Champs volontairement exclus

- Dates de transfert : non recherchées, non nécessaires à cette étape
- Montants et frais de transfert : exclus du registre et de tout usage modèle
- Cotes, bookmakers et données de marché : interdits
- Face-à-face (H2H) : interdits

## Règles d'utilisation par Kenny

1. Le mercato sert de **contexte descriptif**, pas de prédiction autonome.
2. Une arrivée ne prouve pas que l'équipe est devenue plus forte.
3. L'impact du joueur doit être évalué à partir de ses performances observées dans son nouveau club.
4. L'évolution collective de l'équipe doit être étudiée séparément de la fiche individuelle.
5. Les lignes sont conservées dans le registre du club source; aucune déduplication globale n'est appliquée à ce stade.
6. Les données restent exploratoires tant que les contrôles de qualité et de disponibilité temporelle des variables sportives ne sont pas certifiés.

## Source et limites

Extraction des fichiers transfers.json du lot API.SH Transfermarkt historique, saison source 2023 / libellé 23/24, pour les trois lots Grèce, Italie et Turquie. Les noms et clubs secondaires sont conservés tels que rapportés par la source; leur interprétation n'est pas supposée au-delà du sens arrivée/départ indiqué dans chaque fichier.

**Aucune donnée n'est certifiée pour l'entraînement KTE à ce stade.**
