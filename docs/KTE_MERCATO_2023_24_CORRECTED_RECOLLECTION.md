# Reprise corrigée du lot 1 — mercato 2023/24

## Statut
CORRECTED_COLLECTOR_COMMITTED_NOT_RUN. Le collecteur est modifié sur main. Aucun appel Bzzoiro, entraînement, écriture Neon ou déploiement n'a été déclenché par ce commit.

## Correction du périmètre
- Repartir de l'archive complète des effectifs 2023/24.
- Ne pas exclure les lignes parce qu'elles figuraient dans le rapport précédent : ce rapport reste une archive d'audit, pas un filtre de reprise.
- Ne pas considérer qu'une date antérieure à la saison est fausse : elle peut décrire un joueur déjà présent dans le club.
- Conserver les dates et statuts bruts; la classification de fenêtre est provisoire et ne certifie pas le transfert.

## Fenêtres intégrées au classement
| Compétition | Été / première fenêtre | Hiver / deuxième fenêtre |
|---|---|---|
| Grèce — Super League 1 | 01/07/2023–11/09/2023 | 01/01/2024–31/01/2024 |
| Italie — Serie A | 01/07/2023–01/09/2023 | 02/01/2024–01/02/2024 |
| Türkiye — 1. Lig | 26/06/2023–15/09/2023 | 11/01/2024–09/02/2024 |
| Japon — J1 2023 | 06/01/2023–31/03/2023 | 21/07/2023–18/08/2023 |

Les dates hors fenêtres pendant la saison restent en revue manuelle : les périodes officielles ne couvrent pas nécessairement toutes les exceptions, agents libres ou dates de publication/signature différentes de l'enregistrement.

## Catégories produites
- summer_2023 / winter_2024 ou fenêtres J1 2023 : date dans une fenêtre officielle.
- pre_2023_existing_or_historical : arrivée avant 2023, à conserver comme ancienneté/historique.
- preseason_or_pre_window_review : date avant la première fenêtre ciblée, à examiner.
- outside_official_window_manual_review : date pendant la saison mais hors fenêtre.
- after_target_season_or_wrong_season_review : date postérieure à la saison cible.
- NULL : aucune date exploitable; ne jamais fabriquer une date.

## Garde-fous
- Source Bzzoiro uniquement pour la collecte; clé secondaire configurée dans le workflow.
- Lecture seule; aucun accès Neon.
- Aucun entraînement, aucune cote, aucun H2H.
- Les résultats sont des candidates à contrôler, pas des dates certifiées.
- Le Japon 2023 reste distinct du J1 2024.
- Avant exécution, vérifier la disponibilité/quota de la clé Bzzoiro. Le précédent historique indique que le quota était épuisé; ne pas relancer si la clé n'est pas redevenue disponible.
