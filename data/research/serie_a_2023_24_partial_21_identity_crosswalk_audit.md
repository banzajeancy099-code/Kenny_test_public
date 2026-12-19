# Serie A 2023/24 — audit complémentaire des identifiants joueurs

**Périmètre :** 17 joueurs uniques issus des 21 lignes prioritaires du registre mercato.
**But :** contrôler les profils Transfermarkt et rechercher une preuve publique de correspondance avec les identifiants Bzzoiro observés.
**Date de consultation :** 19 décembre 2026.

## Résultat exécutif

- 15/17 identifiants Transfermarkt ont été retrouvés sur une page de profil Transfermarkt indexée et concordent avec le joueur attendu.
- 2/17 profils Transfermarkt n'ont pas été retrouvés de façon exploitable pendant cette passe : Pierluigi Frattali (43217) et Karlo Lulić (240252).
- 0/17 correspondances Transfermarkt ↔ Bzzoiro certifiées.
- Les recherches publiques ciblant les identifiants Bzzoiro n'ont pas fait ressortir de profil joueur correspondant. Une page Bzzoiro publique montre le format de profil `/players/{id}/` et l'existence d'un endpoint API joueur, mais cela ne prouve aucune des 17 correspondances ciblées.
- Les identifiants Bzzoiro ci-dessous restent donc des valeurs observées dans l'archive d'audit initiale, pas des identifiants indépendamment vérifiés.

## Contrôle des profils Transfermarkt

| Joueur | ID Transfermarkt attendu | Date de naissance trouvée | Contrôle du profil |
|---|---:|---|---|
| Luis Muriel | 119228 | 16/04/1991 | PROFIL RETROUVÉ |
| Elio Capradossi | 238947 | 11/03/1996 | PROFIL RETROUVÉ |
| Viktor Kovalenko | 203842 | 14/02/1996 | PROFIL RETROUVÉ |
| Pierluigi Frattali | 43217 | — | NON RETROUVÉ DANS CETTE PASSE |
| Luigi Canotto | 188436 | 19/05/1994 | PROFIL RETROUVÉ |
| Lorenzo Palmisani | 705355 | 12/06/2004 | PROFIL RETROUVÉ |
| Mehdi Bourabia | 131731 | 07/08/1991 | PROFIL RETROUVÉ |
| Karlo Lulić | 240252 | — | NON RETROUVÉ DANS CETTE PASSE |
| Gennaro Borrelli | 459988 | 10/03/2000 | PROFIL RETROUVÉ |
| Leander Dendoncker | 168157 | 15/04/1995 | PROFIL RETROUVÉ |
| Brandon Soppy | 546880 | 21/02/2002 | PROFIL RETROUVÉ |
| Zinedin Smajlović | 958649 | 20/12/2003 | PROFIL RETROUVÉ |
| Nicola Sansone | 82048 | 10/09/1991 | PROFIL RETROUVÉ |
| Youssef Maleh | 324377 | 22/08/1998 | PROFIL RETROUVÉ |
| Marcin Listkowski | 291276 | 10/02/1998 | PROFIL RETROUVÉ |
| Andrei Moțoc | 816930 | 13/12/2002 | PROFIL RETROUVÉ |
| Jovane Cabral | 448466 | 14/06/1998 | PROFIL RETROUVÉ |

## Références publiques consultées

Les pages ci-dessous permettent de contrôler le profil Transfermarkt et, lorsqu'elle est affichée, la date de naissance. Elles ne prouvent pas la correspondance avec Bzzoiro.

- Luis Muriel — https://www.transfermarkt.com/luis-muriel/profil/spieler/119228
- Elio Capradossi — https://www.transfermarkt.com/elio-capradossi/profil/spieler/238947
- Viktor Kovalenko — https://www.transfermarkt.com/viktor-kovalenko/profil/spieler/203842
- Luigi Canotto — https://www.transfermarkt.com/luigi-canotto/profil/spieler/188436
- Lorenzo Palmisani — https://www.transfermarkt.com/lorenzo-palmisani/profil/spieler/705355
- Mehdi Bourabia — https://www.transfermarkt.com/mehdi-bourabia/profil/spieler/131731
- Gennaro Borrelli — https://www.transfermarkt.com/gennaro-borrelli/profil/spieler/459988
- Leander Dendoncker — https://www.transfermarkt.com/leander-dendoncker/profil/spieler/168157
- Brandon Soppy — https://www.transfermarkt.com/brandon-soppy/profil/spieler/546880
- Zinedin Smajlović — https://www.transfermarkt.com/zinedin-smajlovic/profil/spieler/958649
- Nicola Sansone — https://www.transfermarkt.com/nicola-sansone/profil/spieler/82048
- Youssef Maleh — https://www.transfermarkt.com/youssef-maleh/profil/spieler/324377
- Marcin Listkowski — https://www.transfermarkt.com/marcin-listkowski/profil/spieler/291276
- Andrei Moțoc — https://www.transfermarkt.com/andrei-motoc/profil/spieler/816930
- Jovane Cabral — https://www.transfermarkt.com/jovane-cabral/profil/spieler/448466

Exemple de page Bzzoiro publique observée (Daley Blind, ID 4110) : https://sports.bzzoiro.com/players/4110/. Cette page expose notamment le schéma de profil et l'endpoint `/api/v2/players/{id}/`. Elle ne constitue pas une preuve pour les identifiants Bzzoiro de ce dossier.

## Décision d'identité par joueur

Pour les 17 joueurs, le statut de crosswalk reste `NOT_PROVEN`. Les 15 profils Transfermarkt retrouvés valident uniquement que l'ID Transfermarkt pointe vers le profil attendu. Les deux autres restent en contrôle incomplet. Aucun nom, date de naissance ou historique de club provenant d'une autre base ne doit être utilisé pour attribuer un ID Bzzoiro sans preuve directe reliant cet ID à la même personne.

## Décision KTE et sécurité

- Crosswalks certifiés : **0/17**.
- Lignes éligibles KTE dans ce lot : **0/21**.
- Conserver les lignes en quarantaine ; ne pas modifier les identifiants source observés.
- Ne pas appeler l'API Bzzoiro : quota signalé comme épuisé et aucun nouvel accès n'a été tenté.
- Aucune écriture Neon, aucun entraînement, aucun déploiement, aucune cote.
- Cette recherche web est une étape de repérage, pas une certification d'identité ni une preuve d'enregistrement fédéral.

**Statut :** `TRANSFERMARKT_PROFILES_PARTIALLY_CHECKED_BZZOIRO_CROSSWALKS_NOT_PROVEN`.
