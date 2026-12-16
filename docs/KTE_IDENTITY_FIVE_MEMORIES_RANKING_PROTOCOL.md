# KTE — identité, cinq mémoires et classement précis

## Portée
Cette spécification s'applique uniquement à la branche de test KTE. Elle ne déclenche aucune collecte, aucun entraînement, aucune certification et aucune publication publique. Les moteurs restent indépendants par championnat. Aucune cote n'est un signal, une caractéristique ou un critère de classement.

## 1. Identité et permissions

Chaque moteur possède un `engine_id` stable, lié à un seul `competition_id`. L'identité d'un moteur n'est pas l'identité d'une personne : l'accès à son histoire est accordé à un principal authentifié dans `kte_engine_viewer_access`.

Règles obligatoires :
- chaque requête d'historique doit provenir d'une session/JWT vérifié côté serveur ;
- l'identifiant du principal vient du sujet signé du jeton, jamais d'un paramètre envoyé par le navigateur ;
- le serveur vérifie l'association principal → engine_id avant chaque lecture ;
- le rôle viewer est en lecture seule ; maintainer peut gérer les accès via une route serveur dédiée ;
- refus par défaut si session absente, jeton invalide, association absente ou moteur différent ;
- aucune clé DATABASE_URL/role propriétaire dans un client, mobile ou navigateur ;
- RLS sur snapshots, memory_items, story_events, scores et ranking rows ; rôle applicatif sans BYPASSRLS et sans propriété des tables ;
- les classements de compétition sont consultables seulement via une vue explicitement autorisée, sans donner accès aux histoires privées des autres Kenny.

État vérifié au 16/12/2026 : Managed Neon Auth (Better Auth) et le Data API sont provisionnés sur la branche de test. L'API a été créée sans grants par défaut ; seuls les SELECT des rôles authentifiés ont été accordés. RLS est activé et forcé sur les sept tables d'identité, moteurs, snapshots, mémoires, histoire, scores et classements. Les politiques lient les lectures à auth.user_id() et aux grants explicites ; le classement est limité aux championnats auxquels le principal a accès. Un test SQL sous le rôle authenticated sans session a confirmé zéro ligne visible. Aucun compte utilisateur ni grant moteur n'a encore été créé : le dépôt Python n'a pas d'interface de connexion. Le parcours réel sign-up/sign-in et le test croisé avec deux comptes restent à faire avant d'ouvrir l'accès aux utilisateurs.

## 2. Les cinq mémoires persistées

Chaque snapshot reste immuable, horodaté et rattaché à un moteur/championnat. Les éléments normalisés sont conservés dans `kte_engine_memory_items`, avec couche, saison, phase, entité, dimension, payload et références de preuves.

1. **Championnat** — observations de ligue, saison et phase (six phases définies dans le moteur), jamais de coupe ni d'amical.
2. **Clubs** — trajectoire d'un club dans son championnat, saison, phase et dimension ; les données 2026/27 sont du suivi courant séparé.
3. **Mercato** — mouvements et dates effectives ; un transfert est un événement, pas une preuve d'amélioration. L'impact exige des fenêtres avant/après comparables et des matchs de ligue documentés.
4. **Joueurs** — contributions et rôle par joueur, club, championnat, saison ; xG/xA séparés par fournisseur, valeurs absentes conservées nulles.
5. **Évolution longitudinale** — changements entre saisons/phases consécutives, tendances, ruptures observées et révisions ; aucune causalité supposée.

Pour chaque observation : identifiant, compétition, scope, saison, phase, dimension, valeur, source, observed_at, available_at, certification, version de définition et empreinte. La règle temporelle reste stricte : disponibilité au moins trois heures avant le coup d'envoi pour toute donnée pré-match. Cette marge est une règle d'admissibilité, pas une preuve de disponibilité.

## 3. Classement : protocole versionné

### Population évaluée
- classement uniquement entre moteurs du même championnat et de la même définition de cible ;
- évaluation chronologique hors échantillon, sans mélange aléatoire des matchs ;
- prédictions archivées avant le match ; données disponibles au plus tard à kickoff moins trois heures ;
- saisons historiques de formation 2023/24–2025/26 ; saison 2026/27 réservée au suivi courant, sauf protocole d'évaluation distinct explicitement validé ;
- coupes, amicaux, cotes, variables post-match et données futures exclus.

### Mesures publiées
- **Brier Score** : moyenne de (probabilité − résultat)^2, plus bas = meilleur.
- **Brier Skill Score (BSS)** : 1 − BS_moteur / BS_référence ; référence = prévalence de la cible calculée uniquement sur les données d'entraînement disponibles à cette date.
- **Log Loss** et **Log-Loss Skill Score** contre la même référence, avec probabilités bornées selon une règle fixée dans le code d'évaluation.
- **Calibration** : intercept, pente et Expected Calibration Error (ECE) avec 10 groupes à effectifs égaux ; publier aussi les effectifs par groupe.
- **Balanced accuracy**, précision, rappel et matrice de confusion au seuil défini par la version de protocole ; métriques secondaires, jamais substituts à la qualité probabiliste.
- **Couverture** : part des matchs admissibles réellement prédits ; abstentions et motifs comptés, jamais supprimés silencieusement.
- **Taille d'échantillon** : matchs, saisons, phases et période, toujours affichés.

### Méthode de classement
1. Exclure tout moteur non certifié, avec preuves temporelles invalides, cible incohérente ou prédictions hors période.
2. Calculer les métriques sur exactement les mêmes matchs pour les moteurs comparés ; si les ensembles diffèrent, publier des groupes comparables distincts, pas un rang trompeur.
3. Le score principal de tri est le BSS (plus élevé = meilleur). Il n'est pas fusionné avec des pondérations arbitraires.
4. En cas d'égalité à la précision publiée : départager par Log-Loss Skill Score, puis par ECE le plus faible, puis par borne basse de l'intervalle de confiance bootstrap apparié à 95 % du BSS.
5. Si l'égalité statistique persiste, déclarer ex aequo. Ne jamais inventer un rang unique.
6. Le rang et les métriques sont conservés avec la version de politique, la période, l'empreinte des prédictions, les références de preuves et les effectifs.

### Portes de certification proposées — non encore approuvées
- au moins 200 prédictions hors échantillon, réparties sur au moins deux saisons distinctes ;
- BSS strictement positif et borne basse bootstrap appariée à 95 % supérieure à zéro contre la référence ;
- Log-Loss Skill Score strictement positif ;
- calibration documentée (ECE ≤ 0,05 et pente entre 0,8 et 1,2) ;
- aucune fuite temporelle détectée et aucun doublon de match ;
- couverture et abstentions rapportées ; aucun champ manquant transformé en valeur inventée.

Ces seuils sont une proposition de politique versionnée, pas une certification déjà obtenue. Une ligne `kte-ranking-v1-draft` est enregistrée dans Neon avec `approved=false`. La politique reste inactive jusqu'à validation formelle de la définition exacte de la cible et du protocole. Les rangs restent `not_ranked` ou `awaiting_certification` tant que les portes ne sont pas satisfaites.

## État
- Schéma de base : moteur, snapshots, scores, rangs et événements d'histoire déjà présents.
- Cette extension ajoute la persistance normalisée des cinq couches, la table d'accès et le registre versionné des politiques de classement.
- Authentification utilisateur, RLS effective, application de consultation, écriture des données réelles et publication de rangs certifiés restent bloquées jusqu'aux vérifications et validations prévues.
