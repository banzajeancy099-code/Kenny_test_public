# Bzzoiro — contrôle des dates d’arrivée (4 championnats)

Date du contrôle : 2026-12-13  
Dépôt : `banzajeancy099-code/Kenny_test_public`  
Run : [49076299842](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49076299842)

## Périmètre

- 16 joueurs de référence issus des effectifs Transfermarkt 2024/25 : 4 par championnat.
- Championnats : Greece Super League 1, Italy Serie A, Japan J1 League, Türkiye 1. Lig.
- Source de collecte de la date : Bzzoiro uniquement.
- Transfermarkt sert uniquement à vérifier l’association joueur–club–saison et à comparer la date `joined`.
- Rapprochement d’identité strict : nom exact normalisé, date de naissance exacte, nationalité en commun et poste compatible.
- Historique des transferts paginé, avec contrôle de l’origine des liens de pagination.
- La seule donnée métier recherchée est la date d’arrivée au club. Aucun frais, ancien club ou autre détail de transfert n’est destiné au jeu de données final.

## Résultat du lot de 16

| Championnat | Joueurs testés | Identités confirmées | Dates concordantes Bzzoiro/Transfermarkt | Dates NULL |
|---|---:|---:|---:|---:|
| Greece Super League 1 | 4 | 2 | 2 | 2 |
| Italy Serie A | 4 | 4 | 2 | 2 |
| Japan J1 League | 4 | 4 | 4 | 0 |
| Türkiye 1. Lig | 4 | 3 | 1 | 3 |
| **Total** | **16** | **13** | **9** | **7** |

Aucune erreur HTTP/API non résolue dans ce run (0 `UNVERIFIED`). Trois joueurs restent en revue manuelle car la date de naissance Bzzoiro manque ou ne concorde pas. Quatre identités fortes n’ont pas de transfert Bzzoiro correspondant au club cible ; leurs dates restent `NULL`.

## Dates concordantes observées

| Championnat | Joueur | Club de l’effectif | Date candidate |
|---|---|---|---|
| Greece Super League 1 | Thomas Strakosha | AEK Athens | 2024-07-08 |
| Greece Super League 1 | Fotis Sgouris | Asteras Aktor | 2020-09-16 |
| Italy Serie A | Malick Thiaw | AC Milan | 2022-08-29 |
| Italy Serie A | Mathew Ryan | AS Roma | 2024-07-17 |
| Japan J1 League | Ryuga Tashiro | Albirex Niigata | 2025-01-20 |
| Japan J1 League | Yuma Obata | Avispa Fukuoka | 2025-01-20 |
| Japan J1 League | Koki Fukui | Cerezo Osaka | 2025-01-20 |
| Japan J1 League | Svend Brodersen | Fagiano Okayama | 2024-01-08 |
| Türkiye 1. Lig | Jankat Yılmaz | Adanaspor | 2024-07-29 |

## Interprétation et garde-fous

Ces 9 dates sont des **candidates concordantes entre deux sources**, pas encore des dates certifiées au niveau de la sémantique du code Bzzoiro. Les codes numériques `transfer_type` ne sont pas encore documentés : ils ne sont donc pas interprétés. Les dates du premier jour du mois restent rejetées comme suspectes. Une date absente, ambiguë, non concordante ou issue d’un historique incomplet reste `NULL`.

Le champ `current_team` du profil Bzzoiro peut refléter un transfert postérieur à la saison observée ; il ne doit pas remplacer le club historique de l’effectif. La validation utilise le club cible de la ligne d’effectif et le transfert Bzzoiro vers ce club.

## État technique

- Workflow de validation : succès.
- Pagination des historiques de transferts : activée et bornée à 50 pages.
- Sortie d’audit : limitée à l’identité de référence, au club cible, à la date candidate et à son statut ; aucun ancien club ni frais de transfert n’est conservé dans la sortie.
- Écritures Neon : **aucune**.
- Entraînement : **aucun**.
- Cotes : **aucune**.

## Décision

Le flux est techniquement validé pour un lot contrôlé de 16 joueurs. Il n’est pas encore autorisé pour une collecte massive ni pour l’écriture en base. Avant extension aux trois saisons et à tous les effectifs, il faut documenter les codes `transfer_type`, examiner les 7 cas NULL et valider que la date concordante représente bien l’arrivée effective recherchée.
