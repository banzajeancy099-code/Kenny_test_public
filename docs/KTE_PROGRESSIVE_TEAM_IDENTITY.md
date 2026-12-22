# KTE — identité stricte et ajout progressif des équipes

**Portée : modification d’architecture uniquement.** Ce changement n’autorise ni entraînement, ni validation/certification, ni écriture Neon, ni déploiement.

## Principe

KTE accepte l’enregistrement d’une équipe dès que ses propres données sont disponibles. Il n’attend pas que toutes les équipes du championnat soient collectées.

Chaque entrée porte obligatoirement : championnat (ID et nom), compétition (ID et type), saison (ID et libellé), équipe (ID et nom) et source.

## Trois niveaux d’identité

1. Périmètre du modèle : championnat + compétition + type. Les coupes et playoffs restent séparés du championnat régulier.
2. Périmètre saison : modèle de championnat + saison.
3. Profil équipe : périmètre saison + identifiant équipe.

Les profils d’équipes sont indépendants. Les identifiants ne sont jamais déduits du seul nom. Une collision d’identifiants entre championnats pour une même source est rejetée.

## Ajout progressif

Une équipe peut être enregistrée seule, puis enrichie par ses matchs. Les événements sont rattachés au profil exact de l’équipe et de la saison. Les doublons et conflits d’identité sont rejetés. L’absence des autres équipes n’est pas une erreur.

## Limites explicites

Le module kte/identity.py ne construit pas de modèle entraîné et ne prétend pas qu’un profil partiel représente tout le championnat. Il gère uniquement les identités et les enregistrements exploratoires. Aucun contrôle de validation/certification, entraînement, écriture Neon ou déploiement.
