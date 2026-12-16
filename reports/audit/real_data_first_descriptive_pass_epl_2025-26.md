# Premier profil descriptif sur données réelles — Premier League, saison 2025/26

**Date d'exécution : 2026-12-16**  
**Source : Neon test branch `br-withered-glitter-b4wjnskn`, run 4, source `bzzoiro_api`**  
**Méthode : agrégations SQL en lecture seule, résultats explicitement `finished` + `FT`, stade `regular-season`.**  
**Statut : profil descriptif exploratoire ; pas une certification pré-match ni un entraînement prédictif.**

## 1. Filtre appliqué

- 240 événements retenus sur les 380 événements du run 4.
- `status=finished`, `period=FT`, `stage=regular-season`.
- 240 identifiants de match distincts.
- 0 score manquant, 0 date de coup d'envoi manquante, 0 identifiant d'équipe manquant.
- 20 clubs observés.
- 25 journées représentées, de la journée 14 à la journée 38.
- Dates observées : 2025-12-04 à 2026-05-24.
- Chaque payload contient un objet `head_to_head` : exclu entièrement des calculs.
- Aucun champ de cote utilisé.

## 2. Limite majeure de couverture

Ce lot ne représente pas une saison complète : les journées 1 à 13 sont absentes et chaque club a entre 23 et 25 matchs observés, au lieu des 38 attendus. Les dates de report de matchs peuvent aussi faire chevaucher certaines journées. En conséquence :
- pas de classement final de saison ;
- pas de phase saisonnière calculée à partir d'un calendrier complet certifié ;
- pas de comparaison longitudinale 2023/24 → 2025/26 à ce stade ;
- les chiffres ci-dessous décrivent uniquement l'échantillon archivé.

## 3. Profil du championnat sur les 240 matchs

| Indicateur | Valeur |
|---|---:|
| Matchs | 240 |
| Buts par match | 2,721 |
| Buts domicile par match | 1,496 |
| Buts extérieur par match | 1,225 |
| Victoires domicile | 39,2 % |
| Matchs nuls | 31,7 % |
| Victoires extérieur | 29,2 % |
| Les deux équipes marquent | 58,3 % |
| Plus de 2,5 buts | 54,6 % |

Les taux sont calculés directement sur les scores FT de ce lot ; ils ne doivent pas être interprétés comme des caractéristiques certifiées de toute la saison.

## 4. Trajectoire descriptive des clubs dans l'échantillon

Les points et moyennes sont calculés uniquement sur les matchs présents dans ce lot. Il ne s'agit pas du classement final de la Premier League.

| Club | Matchs observés | Points | V-N-D | BP | BC | Points/match |
|---|---:|---:|---:|---:|---:|---:|
| Arsenal | 24 | 52 | 16-4-4 | 44 | 20 | 2,167 |
| Manchester City | 24 | 50 | 14-8-2 | 45 | 19 | 2,083 |
| Manchester United | 25 | 50 | 14-8-3 | 48 | 30 | 2,000 |
| Liverpool FC | 24 | 38 | 10-8-6 | 42 | 32 | 1,583 |
| Bournemouth | 24 | 38 | 8-14-2 | 37 | 30 | 1,583 |
| Aston Villa | 24 | 38 | 11-5-8 | 36 | 35 | 1,583 |
| Fulham | 24 | 35 | 10-5-9 | 28 | 29 | 1,458 |
| Brentford | 24 | 34 | 8-10-6 | 34 | 30 | 1,417 |
| Leeds United | 24 | 33 | 7-12-5 | 33 | 30 | 1,375 |
| Brighton & Hove Albion | 24 | 31 | 8-7-9 | 28 | 26 | 1,292 |
| Sunderland | 24 | 31 | 8-7-9 | 24 | 34 | 1,292 |
| Newcastle United | 24 | 30 | 9-3-12 | 34 | 37 | 1,250 |
| Nottingham Forest | 24 | 29 | 7-8-9 | 34 | 29 | 1,208 |
| Everton | 24 | 28 | 7-7-10 | 32 | 33 | 1,167 |
| Chelsea | 24 | 28 | 7-7-10 | 33 | 37 | 1,167 |
| West Ham United | 25 | 28 | 7-7-11 | 31 | 38 | 1,120 |
| Crystal Palace | 24 | 22 | 5-7-12 | 23 | 40 | 0,917 |
| Tottenham Hotspur | 23 | 19 | 4-7-12 | 24 | 39 | 0,826 |
| Wolverhampton | 23 | 18 | 3-9-11 | 20 | 38 | 0,783 |
| Burnley | 24 | 12 | 1-9-14 | 23 | 47 | 0,500 |

## 5. Ce que ce premier passage permet

- **Championnat :** produire un profil descriptif de résultats sur l'échantillon observé.
- **Clubs :** calculer une trajectoire partielle points/buts/résultats par club.
- **Mercato :** pas encore alimenté ; aucune ligne de transfert réelle dans ce lot.
- **Joueurs :** pas encore alimenté ; aucun temps de jeu ni statistique individuelle dans ce lot.
- **Longitudinal :** pas encore alimenté ; un seul championnat et une seule saison partielle ne permettent pas d'établir des changements intersaison fiables.

## 6. Prochaine validation nécessaire

Avant de convertir ces résultats en snapshots KTE certifiés :
1. confirmer l'identité de la compétition (le payload indique `league_id=1`, mais n'embarque pas son nom ni son type) ;
2. obtenir le calendrier complet et certifié de la saison pour calculer correctement les six phases ;
3. vérifier les scores FT auprès d'une source indépendante ou d'un artefact source probant ;
4. retrouver les journaux de publication/disponibilité par variable uniquement si ces observations doivent devenir des prédicteurs pré-match.

Aucun `observed_at` ou `available_at` pré-match n'a été inventé. Les résultats FT sont des observations post-match, pas des features pré-match.

**Exécution :** requêtes en lecture seule ; aucun snapshot Neon, aucune inscription de moteur, aucune modification des données brutes, aucun entraînement prédictif, aucune action en production.
