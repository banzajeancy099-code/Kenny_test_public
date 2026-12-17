# Audit – statistiques saisonnières par équipe

## Couverture des fichiers récupérés
| Saison | Identifiant saison | Clubs | Lignes joueur-équipe |
|---|---:|---:|---:|
| 2023/24 | 356 | 20 | 788 |
| 2024/25 | 357 | 20 | 812 |
| 2025/26 | 358 | 20 | 803 |
| **Total** | — | **60 fichiers** | **2 403** |

## Contrôles structurels
- 60 fichiers JSON analysables et non vides.
- Identifiants équipe cohérents avec les noms de fichiers.
- Identifiants de championnat et de saison cohérents.
- Les 20 équipes de chaque saison correspondent aux équipes retrouvées dans les 380 événements de la saison.
- Identifiants joueurs présents et uniques à l'intérieur de chaque fichier équipe-saison.

## Rapprochement avec les journaux de matchs
Le rapprochement réalisé précédemment rapporte une cohérence des lignes joueur-équipe avec les journaux individuels, avec contrôle des minutes, buts, passes décisives et notes disponibles. Les joueurs présents dans plusieurs clubs au cours d'une saison doivent être indexés par saison + équipe + joueur ; l'identifiant joueur seul n'est pas une clé suffisante.

## Réserves de qualité
- Les formats JSON diffèrent entre 2023/24 (`response.players`) et 2024/25–2025/26 (`player_season_stats`).
- `avg_rating` est nul sur 179 lignes en 2023/24, 186 en 2024/25 et 200 en 2025/26.
- Les valeurs manquantes doivent rester nulles ; elles ne doivent jamais être converties en zéro.
- Les définitions et unités de certaines métriques doivent être normalisées avant comparaison.

## Certification temporelle et éligibilité KTE
**Statut : NON CERTIFIÉ PRÉ-MATCH.**

Ces statistiques sont des agrégats rétrospectifs de saison. Leur disponibilité au moins trois heures avant chaque coup d'envoi n'est pas démontrée. Elles restent donc exclues des prédicteurs historiques KTE jusqu'à production de preuves temporelles par variable et par match.

## Source
- [Récupération GitHub Actions – run 49986012644](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49986012644)
- Artefact : `kte-italy-player-season-recovery` (ID 17084998349).
- SHA-256 de l'artefact : `bc331f7000d92c541a65f6a12880279d4a44dc6ace824e6e061acf2a57996627`.

Aucune nouvelle collecte API, écriture Neon, entraînement ou déploiement n'est autorisé par ce rapport.
