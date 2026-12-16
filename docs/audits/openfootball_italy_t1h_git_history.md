# OpenFootball Italy — collecte des preuves Git pour T-1h

## Objectif
Déterminer si chaque information d'un match de Serie A 2023/24, 2024/25 ou 2025/26 était effectivement présente dans une version du dépôt au plus tard une heure avant le coup d'envoi.

## Méthode mise en place
Le script `scripts/audit_openfootball_t1h_history.py` interroge l'historique GitHub des fichiers Football.TXT suivants :
- `2023-24/1-seriea.txt`
- `2024-25/1-seriea.txt`
- `2025-26/1-seriea-full.txt`
- `2025-26/1-seriea.txt`

Il collecte les SHA, dates auteur/committer, messages de commit, URL de chaque commit, empreinte SHA-256 et taille du fichier courant. Le rapport est conservé comme artefact GitHub Actions.

## Interprétation obligatoire
Un commit antérieur à T-1h prouve au mieux que le contenu correspondant était présent dans le dépôt à cette date. Il ne prouve pas :
- la date de première publication par la source amont ;
- la date à laquelle OpenFootball a obtenu l'information ;
- que chaque ligne/champ du fichier était déjà présent dans cette version ;
- que l'heure du match est correctement interprétée en UTC.

Le script ne certifie donc aucun champ au seul vu des métadonnées de commit. Chaque match/champ reste `NOT_PROVEN` jusqu'à ce que son contenu soit retrouvé dans un snapshot antérieur à la limite, que l'heure du coup d'envoi soit résolue sans ambiguïté et que la provenance de la donnée soit démontrée.

## Limites identifiées
- Les fichiers 2023/24 et 2024/25 n'annoncent pas explicitement un fuseau horaire dans les lignes d'horaire examinées.
- Les fichiers 2025/26 contiennent des horaires avec offsets dans la version détaillée, mais cela ne prouve pas à lui seul la date de publication des informations.
- L'API d'historique est limitée à 100 commits par fichier dans cette première collecte ; le rapport indique si cette limite est atteinte.
- Une modification de fichier peut concerner certaines rencontres seulement. Un horodatage global du fichier ne certifie pas toutes ses lignes.

## Décision
Collecte d'indices historiques uniquement. Statut global : `NOT_CERTIFIED`.
Aucun entraînement, aucune écriture Neon, aucun changement de production.
