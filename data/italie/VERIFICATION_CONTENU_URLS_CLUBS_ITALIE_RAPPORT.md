# Vérification du contenu réel des URL candidates — Italie

Contrôle HTTP/HTML en lecture seule sur un échantillon déterministe stratifié par domaine. Les libellés de catégorie sont des aides de triage fondées sur URL/titre/H1/description ; ils ne certifient ni affiliation, ni transfert, ni disponibilité H-3.

- URL candidates dans le registre source : 21188.
- Domaines effectivement représentés : 6.
- Pages testées : 1500 (plafond 250 par domaine).
- Méthode : GET HTML, réponse limitée à 1000000 octets/page, timeout 18s, 4 requêtes concurrentes maximum.
- Aucun formulaire soumis, aucune connexion, aucun téléchargement de document, aucune écriture de données source.
- Les statuts 403/429/5xx et erreurs réseau sont conservés ; aucun contournement ni rotation de proxy.

## Résultats par domaine

| Domaine | Testées | HTTP 2xx | 403 | 404 | 429 | Erreurs/fetch | Roster | Transferts | News générales | Autres |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cagliaricalcio.com | 250 | 246 | 0 | 4 | 0 | 0 | 113 | 8 | 39 | 54 |
| hellasverona.it | 250 | 143 | 0 | 107 | 0 | 0 | 67 | 6 | 68 | 2 |
| pisasportingclub.com | 250 | 250 | 0 | 0 | 0 | 0 | 171 | 47 | 0 | 31 |
| sscnapoli.it | 250 | 250 | 0 | 0 | 0 | 0 | 183 | 4 | 59 | 2 |
| uscremonese.it | 250 | 250 | 0 | 0 | 0 | 0 | 47 | 9 | 1 | 107 |
| uslecce.it | 250 | 250 | 0 | 0 | 0 | 0 | 227 | 19 | 0 | 2 |

## Interprétation

Un HTTP 2xx confirme seulement qu'une réponse a été obtenue. Une page classée ROSTER_PAGE_CANDIDATE ou TRANSFER_NEWS_CANDIDATE reste à examiner sémantiquement ; les dates extraites des métadonnées ne sont pas réputées effectives sans vérification de leur sens.
L'échantillon ne permet pas de conclure sur les URL non testées ni sur les clubs absents du registre URL initial. Aucun statut H-3 n'est attribué.

- Fichier détaillé : VERIFICATION_CONTENU_URLS_CLUBS_ITALIE.csv.
