# Serie A 2023/24 — audit des dates d'effet et d'enregistrement

## Objet
Compléter le registre indépendant des 21 lignes prioritaires en distinguant l'annonce publique d'un mouvement, le dépôt administratif, la date à laquelle l'accord devient exécutoire et la première date d'éligibilité sportive. Aucune référence Bzzoiro n'est utilisée.

## Règle FIGC déterminante
Les NOIF, art. 95, indiquent que les accords de transfert/cession doivent être écrits sur les formulaires prévus et transmis par voie télématique. Pour les opérations professionnelles, le dépôt auprès de la ligue de la société cessionnaire doit intervenir dans les cinq jours de la signature et au plus tard à la date limite de la fenêtre. La date de dépôt est prouvée par l'enregistrement au protocole de l'organisme. Le document déposé est celui qui permet la variation du tesseramento.  
Source réglementaire : https://www.figc.it/media/220649/tit7_noif_art_da91_a118_-aggiornato-al-cu128a-del-24-11-2023.pdf

L'art. 104 (texte FIGC 2023) précise que les effets du transfert ou de la cession de contrat commencent à la date où la fédération, la ligue ou la division compétente rend l'accord exécutoire ; le joueur ne peut jouer pour le club cessionnaire qu'à partir du jour suivant le visa d'exécutivité.  
Source : https://www.figc.it/media/220649/tit7_noif_art_da91_a118_-aggiornato-al-cu128a-del-24-11-2023.pdf

Les périodes de dépôt des transferts professionnels pour 2023/24 étaient :
- 1 juillet – 1 septembre 2023, 20:00 ;
- 2 janvier – 1 février 2024, 20:00.
Source FIGC : https://files.figc.it/version/c%3AMmIzMDIwODMtMTk5YS00%3AYTBkOGY3YWYtZTNlNi00/186-termini-e-disposizioni-regolamentari-tesseramento-societ%C3%A0-professi.pdf

Le communiqué FIGC publié le 1 février 2024 confirme la limite du second mercato au 1 février 2024 à 20:00 et prévoit une adaptation spécifique des listes pour certains clubs jouant le 2 février.  
Source : https://www.lega-pro.com/com/2324-188L.pdf

## Champs temporels obligatoires à partir de maintenant
- `announcement_date`: date de publication de l'annonce publique du club ;
- `agreement_signed_at`: date de signature, uniquement si un document l'établit ;
- `deposit_protocol_at`: date/heure de dépôt, uniquement avec preuve du protocole ;
- `registration_effective_at`: date à laquelle l'organe compétent rend le mouvement exécutoire ;
- `first_eligible_date`: premier jour où le joueur peut jouer pour le nouveau club, si le visa est connu ;
- `source_timezone`: fuseau horaire du document original, si horodatage ;
- `temporal_evidence_status`: niveau de preuve et motif.

Aucune date ne doit être copiée d'un champ à l'autre. En particulier, ne pas calculer `registration_effective_at` à partir de `announcement_date`, et ne pas calculer `first_eligible_date` si le visa d'exécutivité n'est pas retrouvé.

## Application aux 21 lignes prioritaires
Les annonces officielles déjà archivées prouvent plusieurs annonces et formulations de mouvement, mais ne donnent pas systématiquement le numéro de protocole ni la date de visa d'exécutivité. Les sources institutionnelles consultées en ligne établissent le cadre réglementaire et les fenêtres, mais ne constituent pas les dossiers individuels de tesseramento.

En conséquence :
- les dates inscrites dans le registre indépendant restent des dates d'annonce ou des dates affichées dans les communiqués, pas des dates d'effet certifiées ;
- les opérations italiennes doivent être rapprochées du protocole FIGC/Lega Serie A ou d'un document officiel individuel ;
- pour les opérations transfrontalières (Orlando City, Kayserispor, Aston Villa, Schalke, Sporting, etc.), il faut obtenir la preuve de l'enregistrement de la fédération/ligue compétente et, le cas échéant, de la fédération étrangère de destination ;
- une liste de mercato de presse ou une fiche carrière ne remplace pas la preuve de dépôt ou d'exécutivité ;
- les prêts, retours anticipés et résiliations exigent une preuve propre à chaque événement.

## Résultat de cette passe
- Règle FIGC sur l'effet juridique identifiée : oui.
- Fenêtres de dépôt 2023/24 identifiées : oui.
- Accès à un protocole individuel ou à un visa d'exécutivité pour chacune des 21 lignes : non établi dans les sources publiques consultées.
- Dates d'effet certifiées dans le registre : 0/21.
- Dates de première éligibilité certifiées : 0/21.
- Lignes autorisées KTE : 0/21.

## Prochaine collecte documentaire
Pour chaque mouvement, rechercher prioritairement :
1. communiqué officiel FIGC/Lega avec numéro de protocole ou liste nominative de tesseramento ;
2. registre officiel de la fédération du pays de destination pour les transferts internationaux ;
3. feuille de match officielle uniquement comme preuve complémentaire de participation, jamais comme substitut à la date d'effet ;
4. document du club ou de la ligue qui indique explicitement le type de contrat et sa date d'effet.

## Sécurité
Aucune écriture Neon, aucun entraînement, aucun déploiement, aucune cote, aucune collecte Bzzoiro. Le présent document est un audit réglementaire et de disponibilité des preuves, pas une certification de transfert individuel.
