# Hellas Verona 2023/24 — rapprochement complet du registre mercato

## Provenance et méthode

Registre reconstruit à partir de l'archive GitHub Actions `Kenny_football_v4`, artefact `16603426733`, run `48941047372`, fichier `clubs/lot7_italy_serie_a/2023/hellas_verona_276/transfers.json`.

Les 89 observations sont conservées séparément. Les identifiants Transfermarkt servent de clés de recherche, pas de preuve autonome. Les dates des historiques secondaires, les annonces officielles et les retours de prêt ont des types de date distincts. Les dates inconnues restent vides.

## État final des 89 observations

| Statut | Nombre |
|---|---:|
| Date listée dans une source secondaire | 52 |
| Date d'annonce officielle du club | 4 |
| Retour de prêt daté hors période cible, conservé séparément | 30 |
| Retour de prêt Triestina → Verona | 1 |
| Fin/retour de prêt liée à la conversion de Suslov | 1 |
| Mouvement interne Primavera / équipe première non daté | 1 |
| **Total** | **89** |

Les 23 observations qui n'avaient ni identifiant de transfert ni date ont été examinées. 22 disposent désormais d'une date dans un historique secondaire ; la 23e (Joselito) est un mouvement interne de roster non daté, et non un transfert externe confirmé.

Les 32 observations candidates avec identifiant Transfermarkt qui nécessitaient une date ont été rapprochées : 31 dates ont été retrouvées dans les historiques secondaires ; Jayden Braaf (A07) avait déjà une annonce officielle datée. Joselito (A22) a un identifiant mais son rattachement à Verona Primavera signifie qu'il ne doit pas être assimilé à un transfert externe.

## Observations datées dans les sources secondaires

### Arrivées

| Observation | Joueur | Date listée |
|---|---|---|
| A01 | Ondrej Duda | 2023-07-01 |
| A02 | Tijjani Noslin | 2024-01-23 |
| A03 | Yayah Kallon | 2023-07-01 |
| A05 | Stefan Mitrović | 2024-02-01 |
| A08 | Elayis Tavşan | 2024-01-23 |
| A09 | Reda Belahyane | 2024-01-24 |
| A10 | Michael Folorunsho | 2023-08-16 |
| A11 | Riccardo Saponara | 2023-07-21 |
| A12 | Jordi Mboula | 2023-07-11 |
| A13 | Juan Manuel Cruz | 2023-09-12 |
| A14 | Karol Świderski | 2024-02-01 |
| A15 | Suat Serdar | 2023-08-22 |
| A16 | Federico Bonazzoli | 2023-08-10 |
| A17 | Fabien Centonze | 2024-02-01 |
| A18 | Rúben Vinagre | 2024-01-26 |
| A19 | Tomáš Suslov | 2023-09-01 |
| A20 | Jackson Tchatchoua | 2023-08-31 |
| A21 | Charlys | 2023-09-01 |

### Départs

| Observation | Joueur | Date listée |
|---|---|---|
| D01 | Cyril Ngonge | 2024-01-19 |
| D02 | Ivan Ilić | 2023-07-01 |
| D03 | Giovanni Simeone | 2023-07-01 |
| D04 | Isak Hien | 2024-01-02 |
| D05 | Matteo Cancellieri | 2023-07-01 |
| D06 | Gianluca Caprari | 2023-07-01 |
| D07 | Josh Doig | 2024-01-20 |
| D08 | Filippo Terracciano | 2024-01-08 |
| D09 | Ibrahim Sulemana | 2023-07-01 |
| D10 | Bruno Amione | 2024-02-01 |
| D11 | Adrien Tamèze | 2023-07-23 |
| D12 | Martin Hongla | 2024-01-12 |
| D13 | Milan Đurić | 2024-01-26 |
| D14 | Ivor Pandur | 2023-07-01 |
| D17 | Riccardo Saponara | 2024-01-30 |
| D18 | Jordi Mboula | 2024-02-01 |
| D19 | Miguel Veloso | 2023-08-02 |
| D20 | Adama Sane | 2023-08-31 |
| D21 | Davide Faraoni | 2024-01-13 |
| D22 | Kevin Lasagna | 2023-08-15 |
| D23 | Federico Ceccherini | 2023-08-15 |
| D24 | Yayah Kallon | 2024-01-10 |
| D25 | Koray Günter | 2024-01-26 |
| D26 | Mert Çetin | 2023-07-10 |
| D27 | Kevin Rüegg | 2023-09-06 |
| D28 | Ajdin Hrustić | 2024-02-01 |
| D29 | Daniele Ghilardi | 2023-08-11 |
| D30 | David Flakus | 2023-08-11 |
| D31 | Christian Pierobon | 2023-07-27 |
| D33 | Philip Yeboah | 2023-08-31 |
| D34 | Bruno Conti | 2023-08-30 |
| D35 | Diego Fornari | 2023-08-16 |

