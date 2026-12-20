# Hellas Verona 2023/24 — rapprochement des identifiants de transfert

## Périmètre et méthode

Reprise du registre reconstruit depuis l'archive `Kenny_football_v4`, artefact `16603426733`, fichier `clubs/lot7_italy_serie_a/2023/hellas_verona_276/transfers.json`.

Les 89 observations sont conservées séparément. Les identifiants Transfermarkt sont traités comme des clés de recherche, pas comme des preuves suffisantes de date. Les dates trouvées dans les historiques de transferts secondaires sont marquées comme telles. Les annonces officielles du club restent une classe de preuve distincte. Une date de retour de prêt n'est jamais transformée en date de recrutement ordinaire.

## Résultat du rapprochement

| Statut final | Nombre |
|---|---:|
| Date de transfert trouvée dans une source secondaire | 31 |
| Date d'annonce officielle déjà documentée | 4 |
| Mention de fin de prêt conservée séparément | 30 |
| Observation sans ID de transfert ni date | 23 |
| Mouvement interne Primavera / équipe première non daté | 1 |
| **Total des observations** | **89** |

Le CSV contient 63 URLs/IDs de transfert. Parmi les observations qui nécessitaient un rapprochement, 31 ont maintenant une date de mouvement dans un historique secondaire. Jayden Braaf (A07) avait déjà une annonce officielle datée. Joselito (A22) reste à part : son entrée est rattachée à Hellas Verona Primavera et ne doit pas être interprétée comme un transfert externe daté sans preuve supplémentaire.

## Dates secondaires retrouvées

### Arrivées

| ID observation | Joueur | Date listée |
|---|---|---|
| A01 | Ondrej Duda | 2023-07-01 |
| A03 | Yayah Kallon | 2023-07-01 |
| A10 | Michael Folorunsho | 2023-08-16 |
| A11 | Riccardo Saponara | 2023-07-21 |
| A12 | Jordi Mboula | 2023-07-11 |
| A13 | Juan Manuel Cruz | 2023-09-12 |
| A15 | Suat Serdar | 2023-08-22 |
| A16 | Federico Bonazzoli | 2023-08-10 |
| A19 | Tomáš Suslov | 2023-09-01 |
| A20 | Jackson Tchatchoua | 2023-08-31 |
| A21 | Charlys | 2023-09-01 |

### Départs

| ID observation | Joueur | Date listée |
|---|---|---|
| D02 | Ivan Ilić | 2023-07-01 |
| D03 | Giovanni Simeone | 2023-07-01 |
| D05 | Matteo Cancellieri | 2023-07-01 |
| D06 | Gianluca Caprari | 2023-07-01 |
| D09 | Ibrahim Sulemana | 2023-07-01 |
| D11 | Adrien Tamèze | 2023-07-23 |
| D14 | Ivor Pandur | 2023-07-01 |
| D16 | Panagiotis Retsos | 2023-07-01 |
| D19 | Miguel Veloso | 2023-08-02 |
| D20 | Adama Sane | 2023-08-31 |
| D22 | Kevin Lasagna | 2023-08-15 |
| D23 | Federico Ceccherini | 2023-08-15 |
| D26 | Mert Çetin | 2023-07-10 |
| D27 | Kevin Rüegg | 2023-09-06 |
| D29 | Daniele Ghilardi | 2023-08-11 |
| D30 | David Flakus | 2023-08-11 |
| D31 | Christian Pierobon | 2023-07-27 |
| D33 | Philip Yeboah | 2023-08-31 |
| D34 | Bruno Conti | 2023-08-30 |
| D35 | Diego Fornari | 2023-08-16 |

Sources secondaires principales :
- Historique du mercato Hellas Verona par fenêtre : https://www.lalertefoot.com/equipe/hellas-verona-504/transferts
- Diego Fornari : https://www.besoccer.com/player/transfers/diego-fornari-884778
- Panagiotis Retsos : https://www.soccerway.com/player/retsos-panagiotis/W6dn3O5H/transfers/
- Ondrej Duda : https://statsroom.com/player/ondrej-duda-33793

Les dates sont des dates de transfert telles que listées par ces historiques. Elles ne sont pas assimilées à des dates d'enregistrement FIGC certifiées. Elles sont donc enregistrées avec `date_type=secondary_transfer_history_date` et `status=SECONDARY_SOURCE_DATE_VERIFIED`.

## Événements officiels distincts

Quatre observations ont une date d'annonce officielle du club :
- Dani Silva — annonce du 25/01/2024.
- Tomáš Suslov — acquisition définitive annoncée le 31/01/2024.
- Jayden Braaf — acquisition définitive annoncée le 02/07/2023.
- Jayden Braaf — prêt à Fortuna Sittard annoncé le 23/01/2024.

Les annonces officielles sont des dates d'annonce, pas nécessairement les dates d'enregistrement fédéral :
- https://www.hellasverona.it/en/news/dani-silva-is-a-new-yellow-blue-midfielder
- https://hellasverona.it/news/ufficiale-tomas-suslov-riscattato-da-fc-groningen
- https://hellasverona.it/news/jayden-braaf-a-titolo-definitivo-allhellas-verona
- https://www.hellasverona.it/news/jayden-braaf-in-prestito-al-fortuna-sittard

## Anomalies qui restent ouvertes

1. **Joselito (A22)** : l'observation provient de la Primavera / équipe première. Il s'agit possiblement d'un mouvement interne de roster, pas d'un transfert externe. La date reste `NULL`.
2. **23 observations sans identifiant de transfert ni date** : elles restent `SOURCE_ROW_WITHOUT_TRANSFER_ID_OR_DATE`.
3. **30 mentions End of loan** : la date est conservée dans `end_of_loan_date`, séparée de `effective_date`. Ces retours de prêt ne sont pas comptés comme de nouveaux recrutements/départs ordinaires de 2023/24.
4. Les mouvements de joueurs apparaissant dans les deux directions restent des événements séparés lorsqu'ils concernent des clubs, dates ou opérations différents.

## Fichier de données

Le registre détaillé `HELLAS_VERONA_2023_24_TRANSFER_REGISTER.csv` conserve les 89 lignes, l'identifiant de l'observation, l'ID de joueur, l'ID Transfermarkt lorsqu'il existe, la date, le type de date, le statut et l'URL de preuve. Les dates inconnues restent vides.

## Décision

Le rapprochement des dates secondaires est terminé pour 31 observations avec ID. Le rapprochement est partiellement résolu pour le corpus global, mais le mercato n'est **pas certifié** : 23 observations restent sans preuve, Joselito reste un mouvement interne non daté, et les dates secondaires ne remplacent pas un registre FIGC.

Aucun appel Bzzoiro, aucune écriture Neon, aucun entraînement, aucun déploiement et aucune modification de `main` n'ont été effectués.
