# OpenFootball — audit historique Serie A (2023/24–2025/26)

Date de l'audit : 2026-12-16
Dépôt source : https://github.com/openfootball/football.json
Fichiers examinés :
- https://raw.githubusercontent.com/openfootball/football.json/master/2023-24/it.1.json
- https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/it.1.json
- https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/it.1.json

## 1. Résultats observés

| Saison | Matchs | Référence attendue | Dates | Heures manquantes | Équipes distinctes | FT manquant | HT manquant | Doublons composites |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| 2023/24 | 380 | 380 | 2023-08-19 → 2024-06-02 | 0 | 20 | 0 | 30 | 0 |
| 2024/25 | 380 | 380 | 2024-08-17 → 2025-05-25 | 0 | 20 | 10 | 38 | 0 |
| 2025/26 | 380 | 380 | 2025-08-23 → 2026-05-24 | 0 | 20 | 0 | 36 | 0 |
| **Total** | **1 140** | **1 140** | | **0** | | **10** | **104** | **0** |

Les trois fichiers contiennent 380 lignes chacun et 20 équipes distinctes. Les comptes correspondent à la référence attendue de 380 matchs par saison. Cela ne constitue pas une validation indépendante de chaque rencontre contre un calendrier officiel.

Les heures sont renseignées dans les 1 140 lignes. Le champ date/heure n'indique cependant pas explicitement de fuseau UTC ou d'offset. Les heures locales ne doivent donc pas être traitées comme des heures UTC sans preuve supplémentaire.

## 2. Champs disponibles et absents

Disponibles : journée (round), date (date), heure (time), équipe domicile (team1), équipe extérieure (team2), score final (score.ft, avec une représentation courte par tableau dans certains cas).

Partiellement disponibles : score mi-temps (score.ht) — 104 valeurs absentes sur 1 140.

Absents de ces fichiers : identifiant stable de match, statistiques d'équipe/joueur, événements détaillés, xG, horodatage individuel de publication, horodatage d'observation, historique de versions par ligne.

Pour 2024/25, 10 scores FT sont absents dans le fichier consulté. Ces valeurs restent nulles : aucune reconstruction ni imputation n'est faite.

## 3. Historique Git et preuve temporelle

Les dates de commits visibles pour les fichiers montrent que les fichiers ont été modifiés à plusieurs moments, mais elles ne prouvent pas à quelle heure chaque donnée de match a été collectée ou publiée :

| Saison | Dernier commit visible du fichier (parmi l'historique interrogé) | Commit |
|---|---|---|
| 2023/24 | 2025-03-27 19:52:42 UTC | 74f91dec7bc4c1ff3cd9f69efd756628498c5b1d |
| 2024/25 | 2025-06-01 05:26:17 UTC | 6a225eabc8be1f7e354faa55befe790fea93332d |
| 2025/26 | 2026-05-26 08:25:18 UTC | f27dcbef681db2c3195f9def62316ce497278781 |

Un timestamp de commit est un indice de version du fichier, pas un horodatage de disponibilité pré-match de chaque prédicteur. Il ne satisfait donc pas le contrôle T-3h. Aucun instantané versionné avant chaque coup d'envoi n'a été établi.

## 4. Licence et maintenance

Le dépôt déclare une licence CC0-1.0 / domaine public. Le README indique que les fichiers JSON sont générés depuis les sources Football.TXT en amont. Il décrit une actualisation quotidienne automatisée des seules données de la saison la plus récente, tandis que les sources Football.TXT amont ne sont pas garanties comme actualisées quotidiennement.

Références :
- https://github.com/openfootball/football.json
- https://github.com/openfootball/italy
- https://openfootball.github.io/italy/

## 5. Décision Kenny / KTE

**Statut : BASE HISTORIQUE DE RÉSULTATS SEULEMENT — NON CERTIFIÉE POUR L'ENTRAÎNEMENT.**

- Utilisable comme piste de référence pour calendrier, identité textuelle des équipes et scores observés, après rapprochement d'identité.
- Ne pas utiliser les statistiques absentes.
- Ne pas considérer les heures comme UTC.
- Ne pas considérer les commits Git comme preuve T-3h.
- Conserver les scores FT/HT manquants comme null.
- Aucun match amical ou match de coupe n'est inclus volontairement : l'audit porte uniquement sur les fichiers Serie A ciblés.
- Aucun entraînement, aucune écriture Neon, aucun déploiement ou changement de production n'a été effectué.

Le contrôle temporel obligatoire reste bloquant pour chaque variable qui serait envisagée comme prédicteur historique.