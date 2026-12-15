# KTE — cinq mémoires et apprentissage longitudinal

**Statut : adaptateurs et règles de périmètre implémentés ; apprentissage prédictif et persistance durable non activés.**

## Architecture des mémoires

1. **Mémoire du championnat** : tendances et comportements par compétition, saison et six phases. Phases : 0–<10 %, 10–<25 %, 25–<50 %, 50–<65 %, 65–<90 %, 90–100 %. Une observation de championnat sans phase est refusée.
2. **Mémoire des clubs** : trajectoires séparées par championnat et club sur 2023/24, 2024/25 et 2025/26. Le suivi 2026/27 est une piste distincte, jamais ajouté aux trois saisons historiques.
3. **Mémoire du mercato** : registre chronologique des arrivées/départs ; le mouvement est une information, pas une preuve d'impact. Les changements du joueur et du club ne sont comparés qu'avec des fenêtres avant/après suffisantes et des matchs de championnat certifiés.
4. **Mémoire des joueurs** : rôles, minutes, titularisations, contributions et importance, toujours séparés par joueur, club, compétition, saison et fournisseur xG/xA.
5. **Moteur longitudinal** : agrège les observations documentées, compare les saisons/phases, identifie les changements et produit des snapshots identifiables. Une nouvelle preuve conduit à reconstruire un snapshot ; l'ancien n'est pas écrasé dans une base externe.

## Adaptation et certification

`memory_layers.py` fournit :
- le calcul des six phases à partir de matchs terminés / calendrier de championnat ;
- une entrée normalisée `MemoryFact` pour les quatre familles factuelles ;
- l'adaptation en `KnowledgeObservation` en conservant compétition, entité, saison, phase et provenance ;
- des contrôles stricts séparant les trois saisons historiques de 2026/27.

Les adaptateurs ne certifient pas une source. Ils exigent une `Provenance` auditée, et refusent une mémoire de championnat sans phase. Les faits non certifiés ou publiés après l'instant de décision ne sont pas intégrés.

## Règles d'interprétation

- Aucun mélange de championnats, coupes, amicaux, saisons, phases, clubs ou joueurs.
- Aucune cote, imputation ou valeur inventée.
- Les fournisseurs xG/xA restent distincts.
- Les transferts sont descriptifs ; aucun lien causal automatique entre transfert et résultat.
- Les connaissances sont révisables : toute nouvelle preuve certifiée nécessite un nouveau snapshot reproductible. Aucune mutation silencieuse d'un ancien snapshot.
- Les données post-match servent à la mémoire rétrospective seulement après leur publication ; elles ne deviennent pas des variables pré-match d'un match passé.

## Limites actuelles

- Les adaptateurs normalisent les faits fournis ; ils ne collectent pas automatiquement les données des API et ne valident pas les documents sources.
- Le snapshot est en mémoire uniquement. Pas de persistance Neon, réseau, déploiement ni entraînement historique.
- Les connaissances actuelles sont descriptives, pas une preuve de causalité.
- Le moteur prédictif reste bloqué jusqu'à certification complète, validation chronologique indépendante et autorisation explicite.
