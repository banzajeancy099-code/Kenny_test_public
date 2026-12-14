# Évaluation de l'impact des joueurs et des équipes — KTE 2023/24

## Statut

**SCHEMA_PREPARED_PERFORMANCE_DATA_NOT_COLLECTED**. Cette étape prépare la jointure et les contrôles. Elle ne lance pas d'entraînement, n'écrit pas dans Neon et ne certifie aucune variable.

## Périmètre

- Grèce — Super League 1 : 605 mouvements, 14 clubs
- Italie — Serie A : 1 427 mouvements, 20 clubs
- Turquie — 1. Lig : 1 172 mouvements, 18 clubs
- Total : 3 204 mouvements, 52 clubs
- 2 014 identifiants de joueurs distincts dans le registre de mouvements

## Constat sur les fichiers disponibles

L'archive API.SH / Transfermarkt contient les fichiers `transfers.json`, `squad.json` et `record.json` pour les clubs concernés. Les fichiers `squad.json` donnent des informations d'effectif et d'identité, mais l'archive ne fournit pas les statistiques sportives individuelles nécessaires (minutes, apparitions, buts, passes décisives, xG, xA, tirs, passes clés, occasions créées, duels, notes). Ces mesures ne doivent donc pas être inventées ni déduites du poste, de l'âge ou du transfert.

Aucun flux de statistiques individuelles certifié n'a été trouvé dans cette archive ni dans les recherches de code des deux dépôts effectuées pour cette étape.

## Clé de rapprochement

Utiliser en priorité la clé composée :

`season + championship + club_id + player_id`

Ne pas joindre sur le nom seul. Un même joueur peut apparaître dans plusieurs clubs et dans plusieurs mouvements. Les 3 204 lignes brutes restent conservées; les vues analytiques peuvent signaler les doublons exacts sans supprimer les données sources.

## Couche individuelle — mesures à collecter

Pour chaque joueur et chaque club de la saison :

- apparitions, titularisations et minutes;
- buts et passes décisives;
- xG et xA, en conservant la source et sa définition;
- tirs et tirs cadrés;
- passes clés et occasions créées;
- duels et duels gagnés;
- note moyenne, avec fournisseur et méthode de calcul.

Les valeurs absentes restent `null`. Chaque mesure doit porter sa source, son périmètre (joueur + club + championnat + saison) et son statut de validation. Ne jamais mélanger des xG provenant de fournisseurs différents comme s'ils étaient équivalents.

## Couche collective — équipe

Évaluer séparément l'évolution de l'équipe à partir des matchs de championnat : buts marqués/encaissés, différence de buts, fréquence de matchs avec plus de 2,5 buts, et indicateurs de jeu disponibles et validés. Les coupes et amicaux restent hors périmètre. Les statistiques collectives ne doivent pas être attribuées automatiquement à un joueur.

## Règles d'interprétation

1. Une arrivée ou un départ est un contexte, jamais une preuve de renforcement ou d'affaiblissement.
2. L'impact individuel est évalué avec les statistiques du joueur **dans le club concerné**, pas avec ses totaux globaux toutes équipes confondues.
3. L'impact collectif est une couche distincte; ne pas attribuer une variation d'équipe à un seul transfert sans analyse complémentaire.
4. Les dates de transfert ne sont pas requises pour ce registre d'entraînement; aucune collecte de ces dates n'est prévue.
5. Les montants, cotes, bookmakers et H2H sont interdits et ne doivent pas entrer dans les fichiers ou calculs.
6. Pour chaque match historique, toute variable utilisée par le modèle doit être démontrablement disponible avant le coup d'envoi. Les statistiques de fin de saison ne peuvent pas être recopiées comme variables pré-match.
7. Tant que les statistiques individuelles ne sont pas obtenues et auditées, la couche joueur reste **NOT_COLLECTED** et ne peut pas être utilisée pour l'entraînement.

## Prochaine étape technique

Obtenir un flux de statistiques joueur-saison-par-club pour ces trois championnats, contrôler la couverture des 2 014 identifiants et créer une table de correspondance. Ne pas appeler une API payante ou consommer un quota sans vérifier le coût et obtenir l'autorisation explicite.
