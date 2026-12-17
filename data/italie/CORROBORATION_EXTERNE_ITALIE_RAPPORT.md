# Corroboration externe Italie — extraction FIGC et annonces officielles Inter

## Périmètre et prudence sémantique

Extraction automatisée en lecture seule depuis les PDF publics FIGC 2023, 2024 et 2025 et les archives d'actualités mercato officielles de l'Inter. Pour Inter, seules les deux premières pages de résultats de chaque saison 2023/24, 2024/25 et 2025/26 ont été indexées : cet index est partiel, non exhaustif.
Les dates FIGC sont explicitement des dates de souscription de mandat d'agent sportif. Elles ne sont ni des dates effectives de transfert ni des dates d'inscription fédérale.
Les dates des actualités Inter sont des dates de publication/annonce. Elles ne prouvent pas à elles seules la date effective du mouvement.
Aucun montant, salaire, valeur marchande, frais, dépense ou recette n'est extrait ni intégré.

## Extraction FIGC

- Lignes datées extraites : **2401**.
- Lignes avec correspondance exacte de nom à un ou plusieurs joueurs des snapshots : **1238**.
- Lignes avec correspondance exacte du nom et du club FIGC avec un snapshot : **1166**.
- Ces nombres comptent des lignes PDF, pas des joueurs distincts ni des transferts uniques ; des répétitions existent dans les PDF et plusieurs snapshots peuvent contenir le même joueur.\n- Correspondance exacte signifie égalité des tokens du nom dans le préfixe joueur de la ligne extraite. La concordance nom + club est un indice plus précis, mais ne certifie pas à elle seule l'affiliation historique ou la date effective du mouvement.
- Fichier détaillé : [FIGC_MANDATE_CORROBORATION_CANDIDATES.csv](FIGC_MANDATE_CORROBORATION_CANDIDATES.csv).
- Textes PDF extraits : FIGC_SERIE_A_TRANSAZIONI_2023_EXTRACTED.txt, FIGC_SERIE_A_TRANSAZIONI_2024_EXTRACTED.txt, FIGC_SERIE_A_TRANSAZIONI_2025_EXTRACTED.txt.

## Annonces officielles Inter

- Entrées de l'index après dédoublonnage strict URL/titre : **114**.
- Titres avec correspondance exacte d'un nom du registre joueur : **50**.
- Les résultats sont des annonces de club et ne couvrent que l'Inter ; ils ne sont pas extrapolés aux autres clubs. L'index est limité aux pages 1 et 2 de chaque archive et ne représente pas l'intégralité de l'historique mercato.
- Fichier détaillé : [INTER_OFFICIAL_TRANSFER_NEWS_INDEX.csv](INTER_OFFICIAL_TRANSFER_NEWS_INDEX.csv).

## Décision de qualité

- Les lignes FIGC sont conservées comme preuves secondaires d'une relation joueur/club/mandat à une date donnée.
- Les annonces Inter sont conservées comme preuves primaires de publication du club.
- Aucune date n'est convertie en date effective de transfert.
- Les correspondances de noms doivent être revues lorsque plusieurs identifiants/saisons sont possibles.
- Les affiliations historiques des 2 531 joueurs ne sont pas certifiées par cette opération.
- H-3 certifié : **0** ; cette opération n'autorise aucun prédicteur pré-match.
- Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement et aucune fusion de PR.