Sources secondaires principales :
- Historique du mercato Hellas Verona par fenêtre : https://www.lalertefoot.com/equipe/hellas-verona-504/transferts
- Historique de Diego Fornari : https://www.besoccer.com/player/transfers/diego-fornari-884778
- Historique de Panagiotis Retsos : https://www.soccerway.com/player/retsos-panagiotis/W6dn3O5H/transfers/
- Historique d'Ondrej Duda : https://statsroom.com/player/ondrej-duda-33793

Ces dates sont celles listées par les historiques de transferts consultés. Elles ne sont pas assimilées à des dates d'enregistrement fédéral FIGC. Le CSV utilise `date_type=secondary_transfer_history_date` et `status=SECONDARY_SOURCE_DATE_VERIFIED`.

## Retours de prêt et conversions à ne pas confondre avec des transferts ordinaires

- 30 lignes de la source portent une mention `End of loan` datée entre le 29/06/2023 et le 30/06/2024. Leur date est conservée dans `end_of_loan_date`, séparément de `effective_date`.
- Christian Pierobon (A39) : retour de prêt Triestina → Verona le 30/01/2024, puis prêt à Juve Stabia le 31/01/2024. Ce sont deux événements distincts.
- Tomáš Suslov (D40) : fin/retour du prêt lié à Groningen le 31/01/2024, à traiter comme étape de conversion, pas comme départ ordinaire. L'acquisition définitive est également annoncée par le club le 31/01/2024 (A06).
- Joselito (A22) : le dossier source identifie Verona Primavera comme club contrepartie. Date et nature d'une promotion interne non prouvées ; date laissée vide.

Historique de Pierobon : https://www.besoccer.com/player/transfers/christian-pierobon-693524
Historique de Suslov : https://www.besoccer.com/player/transfers/tomas-suslov-540333

## Annonces officielles documentées

- Dani Silva — annonce du 25/01/2024.
- Tomáš Suslov — acquisition définitive annoncée le 31/01/2024.
- Jayden Braaf — acquisition définitive annoncée le 02/07/2023.
- Jayden Braaf — prêt à Fortuna Sittard annoncé le 23/01/2024.

Sources :
- https://www.hellasverona.it/en/news/dani-silva-is-a-new-yellow-blue-midfielder
- https://hellasverona.it/news/ufficiale-tomas-suslov-riscattato-da-fc-groningen
- https://hellasverona.it/news/jayden-braaf-a-titolo-definitivo-allhellas-verona
- https://www.hellasverona.it/news/jayden-braaf-in-prestito-al-fortuna-sittard

Les dates ci-dessus sont des dates d'annonce du club, pas nécessairement les dates d'enregistrement fédéral.

## Décision

Le rapprochement date-wise est désormais réalisé pour 88 observations sur 89, en distinguant dates secondaires, annonces officielles, fins/retours de prêt et conversion. Une observation reste non datée : Joselito, mouvement interne Verona Primavera à qualifier.

Le mercato n'est **pas certifié pour l'entraînement KPE** : les sources secondaires doivent encore être corroborées par les données officielles d'enregistrement lorsque disponibles, et le statut d'affiliation de Joselito reste à documenter. Les transferts ne démontrent pas à eux seuls l'impact sportif des joueurs.

Aucun appel Bzzoiro, aucune écriture Neon, aucun entraînement, aucun déploiement et aucune modification de `main` n'ont été effectués.
