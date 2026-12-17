# Audit affiliations historiques et dates de transfert — Serie A

## Méthode

Audit exécuté dans GitHub Actions depuis l'archive source originale du dépôt privé Kenny_football_v4, artefact 16603426733. Lecture seule : les fichiers JSON sources ne sont pas modifiés.
Les identifiants current_club sont comparés au club parent du snapshot. Le champ joined de profil n'est pas assimilé automatiquement à une date effective de transfert.
Les champs temporels des objets transfert sont inventoriés sans confondre dates de profil, dates de mouvement et horodatages techniques.

## Affiliations

- Joueurs examinés : **2531**.
- current_club égal au club parent : **749**.
- current_club différent : **1782**.
- Identifiant current_club absent : **0**.
- Champ joined de profil non vide : **2200**.

Une divergence de current_club indique seulement que le profil courant ne correspond pas au club du snapshot ; elle ne valide pas l'affiliation historique exacte. Les associations restent des liens de provenance.

## Dates des transferts

- Objets arrivée/départ examinés : **4214**.
- Objets avec un champ date-like : **0**.
- Objets avec un nom de champ candidat à une date effective/annonce : **0**.

Un champ candidat doit encore être validé par son format, sa sémantique et sa preuve source. Aucune date n'est complétée par inférence.

## Champs temporels détectés

| Chemin | Occurrences |
|---|---:|

## Fichiers détaillés

- [AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv](AUDIT_AFFILIATIONS_JOUEURS_ITALIE.csv)
- [AUDIT_DATES_TRANSFERTS_ITALIE.csv](AUDIT_DATES_TRANSFERTS_ITALIE.csv)

## Décision

- Le club du snapshot est conservé comme provenance, pas comme affiliation historique certifiée.
- joined n'est pas considéré comme date effective de transfert sans définition de source.
- Aucun montant ni aucune valeur marchande n'est utilisé.
- H-3 certifié : **0**.
- Aucun entraînement KTE, aucune écriture Neon, aucun appel Bzzoiro, aucun déploiement.
