# Audit détaillé des 30 captures événementielles Bzzoiro — Serie A 2023/24 à 2025/26

**Branche :** `kte-training-engines-test`  
**Périmètre inspecté :** les 10 fichiers de chaque saison, soit 30 fichiers JSON.  
**Nature :** audit de couverture des archives existantes, sans nouvel appel à l'API.  
**Statut :** `PILOT_CAPTURE_AUDITED — NOT_FULL_MATCH_COVERAGE`.

## Résultat synthétique

| Mesure | 2023/24 | 2024/25 | 2025/26 | Total |
|---|---:|---:|---:|---:|
| Fichiers match inspectés | 10 | 10 | 10 | 30 |
| Incidents enregistrés | 202 | 206 | 194 | 602 |
| Commentaires enregistrés | 434 | 458 | 440 | 1 332 |
| Remplacements | 97 | 90 | 95 | 282 |
| Buts | 26 | 26 | 21 | 73 |
| Cartons | 37 | 42 | 40 | 119 |
| Fichiers avec séquence de but | 0 | 7 | 8 | 15 |
| Passes dans ces séquences | 0 | 58 | 30 | 88 |
| Joueurs heatmap | 0 | 0 | 0 | 0 |
| `websocket_plus=true` | 0 | 0 | 0 | 0 |
| `has_play_by_play=true` | 0 | 0 | 0 | 0 |

Les totaux incidents/commentaires sont ceux des rapports de collecte par saison. Les sous-totaux buts/cartons/remplacements sont calculés en inspectant les événements typés des 30 fichiers.

## Fichiers avec séquences de passes

Les séquences sont intégrées à certains événements de but. Les coordonnées sont des points `x/y` rattachés aux objets d'action de la séquence ; elles ne constituent pas un flux exhaustif de passes du match.

### 2023/24

Aucune séquence de but contenant des passes n'a été trouvée dans les 10 fichiers inspectés.

### 2024/25

| Match ID | Séquences de but | Passes dans les séquences |
|---|---:|---:|
| 307270 | 4 | 11 |
| 307271 | 2 | 3 |
| 307272 | 4 | 17 |
| 307275 | 3 | 3 |
| 307277 | 4 | 6 |
| 307278 | 4 | 13 |
| 307279 | 3 | 5 |
| **Total** | **24** | **58** |

Les trois autres fichiers de cette saison n'ont pas de séquence de but avec passes.

### 2025/26

| Match ID | Séquences de but | Passes dans les séquences |
|---|---:|---:|
| 1072 | 2 | 4 |
| 1073 | 3 | 1 |
| 1074 | 1 | 0 |
| 1075 | 2 | 4 |
| 1076 | 2 | 5 |
| 1077 | 2 | 6 |
| 1078 | 2 | 2 |
| 1080 | 5 | 8 |
| **Total** | **19** | **30** |

Le fichier 1071 et le fichier 1079 n'ont pas de séquence de but avec passes.

## Couverture et limites

1. Les 30 fichiers contiennent des incidents et commentaires, mais `has_play_by_play=false` partout : les commentaires disponibles ne sont pas un play-by-play complet.
2. Les incidents contiennent des minutes et permettent d'identifier remplacements, buts et cartons. Les minutes additionnelles sont parfois dans un champ séparé `added_time` ; ne pas les perdre lors de la normalisation.
3. Les 88 passes observées sont exclusivement dans des séquences attachées à des buts dans les fichiers inspectés. Elles ne représentent ni toutes les passes, ni toutes les possessions, ni toutes les progressions.
4. Aucun joueur heatmap n'est présent dans ces 30 captures.
5. Aucun des 30 matchs n'annonce `websocket_plus=true`.
6. Aucune couverture systématique de coordonnées de récupération n'est démontrée. Ne pas transformer les positions de tirs/buts ou les points de passes en récupérations.
7. Les trois saisons n'ont toujours que 10 fichiers capturés chacune sur 380 matchs : 370 matchs manquants par saison, soit 1 110 au total.

## Décisions d'utilisation

- **Utilisable après validation sémantique :** timelines d'incidents (buts, cartons, remplacements, périodes) pour les 30 matchs.
- **Utilisable avec restriction :** séquences de passes associées à certains buts dans 15 matchs ; à conserver comme sous-ensemble clairsemé, avec provenance et minute.
- **Non disponible dans cette archive :** séquences complètes de passes, coordonnées de récupération, tracking/heatmaps joueurs et play-by-play complet.
- **Non autorisé :** calculer PPDA, pressing, transitions complètes ou hauteur de bloc à partir de ces seules captures.
- Aucun entraînement, aucune écriture Neon, aucun déploiement ; aucune cote ni H2H ajoutés.

## Sources internes

- `data/raw/bzzoiro_event_level/italy_serie_a/collection_report.json`
- `data/raw/bzzoiro_event_level/italy_serie_a/2023-24/*.json`
- `data/raw/bzzoiro_event_level/italy_serie_a/2024-25/*.json`
- `data/raw/bzzoiro_event_level/italy_serie_a/2025-26/*.json`
- `scripts/collect_bzzoiro_event_level_data.py`
