# Hellas Verona 2023/24 — rapprochement effectif, mercato et statistiques Bzzoiro

**Statut : AUDIT DE RAPPROCHEMENT — NON CERTIFIÉ POUR KPE**  
**Périmètre :** Hellas Verona, Serie A 2023/24 ; registre mercato enrichi (89 observations), archive d'effectif (50 lignes) et extraction Bzzoiro saison (46 joueurs).

## 1. Résultat synthétique

| Contrôle | Résultat |
|---|---:|
| Lignes de l'archive d'effectif | 50 |
| Joueurs Bzzoiro rapprochés à l'effectif | 46 |
| Joueurs d'effectif sans ligne statistique Bzzoiro | 4 |
| Joueurs Bzzoiro avec minutes positives | 36 |
| Joueurs Bzzoiro avec 0 minute | 10 |
| Observations mercato rapprochées à l'effectif et aux stats | 38 |
| Observations rapprochées à l'effectif mais sans stats Bzzoiro | 8 |
| Observations absentes de l'archive d'effectif de 50 lignes | 43 |

Les 89 observations ne sont pas 89 joueurs uniques : ce sont des événements de mercato, et un même joueur peut apparaître plusieurs fois (arrivée, départ, prêt, retour ou conversion).

## 2. Joueurs présents dans l'effectif de 50 lignes mais sans statistiques Bzzoiro

- Federico Ceccherini — observation D23.
- Koray Günter — observations A27 et D25.
- Ajdin Hrustic — observations A35 et D28.
- Jayden Braaf — observations A07, D15 et D44.

Ces quatre cas sont des absences de ligne statistique dans l'extraction Bzzoiro consultée. Elles ne doivent pas être converties en minutes nulles ou en zéro de performance. Les historiques de transferts indiquent des mouvements/prêts, mais il faut encore vérifier les dates d'affiliation exactes et la fenêtre sportive avant de conclure qu'ils étaient disponibles pour l'équipe première.

## 3. Joueurs Bzzoiro avec zéro minute

Dix joueurs ont une ligne de match mais 0 minute dans l'agrégat fourni : Junior Ajayi, Giacomo Toniolo, Siren Diao, Nicolò Calabrese, Nicola Patanè, Christian Corradi, Denis Cazzadori, Joselito Gómez, Alessandro Berardi et Mattia Chiesa.

Le champ `matches` n'est donc pas équivalent à une apparition avec temps de jeu : il peut représenter une présence dans une feuille/agrégat. Les dix cas doivent rester distincts des joueurs ayant des minutes positives. Ne pas attribuer de minutes estimées.

## 4. Les 43 observations hors de l'archive de 50 lignes

Le statut `NOT_IN_50_PLAYER_SQUAD_ARCHIVE` signifie uniquement que le joueur n'est pas retrouvé dans cette liste de 50 noms. Il ne prouve pas à lui seul une erreur de transfert ou une absence de toute affiliation au club. Les observations hors effectif incluent des événements de prêts antérieurs, retours de prêt, départs pré-saison et mouvements de jeunes/joueurs n'ayant pas intégré l'effectif statistique consulté.

Il faut conserver les observations comme événements distincts, sans les agréger à un effectif saisonnier certifié tant que leur date d'effet et leur nature juridique ne sont pas établies.

## 5. Anomalie majeure : dates `joined` postérieures à la saison

Neuf lignes de l'archive d'effectif ont une date `joined` postérieure au dernier match de Serie A du 26/05/2024 :

- Giacomo Toniolo — 01/07/2024
- Paweł Dawidowicz — 18/08/2026
- Christian Corradi — 01/07/2024
- Jackson Tchatchoua — 01/07/2024
- Charlys — 18/07/2024
- Suat Serdar — 01/07/2024
- Alphadjo Cisse — 01/07/2024
- Jordi Mboula — 01/07/2024
- Junior Ajayi — 01/07/2024

Certaines lignes ont malgré cela des statistiques Bzzoiro 2023/24 (par exemple Dawidowicz, Tchatchoua, Serdar et Mboula). La colonne `joined` de cette archive ne peut donc pas être utilisée comme date historique d'arrivée dans l'effectif 2023/24. Elle semble refléter une date de transfert/affiliation ultérieure, une donnée de profil actuelle ou un autre référentiel temporel. Le cas Dawidowicz (2026) doit être vérifié en priorité.

## 6. Interprétation et décision KPE

1. Le rapprochement des identités est exploitable comme index de travail : 46 identités Bzzoiro sont reliées aux 50 lignes de l'archive.
2. Les 4 joueurs sans ligne Bzzoiro restent `MISSING_SOURCE_RECORD`, pas `0 minutes`.
3. Les 10 joueurs à 0 minute doivent être conservés avec zéro explicite uniquement si la sémantique du champ Bzzoiro est confirmée ; sinon `ZERO_MINUTES_UNVERIFIED`.
4. Les 43 observations hors liste ne doivent pas être supprimées : elles restent des événements non rattachés à cet instantané d'effectif.
5. La colonne `joined` est invalidée pour l'usage temporel historique tant que sa provenance et sa sémantique ne sont pas corrigées.
6. Aucune de ces tables n'est autorisée à devenir une vérité terrain KPE ni à déclencher un entraînement à ce stade.

## 7. Sources de travail utilisées

- `HELLAS_VERONA_2023_24_TRANSFER_REGISTER_ENRICHED.csv` — registre de 89 observations, 34 colonnes.
- `HELLAS_VERONA_2023_24_50_PLAYER_SQUAD_RECONCILIATION.csv` — rapprochement des 50 lignes d'effectif.
- `HELLAS_VERONA_2023_24_89_OBSERVATIONS_RECONCILED.csv` — rapprochement événement par événement.
- `HELLAS_VERONA_2023_24_BZZOIRO_46_PLAYER_SQUAD.csv` — extraction des 46 joueurs Bzzoiro.

**Conclusion :** rapprochement d'identités largement réalisé, mais effectif historique non certifié en raison des dates `joined` incohérentes et des cas d'affiliation/absence de minutes qui nécessitent une validation temporelle. Entraînement KPE interdit sur ce lot en l'état.
