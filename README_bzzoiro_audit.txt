AUDIT BZZOIRO — SERIE A 2023/24 — 859 MOUVEMENTS SANS DATE

Ce paquet contient :
- input/kte_italie_serie_a_2023_24_dates_pass7.csv : fichier source complet (1 427 lignes)
- scripts/audit_bzzoiro_serie_a_mercato_2023_24.py : audit API en lecture seule
- reports/preflight.json : précontrôle local avant appels API

PRÉREQUIS
- Python 3.10 ou plus récent (bibliothèques standard uniquement)
- Variable d'environnement BZZOIRO_API_KEY_5 définie dans Termux.
- Ne jamais afficher/copier la valeur de la clé dans le terminal ou dans un message.

EXÉCUTION DANS TERMUX
1. Extraire le ZIP dans un dossier de travail.
2. Vérifier sans afficher la clé :
   test -n "$BZZOIRO_API_KEY_5" && echo "Clé Bzzoiro chargée" || echo "Clé Bzzoiro absente"
3. Lancer :
   python scripts/audit_bzzoiro_serie_a_mercato_2023_24.py \
     --input input/kte_italie_serie_a_2023_24_dates_pass7.csv \
     --out reports/bzzoiro_serie_a_2023_24_859_audit.json \
     --rows-out reports/bzzoiro_serie_a_2023_24_859_rows.csv

CE QUE FAIT LE SCRIPT
- Résout l'identifiant de Serie A via /leagues/.
- Interroge /transfers/ sur 2023-07-01 à 2024-06-30.
- Pour les identifiants Bzzoiro déjà présents, interroge /players/{id}/ puis
  /players/{id}/transfers/ une seule fois par identifiant distinct.
- Compare sens du mouvement, clubs, dates et type brut du transfert.
- N'accorde CONFIRMED que si le profil Bzzoiro expose explicitement un identifiant
  Transfermarkt égal, et que les contrôles identité/mouvement/date/type passent.
- Les rapprochements nom + clubs sans preuve d'identifiant restent PARTIAL.
- CONFLICT signale plusieurs dates incompatibles pour le même mouvement.
- NOT_FOUND signifie qu'aucune trace concordante n'a été trouvée dans les données
  interrogées; cela ne prouve pas que le transfert n'a jamais existé.

GARDE-FOUS
- Aucun appel aux endpoints de cotes.
- Aucune écriture Neon, aucun entraînement, aucun déploiement.
- Le CSV source n'est jamais modifié et aucune date n'est estimée.
- Les dates candidates restent séparées des dates confirmées.
- Le rapport ne contient jamais la clé API.
