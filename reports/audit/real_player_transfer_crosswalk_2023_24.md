# Audit des données réelles joueurs et mercato — 2023/24

Date de contrôle : 2026-12-16  
Branche : `kte-training-engines-test`  
Fichier source : `kenny_mercato_bzzoiro_crosswalk_2023_24.csv` (Library, 671,412 octets)  
Nature : audit descriptif du fichier réel ; aucune écriture Neon, aucun entraînement prédictif.

## Résultat de l'inventaire

- 3,204 lignes de mouvements de joueurs.
- 2,014 identifiants Transfermarkt distincts.
- 52 clubs distincts.
- 1,587 arrivées et 1,617 départs.
- 1,321 rapprochements exacts joueur + club (41.2 %).
- 1,883 lignes sans rapprochement exact (58.8 %) : elles restent non appariées et ne reçoivent aucune statistique par approximation.

| Pays | Compétition | Mouvements | Appariements exacts | Taux |
|---|---|---:|---:|---:|
| Grèce | Stoiximan Super League | 605 | 292 | 48.3 % |
| Italie | Serie A | 1,427 | 542 | 38.0 % |
| Turquie | Trendyol 1. Lig | 1,172 | 487 | 41.6 % |
| **Total** | | **3,204** | **1,321** | **41.2 %** |

## Champs joueur disponibles sur les 1,321 appariements exacts

Les lignes appariées contiennent des champs pour matchs, minutes, buts, passes décisives, xG, xA, tirs, tirs cadrés, passes clés, passes, duels, duels aériens, tacles, interceptions, dégagements et grosses occasions créées. La note moyenne est renseignée sur 1,133 lignes.

Les valeurs numériques nulles ne sont pas interprétées automatiquement comme une absence de donnée : leur sémantique doit être vérifiée auprès de la source. Les métriques xG/xA restent attachées à Bzzoiro et ne sont pas fusionnées avec d'autres fournisseurs.

## Blocage critique pour la mémoire mercato

Le crosswalk ne contient aucune date de mouvement (date d'arrivée/départ, date d'effet, ni fenêtre datée). Il ne permet donc pas d'établir quand un joueur a rejoint ou quitté un club, ni d'ordonner précisément le transfert avant les performances observées.

En conséquence :
- les données appariées peuvent alimenter un inventaire descriptif joueur/club après validation de provenance ;
- elles ne peuvent pas encore mesurer l'impact chronologique d'un recrutement ;
- aucun mouvement ne doit être considéré comme antérieur à une performance sur la seule base de la saison 2023/24 ;
- il faut obtenir la date effective du transfert depuis une preuve source indépendante, puis mesurer les performances après cette date.

## Couverture manquante

- Japon : absent de ce crosswalk.
- Grèce, Italie et Turquie : seule la saison 2023/24 est présente.
- 2024/25 et 2025/26 : pas couvertes par ce fichier.
- 2026/27 : reste une mémoire de suivi distincte.

## Décision KTE

Ce fichier est une vraie base de travail pour les mémoires Joueurs et Mercato, mais il n'est pas prêt pour l'entraînement chronologique des cinq mémoires. La prochaine collecte doit obtenir les dates de transfert, compléter le Japon et les deux saisons historiques suivantes, puis auditer les identités non appariées. Les 1,883 non-appariements restent en quarantaine logique, sans jointure floue.

Aucune ligne synthétique n'a été modifiée ou requalifiée comme réelle.
