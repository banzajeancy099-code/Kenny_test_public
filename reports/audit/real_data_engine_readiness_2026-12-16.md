# KTE — état des vraies données disponibles pour les cinq moteurs

**Vérification : 2026-12-16**  
**Branche : `kte-training-engines-test`**  
**Neon : branche de test `br-withered-glitter-b4wjnskn`, base `neondb`**  
**Décision : inventaire réel terminé ; aucun faux événement converti en donnée réelle ; aucun entraînement lancé.**

## 1. Données présentes dans Neon

Les événements des runs 8 et 9 sont synthétiques : 24 événements chacun, soit 48 au total. Ils restent exclus de tout essai sur données réelles.

Les données non synthétiques identifiées dans `kte_raw_events` sont :

| Run | Source | Ligue | Saison source | Événements archivés | Résultats explicitement FT |
|---:|---|---:|---:|---:|---:|
| 4 | `bzzoiro_api` | 1 | 2025/26 (337) | 380 | 240 |
| 6 | `bzzoiro_api` | 1 | 2023/24 (335) | 380 | 0 |

- Run 4 : 240 événements indiquent explicitement `status=finished` et `period=FT`. Les 140 autres ne portent pas la valeur FT attendue ; ils restent en quarantaine.
- Run 6 : les 380 événements indiquent `status=finished`, mais le champ `period` est vide pour tous. Le statut seul ne suffit pas à certifier le coup de sifflet final ; ils restent en quarantaine jusqu'à validation de la sémantique de la source.
- Les 760 événements contiennent des identifiants d'équipes, des noms d'équipes, des dates, des scores et des identifiants d'entraîneurs.
- Aucun des 760 événements n'inclut de tableau de joueurs, de compositions, de statistiques individuelles ou de mouvements de transfert.
- Les 760 payloads contiennent un objet `head_to_head`. Il doit être supprimé de toute normalisation et ne doit jamais alimenter un moteur, notamment à cause des résultats futurs qu'il peut contenir.
- Les archives ont été enregistrées en novembre 2026, après les matchs historiques. `archived_at` est une date d'archivage, pas une preuve que chaque donnée était disponible trois heures avant le coup d'envoi.

## 2. Archives historiques déjà préparées dans GitHub

L'archive `data/training/2023-24/kte_2023_24_curated_no_h2h_no_odds.zip` contient 931 matchs :
- Grèce : 240 ;
- Italie : 380 ;
- Turquie : 311.

Le rapport `reports/audit/2023-24/source_temporal_evidence_inventory.md` indique que les fichiers sources ont été récupérés et leurs empreintes SHA-256 contrôlées. Il indique aussi qu'aucune date indépendante de publication/disponibilité par match et variable n'est présente. Ces archives sont donc utilisables pour des analyses rétrospectives descriptives après vérification de l'intégrité, mais pas pour certifier des prédicteurs pré-match ni lancer un entraînement prédictif sans preuves supplémentaires.

## 3. Capacité actuelle par moteur

| Moteur | Données réelles disponibles | Décision |
|---|---|---|
| Championnat | Résultats de matchs et calendrier partiel/archives historiques | Essai descriptif possible après certification de la finalité des scores et du calendrier |
| Clubs | Identifiants d'équipes, dates et scores | Essai descriptif possible après les mêmes contrôles ; aucune causalité à inférer |
| Mercato | Aucun mouvement réel dans les runs Neon examinés | Bloqué : importer des transferts vérifiés avec dates effectives et clubs |
| Joueurs | Aucun joueur, temps de jeu ou statistique individuelle dans les runs Neon examinés | Bloqué : importer des observations joueurs réelles |
| Longitudinal | Plusieurs saisons, mais couverture et finalité hétérogènes | Partiel : ne comparer que des séries saisonnières certifiées et homogènes |

## 4. Conditions avant le premier essai réel

1. Exclure intégralement les runs 8 et 9.
2. Retirer `head_to_head` de tous les payloads normalisés ; ne pas réutiliser ses agrégats.
3. Résoudre les 140 événements non-FT du run 4 et les 380 événements du run 6 avec une preuve de finalité fiable.
4. Vérifier les identités des ligues/saisons et la nature championnat/coupe ; ne pas déduire la compétition du seul numéro de ligue.
5. Conserver les résultats finaux comme observations historiques post-match, distinctes des prédicteurs disponibles avant le coup d'envoi.
6. Ne pas fabriquer `observed_at`, `available_at`, date de transfert, statistiques de joueur ou référence de certification.
7. Ajouter des sources réelles pour mercato et joueurs avant de prétendre tester ces deux moteurs sur des données réelles.
8. Exécuter les moteurs en mode descriptif/audit, championnat par championnat, puis corriger à partir des rapports.

## 5. État d'exécution

- Données synthétiques : 48, exclues.
- Données Bzzoiro brutes non synthétiques : 760.
- Événements Bzzoiro explicitement FT : 240.
- Événements Bzzoiro en quarantaine faute de preuve FT explicite : 520.
- Événements avec données joueurs/transferts dans les runs examinés : 0.
- Moteurs exécutés sur ces données réelles pendant cet inventaire : 0.
- Entraînement prédictif : non lancé.
- Écriture de mémoire/snapshot Neon : non effectuée.
- Production : non touchée.

**Conclusion :** les vraies données existent, mais le stock actuel ne permet pas encore de faire travailler honnêtement les cinq moteurs. Le premier lot exploitable à préparer est constitué des 240 matchs explicitement FT du run 4, en mode rétrospectif descriptif uniquement. Les moteurs Mercato et Joueurs attendent leurs vraies données spécifiques.
