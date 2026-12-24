# KPE — Sous-rôles tactiques et trajectoires joueurs, Serie A 2023/24–2025/26

**Statut :** `EXPLORATORY_TACTICAL_ROLE_CLASSIFICATION_NOT_CERTIFIED`  
**Branche :** `kte-training-engines-test`  
**Workflow :** [Run 51549141115](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51549141115) — terminé avec succès.  
**Artefact :** `kte-italy-kpe-tactical-roles` (ID `17753525420`, 702 358 octets, rétention jusqu'au 24 mars 2027).

## 1. Couverture observée

- 1 140 matchs avec compositions confirmées.
- 2 280 observations de formation (deux équipes par match).
- 35 625 apparitions joueur-match dans le pont des positions moyennes.
- 25 065 apparitions reliées à un titulaire confirmé.
- 10 525 apparitions reliées à un remplaçant confirmé.
- 35 apparitions sans rapprochement dans la composition ; elles restent `UNCLASSIFIED`.

Les formations les plus fréquentes sont 3-5-2 (546 équipes-matchs), 4-2-3-1 (513), 3-4-2-1 (432), 4-3-3 (338) et 3-4-1-2 (103).

## 2. Sous-rôles tactiques inférés

Les rôles disponibles dans les observations joueur-match sont :

| Sous-rôle | Observations |
|---|---:|
| Défenseur central | 7 731 |
| Avant-centre | 6 066 |
| Milieu central | 5 030 |
| Milieu défensif | 3 281 |
| Piston | 3 134 |
| Latéral | 2 781 |
| Ailier | 2 461 |
| Milieu offensif | 2 398 |
| Gardien | 2 308 |
| Milieu excentré | 400 |
| Non classé | 35 |
| **Total** | **35 625** |

La classification utilise la formation annoncée, les postes larges G/D/M/F de la composition et les coordonnées moyennes `avg_x/avg_y`. Par exemple, les défenseurs extérieurs d'une ligne de quatre sont classés latéraux ; dans une défense à trois, les milieux extérieurs sont candidats au rôle de piston ; les lignes offensives sont séparées selon leur largeur et leur profondeur.

### Confiance par apparition

| Confiance | Apparitions | Part |
|---|---:|---:|
| Haute | 28 876 | 81,06 % |
| Moyenne | 3 820 | 10,72 % |
| Faible | 2 894 | 8,12 % |
| Aucune / non classée | 35 | 0,10 % |
| **Haute + moyenne** | **32 696** | **91,78 %** |

Pour les titulaires, la confiance dépend de la cohérence entre la formation et le nombre de joueurs par ligne. Pour les remplaçants, le rôle est rapproché du poste de titulaire le plus proche dans les coordonnées moyennes, avec des seuils de distance explicites. Les observations de confiance faible ne sont pas utilisées pour les profils saisonniers dominants.

## 3. Profils saisonniers et stabilité des rôles

Les 2 403 profils joueur-saison sont conservés, y compris les joueurs sans minute :

| Statut | Profils |
|---|---:|
| Rôle principal (au moins 5 apparitions classées et part du rôle dominant >= 70 %) | 963 |
| Multi-rôles / rôle partagé (au moins 5 apparitions, aucun rôle >= 70 %) | 547 |
| Échantillon faible (moins de 5 apparitions classées) | 308 |
| Uniquement observations de confiance faible | 38 |
| Minutes jouées mais aucune position moyenne observée | 3 |
| Aucun temps de jeu | 544 |
| **Total** | **2 403** |

La part dominante est pondérée par les minutes classées, pas par le seul nombre de matchs. Le fichier saisonnier expose aussi la couverture en minutes afin qu'une part dominante élevée ne masque pas une faible couverture de classification.

## 4. Exemples de trajectoires observées

Ces exemples illustrent le format de suivi ; ils ne constituent pas une validation externe du classificateur.

- **Lautaro Martínez** : avant-centre dominant sur les trois saisons.
- **Nicolò Barella** : milieu central dominant sur les trois saisons.
- **Hakan Çalhanoğlu** : milieu défensif dominant en 2023/24, puis profil mixte entre milieu central et milieu défensif en 2024/25 et 2025/26.
- **Rafael Leão** : ailier dominant en 2023/24 et 2024/25 ; avant-centre dominant dans les observations 2025/26.
- **Charles De Ketelaere** : profil mixte entre avant-centre et milieu offensif sur les trois saisons.

Ces trajectoires indiquent l'usage observé dans les matchs, pas la cause d'un changement de rôle. Les changements de club sont conservés dans le fichier trajectoire.

## 5. Fichiers produits

- `player_match_tactical_role_observations.csv` — 35 625 observations avec formation, statut titulaire/remplaçant, rôle, confiance et justification.
- `player_season_tactical_roles.csv` — 2 403 profils joueur-équipe-saison.
- `player_tactical_role_trajectories.csv` — 1 385 trajectoires par identifiant joueur.
- `club_season_tactical_role_profiles.csv` — 348 lignes de profils de rôles par club et saison.
- `tactical_role_coverage_report.json` — compteurs, couvertures et limites.

Le générateur reproductible est `scripts/build_kpe_tactical_roles.py` et le workflow est `.github/workflows/kpe-serie-a-tactical-roles.yml`.

## 6. Limites et garde-fous

- Ces sous-rôles sont des inférences heuristiques à partir des formations et positions moyennes ; ils ne sont pas des libellés tactiques officiels du fournisseur.
- Les rôles des remplaçants sont inférés par proximité spatiale avec un titulaire du même poste large ; une revue manuelle est nécessaire avant certification.
- Les 35 apparitions sans lien de composition, les 38 profils à confiance faible uniquement et les 3 profils sans position moyenne restent explicitement non classés.
- Les formations officielles sont des instantanés de départ ; les positions moyennes sont post-match et peuvent intégrer plusieurs phases tactiques.
- Aucune admissibilité pré-match H-3 n'est impliquée.
- Aucune donnée manquante n'est imputée à zéro.
- Aucun entraînement prédictif, aucune écriture Neon, aucun déploiement.
- Aucun odds/cote ni H2H.

**Verdict :** la première couche de sous-rôles et de trajectoires tactiques est construite sur les trois saisons. Elle est exploitable pour l'exploration et le contrôle manuel, mais reste non certifiée et ne doit pas encore alimenter un entraînement prédictif.


## Addendum — correction après recoupement externe

La première version attribuait à tort une confiance haute à certains rôles de remplaçants. La revue a plafonné la confiance des rôles inférés des remplaçants à moyenne et séparé leur usage du rôle principal de saison. Les profils principaux et multi-rôles sont maintenant calculés à partir des titulaires confirmés uniquement : 890 rôles principaux, 392 profils multi-rôles, 321 échantillons faibles, 253 profils utilisés uniquement comme remplaçants, 544 sans minute et 3 non observés.

Les 2 894 rôles de remplaçants à confiance faible restent non résolus au niveau du sous-rôle. Dix références officielles ont été enregistrées. Le rapport de référence est [la revue externe KPE](https://github.com/banzajeancy099-code/Kenny_test_public/blob/kte-training-engines-test/reports/kpe/serie_a_tactical_external_validation_2023_2026.md). Artefact de vérification : `kte-italy-kpe-tactical-roles-external-review` (run 51549925014).

**Ce rapport initial est conservé comme historique ; pour les rôles saisonniers actuels, utiliser exclusivement les fichiers `starter_only` de la revue externe.**
