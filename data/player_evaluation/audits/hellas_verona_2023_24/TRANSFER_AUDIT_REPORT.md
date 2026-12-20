# Hellas Verona 2023/24 — reconstruction du registre mercato

## Provenance

Reconstruction des 89 observations du fichier `transfers.json` de l'archive GitHub Actions `Kenny_football_v4`, artefact `16603426733`, run `48941047372`, chemin `clubs/lot7_italy_serie_a/2023/hellas_verona_276/transfers.json`.

Le registre CSV compagnon conserve une ligne par observation. Aucune ligne n'a été supprimée ni fusionnée par nom.

## Résultats

| Contrôle | Résultat |
|---|---:|
| Observations brutes | 89 |
| Arrivées | 44 |
| Départs | 45 |
| Lignes avec `transfer_id` dans l'URL source | 63 |
| Mentions `End of loan` | 30 |
| Événements datés par annonce officielle du club | 4 |
| IDs de transfert présents, date à vérifier | 32 |
| Lignes sans ID de transfert ni date exploitable | 23 |

Les 30 mentions de fin de prêt se répartissent en 19 lignes au 30/06/2023 (arrivées), une au 29/06/2023 (arrivée), une au 30/06/2024 (arrivée) et neuf au 30/06/2023 (départs). Ces dates sont conservées dans `end_of_loan_date`, jamais copiées dans `effective_date`. Elles ne prouvent pas 30 mouvements ordinaires de la saison 2023/24. Les dates de juin 2023 précèdent la saison ; le 30/06/2024 est une date de fin de prêt en bordure/après la fin du championnat.

## Événements corroborés par une annonce officielle

| Observation | Joueur | Mouvement | Date d'annonce |
|---|---|---|---|
| A04 | Dani Silva | Vitória Guimarães → Hellas Verona | 2024-01-25 |
| A06 | Tomáš Suslov | FC Groningen → Hellas Verona, conversion du prêt en acquisition définitive | 2024-01-31 |
| A07 | Jayden Braaf | Borussia Dortmund → Hellas Verona, acquisition définitive | 2023-07-02 |
| D15 | Jayden Braaf | Hellas Verona → Fortuna Sittard, prêt | 2024-01-23 |

Sources officielles :
- https://www.hellasverona.it/en/news/dani-silva-is-a-new-yellow-blue-midfielder
- https://hellasverona.it/news/ufficiale-tomas-suslov-riscattato-da-fc-groningen
- https://hellasverona.it/news/jayden-braaf-a-titolo-definitivo-allhellas-verona
- https://www.hellasverona.it/news/jayden-braaf-in-prestito-al-fortuna-sittard

Ces dates sont des dates d'annonce officielle, pas nécessairement des dates d'enregistrement fédéral.

## Doublons et mouvements successifs

- Jayden Braaf : arrivée définitive puis départ en prêt, deux événements confirmés distincts.
- Tomáš Suslov : deux observations d'arrivée depuis Groningen. La conversion du prêt est annoncée le 31/01/2024 ; l'autre ligne demeure une observation de prêt à dater précisément.
- Yayah Kallon et Christian Pierobon : les observations dans les deux directions sont conservées séparément. Les dates exactes des séquences doivent encore être prouvées par les IDs ou des annonces officielles.

La clé de rapprochement ne doit jamais être le seul `player_id` : utiliser joueur, direction, club contrepartie, type d'opération et `transfer_id` lorsqu'il existe.

## Statuts du registre

- `CONFIRMED_OFFICIAL` : mouvement corroboré par une annonce officielle ; date = date d'annonce.
- `LOAN_RETURN_OUTSIDE_TARGET_SEASON` : la source donne une fin de prêt ; date stockée séparément, sans la confondre avec une date de transfert.
- `TRANSFER_ID_AVAILABLE_DATE_NOT_YET_VERIFIED` : ID Transfermarkt disponible, date non vérifiée.
- `SOURCE_ROW_WITHOUT_TRANSFER_ID_OR_DATE` : aucune date ni URL d'événement dans la ligne source.

## Décision

Les 89 observations ne sont pas 89 mouvements uniques et datés. Les 30 lignes `End of loan` sont des métadonnées de fin de prêt, non des transferts ordinaires à compter automatiquement. Les 32 lignes avec ID doivent être vérifiées sur leur page de mouvement exacte ; les 23 sans ID ni date restent non vérifiées. Aucune date n'a été estimée.

Aucun appel Bzzoiro, aucune écriture Neon, aucun entraînement, aucun déploiement et aucune modification de `main` n'ont été effectués.
