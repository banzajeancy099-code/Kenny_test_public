# Évaluation de l'impact des joueurs et des équipes — KTE 2023/24

## Statut

**COLLECTED_EXPLORATORY_NOT_CERTIFIED** — les statistiques individuelles ont été collectées depuis Bzzoiro et rapprochées du registre de mercato lorsque l'identité du joueur et le club correspondent exactement. Cela ne certifie aucune variable pour l'entraînement KTE.

- Entraînement lancé : non
- Écriture Neon : non
- Déploiement : non
- Cotes / bookmakers / marchés : non demandés et interdits
- H2H : non demandé et interdit
- Dates de transfert : non recherchées
- Montants de transfert : exclus

## Périmètre

| Championnat | Clubs | Lignes joueur-club | Mouvements mercato |
|---|---:|---:|---:|
| Grèce — Stoiximan Super League | 14/14 | 478 | 605 |
| Italie — Serie A | 20/20 | 788 | 1 427 |
| Turquie — Trendyol 1. Lig | 18/18 | 687 | 1 172 |
| **Total** | **52/52** | **1 953** | **3 204** |

Collecte Bzzoiro : 55 requêtes API en lecture seule (3 listes de clubs et 52 réponses statistiques de clubs). Les lignes comportent 1 876 identifiants de joueurs Bzzoiro distincts; chaque ligne a un identifiant et un nom de joueur.

## Source et champs collectés

Source : Bzzoiro Football API v2, route de statistiques de saison par club avec filtres season_id et league_id.

Champs disponibles selon le joueur : apparitions, minutes, note moyenne, buts, passes décisives, tirs, tirs cadrés, passes clés, passes, passes réussies, duels gagnés/perdus, duels aériens, tacles, interceptions, dégagements, récupérations, fautes, cartons, grosses occasions créées/manquées, xG et xA.

- xG correspond à expected_goals.
- xA correspond à expected_assists.
- La note moyenne est disponible pour 1 626 lignes sur 1 953; les autres restent nulles.
- xG et xA sont renvoyés par la source pour les 1 953 lignes, mais les zéros sont conservés tels quels et ne sont pas transformés en valeurs manquantes.
- Le champ goals_conceded a été écarté des statistiques individuelles car son comportement observé était identique pour plusieurs joueurs d'une même équipe; sa sémantique individuelle n'est pas suffisamment sûre.

## Rapprochement avec le mercato

Les identifiants de joueurs Bzzoiro et Transfermarkt sont propres à chaque fournisseur; ils ne sont pas considérés comme interchangeables.

La jointure utilise une clé de club explicite et le nom normalisé du joueur dans ce club et ce championnat. Aucun rapprochement par nom seul n'est autorisé.

| Championnat | Mouvements | Correspondances exactes joueur + club | Taux |
|---|---:|---:|---:|
| Grèce | 605 | 292 | 48,3 % |
| Italie | 1 427 | 542 | 38,0 % |
| Turquie | 1 172 | 487 | 41,6 % |
| **Total** | **3 204** | **1 321** | **41,2 %** |

- 1 321 lignes de mouvement ont une correspondance exacte.
- Ces correspondances concernent 992 identifiants de joueurs Transfermarkt distincts.
- 1 060 lignes statistiques joueur-club sont liées à au moins un mouvement.
- 893 lignes statistiques joueur-club n'ont pas de mouvement exact correspondant dans le registre disponible.
- 152 rapprochements proches ont été placés dans une liste de revue manuelle; ils ne sont pas fusionnés automatiquement.

Les non-correspondances ne prouvent pas que le joueur n'a eu aucun impact : elles peuvent provenir d'une absence de statistiques, d'un nom transcrit différemment, d'une différence de couverture ou d'un mouvement sans minutes jouées dans le club.

## Limite temporelle et utilisation

Les réponses collectées sont des totaux de saison complets par joueur et par club. Elles décrivent la saison terminée, mais ne disent pas ce qui était connu avant chaque coup d'envoi.

1. Elles peuvent servir à une analyse descriptive rétrospective de la contribution d'un joueur dans un club.
2. Elles ne sont pas utilisables telles quelles comme variables pré-match pour entraîner KTE.
3. Pour l'entraînement historique, il faudra des journaux par match et reconstruire des cumuls strictement antérieurs à chaque coup d'envoi.
4. Une arrivée ou un départ reste un contexte, jamais une preuve automatique de renforcement ou d'affaiblissement.
5. L'impact individuel et l'évolution collective de l'équipe restent deux analyses distinctes.
6. Les coupes et amicaux restent hors de ce périmètre de ligue.

## Conservation et conformité

Le dépôt public conserve uniquement ce rapport agrégé, pas les lignes brutes de statistiques joueur. Les données brutes sont conservées séparément pour l'usage interne du projet et ne sont pas publiées comme dataset.

**Conclusion :** la couche de statistiques joueur 2023/24 est collectée pour 52 clubs et peut soutenir une analyse exploratoire. Elle n'est pas certifiée pour l'entraînement pré-match.
