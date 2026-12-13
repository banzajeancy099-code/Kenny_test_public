# Bzzoiro — pilote joueurs sur quatre championnats

Date du test : 2026-12-13  
Dépôt : `banzajeancy099-code/Kenny_test_public`  
Workflow : `Bzzoiro Four Leagues Player Data Pilot`  
Run réussi : https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49074342889

## Périmètre

- Clé utilisée exclusivement : `BZZOIRO_API_KEY` (deuxième clé).
- Recherche d'un joueur, profil, transferts et statistiques.
- Aucun accès en écriture à Neon.
- Aucun entraînement, aucune cote, aucune collecte massive.
- Un joueur témoin par championnat.

## Résultats

| Championnat | Joueur témoin | Club renvoyé par Bzzoiro | Recherche | Profil | Transferts | Stats |
|---|---|---|---|---|---:|---:|
| Grèce — Super League 1 | Lorenzo Pirola | Olympiacos FC | OK | OK | 9 | 220 |
| Italie — Serie A | Mike Maignan | AC Milan | OK | OK | 4 | 525 |
| Japon — J1 League | Yuya Osako | Vissel Kobe | OK | OK | 5 | 465 |
| Turquie — 1. Lig | Mustafa Yumlu | Erzurumspor FK | OK | OK | 13 | 468 |

Les quatre joueurs ont été retrouvés par leur nom exact et les quatre routes ont répondu en HTTP OK.

## Champs de statistiques observés

Les réponses de statistiques contiennent notamment :
- `goals`, `goal_assist`
- `total_shots`
- `total_pass`
- `duel_won`
- `rating`
- `minutes_played`

Attention : le serveur indique plusieurs centaines de lignes pour certains joueurs, mais le test n'a lu que la première page (50 lignes). La pagination doit être implémentée avant toute collecte complète.

## Limite critique sur les dates de transfert

La réponse de transfert expose `transfer_date`, ainsi que les clubs de départ et d'arrivée, le type et les frais. Elle n'expose pas, dans les exemples testés, de champ distinct tel que `effective_date`, `date_joined` ou `start_date`.

Certaines dates observées sont des dates précises, d'autres sont au 1er juillet (par exemple `2023-07-01` ou `2013-07-01`). Il est donc interdit de considérer automatiquement `transfer_date` comme une date effective d'arrivée. Le champ doit être qualifié et vérifié avant son utilisation dans le mercato historique. Les dates non certifiées restent NULL.

Les valeurs numériques de `transfer_type` doivent également être documentées par une table de correspondance fiable avant interprétation.

## Conclusion

**Accès technique validé sur les quatre championnats avec la deuxième clé.** Les routes de recherche, profil, transferts et statistiques sont opérationnelles pour les quatre joueurs témoins.

**Collecte historique non certifiée.** Il reste à :
1. documenter les types de transfert et la sémantique réelle de `transfer_date` ;
2. gérer toutes les pages de statistiques ;
3. rapprocher les identités Bzzoiro des identifiants Transfermarkt sans rapprochement approximatif ;
4. contrôler les clubs, saisons, dates et doublons ;
5. conserver les valeurs manquantes en NULL.

Aucune donnée de ce pilote n'a été écrite dans Neon et aucun entraînement n'a été lancé.
