# Audit bloquant des événements Bzzoiro Neon — fuite H2H et provenance

Date : 2026-12-16  
Périmètre : branche Neon de test `br-withered-glitter-b4wjnskn`, base `neondb`. Lecture seule.

## Inventaire vérifié

| Run Neon | Saison | Matchs archivés | Avec H2H | Avec H2H récent |
|---:|---|---:|---:|---:|
| 6 | 2023/24 | 380 | 380 | 380 |
| 4 | 2025/26 | 380 | 380 | 380 |
| **Total** | | **760** | **760** | **760** |

Les 760 événements sont des archives `bzzoiro_api`, non synthétiques. Cela ne signifie pas qu'ils sont certifiés pour l'entraînement.

## Fuite temporelle constatée

Inspection directe des payloads : le match Liverpool–Bournemouth du 15 août 2025 contient dans son H2H récent une rencontre du 20 septembre 2026. Le match Tottenham–Manchester United du 8 novembre 2025 contient aussi des confrontations ultérieures à son coup d'envoi.

Ces informations postérieures au match cible sont une fuite temporelle. Les champs `head_to_head`, `recent_matches`, `avg_total_goals` et les agrégats H2H associés doivent être exclus de toute observation pré-match et de toute réutilisation historique tant que leur reconstruction temporelle n'est pas démontrée.

## Provenance manquante

Les payloads contrôlés contiennent les identifiants de saison, dates de match, scores et H2H, mais ne portent pas de preuve indépendante `observed_at` / `available_at` pour chaque valeur. La date d'archivage Neon ne prouve pas à elle seule quand chaque donnée était publiquement disponible chez le fournisseur.

La règle KTE de disponibilité au moins trois heures avant le coup d'envoi ne peut donc pas être validée à partir de ces seuls payloads.

## Décision

- Conserver les 760 événements bruts comme archives réelles immuables.
- Ne pas les supprimer ni les réétiqueter.
- Exclure H2H et toutes ses dérivées des jeux d'entraînement.
- Ne pas faire passer ces événements dans l'adaptateur KTE certifié en l'absence de provenance indépendante.
- Reconstruire des observations propres à partir de sources historiques datées, ou obtenir les journaux/API d'origine attestant la disponibilité avant chaque coup d'envoi.

Aucune écriture Neon, aucun snapshot moteur, aucune certification et aucun entraînement prédictif n'ont été exécutés dans cet audit.
