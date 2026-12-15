# KTE — moteur de construction des connaissances longitudinales

**Statut : COMPOSANT DESCRIPTIF IMPLÉMENTÉ — PAS D'ENTRAÎNEMENT PRÉDICTIF**

## Objectif

Transformer des observations documentées en connaissances descriptives comparables entre saisons. Le moteur ne remplace pas les moteurs de collecte, les audits temporels, ni une future validation prédictive.

## Fonctionnement

Le module `src/kenny/kte/knowledge_engine.py` accepte des observations avec :
- un identifiant d'observation unique ;
- un championnat et un périmètre explicite (`championship`, `club` ou `player`) ;
- une dimension observée (par exemple buts par match, minutes, rôle ou comportement tactique) ;
- une saison et son ordre chronologique ;
- une phase facultative de 1 à 6 ;
- une valeur numérique ou catégorielle ;
- une provenance complète.

Une observation n'est admise que si sa provenance est certifiée et si `available_at` est strictement antérieur à l'instant de décision. Les observations rejetées restent comptées mais ne contribuent pas aux connaissances.

## Ce que le moteur apprend

- Pour les valeurs numériques : moyenne, minimum, maximum et volume d'observations.
- Pour les valeurs catégorielles : fréquence de chaque catégorie.
- Pour les évolutions : comparaison des saisons consécutives dans le même championnat, le même périmètre, la même dimension et la même phase.
- Pour la reproductibilité : empreinte SHA-256 déterministe du snapshot, de l'instant de décision et des observations/provenances fournies.

Les saisons, championnats, entités et phases ne sont jamais fusionnés. Une variation reste descriptive et n'est jamais présentée comme une cause.

## Limites et garde-fous

- Ce composant ne lance aucun `fit()`, ne construit aucun classifieur et ne produit aucune prédiction.
- Il ne transforme pas des données non certifiées en connaissances.
- Il ne remplit aucune valeur manquante.
- Il ne lit ni n'écrit dans Neon et ne fait aucun appel réseau.
- Le snapshot est un objet immuable retourné en mémoire. L'empreinte permet d'identifier/reproduire un état, mais aucune persistance durable ni historique de versions n'est encore branché.
- Le moteur ne certifie pas lui-même les sources : la certification doit être établie en amont, donnée par donnée.
- Les données post-match ne peuvent servir qu'à construire une connaissance rétrospective après leur disponibilité ; elles ne deviennent pas pour autant des variables pré-match d'un match passé.

## Étapes suivantes avant tout apprentissage prédictif

1. Ajouter des adaptateurs contrôlés entre les observations certifiées des moteurs club/joueur/mercato/championnat et ce moteur.
2. Définir les dictionnaires de dimensions et leurs unités afin d'éviter de comparer des métriques incompatibles.
3. Ajouter une persistance locale versionnée et une procédure de relecture/reconstruction, après validation de sécurité.
4. Construire un rapport d'apprentissage par championnat et par saison, avec couverture, données manquantes et preuves.
5. Garder le fit prédictif bloqué jusqu'à certification temporelle complète, splits chronologiques indépendants et autorisation explicite.

## Périmètre d'exécution

Développement et tests unitaires uniquement sur `kte-training-engines-test`. Aucun entraînement historique, aucune écriture Neon, aucun déploiement et aucune modification de `main`.
