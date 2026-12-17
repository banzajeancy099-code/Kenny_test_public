# Registre initial des sources officielles — Serie A 2023/24 à 2025/26

Date de vérification : 17 décembre 2026  
Branche : `collection/italy-historical-availability-2023-2026`

## Résultat de la validation

Le registre contient des sources officielles vérifiées, mais il ne constitue pas encore un inventaire exhaustif des 1 140 matchs ou des 20 clubs par saison.

### Compositions

Trois rapports officiels Lega Serie A ont été retrouvés sous forme PDF. Ils exposent les titulaires, les joueurs « A disposizione » (remplaçants), les formations et les entraîneurs. Le rapport Roma–Juventus porte une heure d'impression du 6 mai 2024 après le match ; les rapports de match ne prouvent donc pas la disponibilité H-3 des compositions. Ils sont néanmoins des sources officielles utiles pour reconstruire les compositions historiques descriptives.

**Conséquence technique :** la route publique « un match → endpoint lineups » n'est toujours pas validée. Les rapports PDF prouvent l'existence d'une source officielle et d'un format exploitable, pas l'existence d'un endpoint uniforme ni d'un index exhaustif de tous les matchs. Ne pas lancer le collecteur avec une URL-template inventée.

### Suspensions

Le portail FIGC « Giustizia sportiva » fournit un index officiel. Des décisions d'appel de 2023/24, 2024/25 et 2025/26 ont été vérifiées. Elles identifient des sanctions et leur contexte, mais doivent être reliées à la décision initiale du Giudice Sportivo, à la date d'effet et aux matchs effectivement manqués. Une décision d'appel peut modifier la sanction initiale : conserver les deux versions et leur chronologie.

### Blessures

Un communiqué médical officiel Atalanta du 17 janvier 2024 relatif à Marten de Roon a été vérifié. Il confirme un événement médical, mais ne fournit pas nécessairement un intervalle exact d'indisponibilité pour chaque match. Ne pas convertir la date d'un communiqué en dates de début et de fin de blessure.

### Couverture des clubs

Aucun registre complet des archives médicales des 20 clubs sur les trois saisons n'est certifié à ce stade. Le présent fichier contient seulement les sources exactes déjà vérifiées. Les pages d'accueil ou résultats de recherche ne sont pas traités comme des preuves médicales.

## Statuts

- `ARTICLE_VERIFIED` : page ou document officiel identifié et contenu vérifié.
- `INDEX_VERIFIED` : index officiel identifié ; chaque décision doit encore être extraite et filtrée.
- `POST_MATCH_DOCUMENT` : document officiel postérieur au match ; utilisable pour description historique, pas comme preuve pré-match H-3.
- `NOT_CERTIFIED_H3` : aucune preuve indépendante de première disponibilité au moins trois heures avant le coup d'envoi.

## Étapes suivantes

1. Construire l'index de tous les rapports Lega par journée et match, puis vérifier les 1 140 correspondances.
2. Ajouter un parseur PDF dédié aux rapports officiels, avec tests sur plusieurs formats/saisons avant extraction massive.
3. Énumérer les décisions initiales du Giudice Sportivo pour chaque journée, puis relier appels, réductions, grâces et dates d'effet.
4. Recenser les communiqués médicaux des clubs par joueur, sans inventer de couverture manquante.
5. Produire un rapport de couverture par saison, club, match et joueur.

Aucun téléchargement massif, aucune clé API, aucun appel Bzzoiro, aucune écriture Neon et aucun entraînement KTE n'ont été exécutés pour ce registre.
