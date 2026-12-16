# KTE — état des vraies données disponibles pour les cinq moteurs

**Vérification : 2026-12-16**  
**Branche : `kte-training-engines-test`**  
**Neon : branche de test `br-withered-glitter-b4wjnskn`, base `neondb`**  
**Décision : inventaire réel terminé ; aucun événement synthétique converti en donnée réelle.**

## 1. Données présentes dans Neon

Les événements des runs 8 et 9 sont synthétiques : 24 événements chacun, soit 48 au total. Ils restent exclus de tout essai sur données réelles.

Les données non synthétiques identifiées dans `kte_raw_events` sont :

| Run | Source | Ligue | Saison source | Événements | Scores numériques | FT explicite |
|---:|---|---:|---:|---:|---:|---:|
| 4 | `bzzoiro_api` | 1 | 2025/26 (337) | 380 | 380 | 240 |
| 6 | `bzzoiro_api` | 1 | 2023/24 (335) | 380 | 380 | 0 |

Détail de la finalité :
- Run 4 : 240 événements indiquent `status=finished` et `period=FT` ; 139 ont `status=finished` mais un champ `period` vide ; 1 a `period=2T`. Tous ont des scores numériques, mais seuls les 240 FT explicites sont admis dans le premier lot strict.
- Run 6 : les 380 événements indiquent `status=finished` et possèdent des scores numériques, mais le champ `period` est vide pour tous. Ils restent en quarantaine tant que la sémantique de finalité de la source n'est pas prouvée indépendamment.
- Run 4 couvre les journées 1 à 38, mais le lot strict FT explicite ne couvre que 240 matchs, journées 14 à 38. Le premier profil descriptif strict est donc partiel.
- Les 760 événements ont des identifiants d'équipes, des noms d'équipes, des dates et des scores.
- Aucun des 760 événements n'inclut de tableau de joueurs, de compositions, de statistiques individuelles ou de mouvements de transfert.
- Les 760 payloads contiennent un objet `head_to_head`. Il est exclu entièrement des calculs : il peut contenir des résultats futurs ou des informations relatives au match cible.
- Les archives ont été enregistrées après les matchs historiques. `archived_at` n'est pas une preuve de disponibilité pré-match.

## 2. Archives historiques déjà préparées dans GitHub

L'archive `data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip` est listée à 49 393 octets dans la branche de test. Le manifeste d'audit indique 931 matchs : Grèce 240, Italie 380, Turquie 311.

Le rapport `reports/audit/2023-24/source_temporal_evidence_inventory.md` indique que les archives sources ont été récupérées et leurs empreintes SHA-256 contrôlées. Il indique aussi qu'aucune date indépendante de publication/disponibilité par match et variable n'est présente. Ces fichiers peuvent alimenter des analyses rétrospectives descriptives après contrôle du contenu ; ils ne certifient pas les prédicteurs pré-match.

## 3. Capacité actuelle par moteur

| Moteur | Données réelles disponibles | Décision |
|---|---|---|
| Championnat | Résultats FT explicites sur 240 matchs de Premier League 2025/26 ; archive 2023/24 pour trois autres compétitions | Profil descriptif exploratoire possible sur les lots strictement filtrés ; pas de phases saisonnières sans calendrier complet certifié |
| Clubs | Scores, équipes et dates ; 240 résultats FT explicites | Profil de résultats partiel possible ; aucun style tactique ne sera déduit des scores seuls |
| Mercato | Aucun mouvement réel dans les runs Neon examinés | Bloqué : importer les transferts vérifiés avec dates effectives et clubs |
| Joueurs | Aucun joueur, temps de jeu ou statistique individuelle dans les runs Neon examinés | Bloqué : importer des observations joueurs réelles |
| Longitudinal | Deux saisons Neon d'une même ligue, mais finalité hétérogène ; archive 2023/24 de trois autres ligues | Comparaison uniquement après homogénéisation des preuves et des périmètres ; pas de mélange entre championnats |

## 4. Conditions et garde-fous

1. Exclure intégralement les runs 8 et 9.
2. Exclure `head_to_head` des normalisations et des moteurs.
3. Pour les analyses strictes de scores, ne retenir que `status=finished`, `period=FT`, compétition confirmée et scores numériques.
4. Ne pas traiter `status=finished` seul comme une preuve FT : run 4 contient un événement marqué `2T` et 139 périodes vides ; run 6 en contient 380.
5. Vérifier les identités de ligues/saisons et la nature championnat/coupe ; ne pas déduire le nom de compétition du seul numéro de ligue.
6. Garder les résultats finaux comme observations post-match, distinctes des prédicteurs disponibles avant le coup d'envoi.
7. Ne pas fabriquer `observed_at`, `available_at`, date de transfert, statistiques de joueur ou référence de certification.
8. Ajouter des sources réelles pour mercato et joueurs avant de prétendre tester ces deux moteurs sur des données réelles.
9. Les phases de saison exigent un calendrier complet vérifié ; le nombre de journées observées ne remplace pas le calendrier officiel.

## 5. État d'exécution

- Données synthétiques : 48, exclues.
- Données Bzzoiro brutes non synthétiques : 760.
- Scores numériques : 760.
- Événements explicitement FT : 240.
- Événements finis mais sans marqueur FT explicite : 519.
- Événements marqués `2T` : 1.
- Données joueurs/transferts dans les runs examinés : 0.
- Premier profil descriptif calculé en lecture seule : 240 matchs FT explicites du run 4.
- Moteurs KTE exécutés sur un flux d'observations certifiées : 0.
- Entraînement prédictif : non lancé.
- Écriture de mémoire/snapshot Neon : non effectuée.
- Production : non touchée.

**Conclusion :** le premier profil descriptif réel est disponible, mais les cinq moteurs ne peuvent pas encore être entraînés honnêtement avec les sources actuellement présentes. Le chantier immédiat est d'obtenir les preuves de finalité manquantes, puis les vrais jeux mercato et joueurs.