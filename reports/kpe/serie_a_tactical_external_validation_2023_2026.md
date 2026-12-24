# KPE — Revue externe des sous-rôles tactiques, Serie A 2023/24–2025/26

**Statut :** `EXPLORATORY_EXTERNAL_EVIDENCE_REVIEWED_NOT_CERTIFIED`  
**Branche :** `kte-training-engines-test`  
**Workflow :** [Run 51549925014](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51549925014)  
**Artefact vérifié :** `kte-italy-kpe-tactical-roles-external-review` (ID `17753061575`, 763 004 octets, expiration 24 mars 2027).

## 1. Correction de confiance

La première version attribuait une confiance haute à 3 909 remplaçants, alors que leur sous-rôle provenait d'une inférence par proximité avec le titulaire le plus proche. Cette étiquette était trop forte.

La règle a été corrigée :
- la présence du joueur dans la feuille de match reste confirmée ;
- le sous-rôle d'un remplaçant est une inférence, jamais une confirmation directe ;
- la confiance maximale des rôles de remplaçants est désormais moyenne ;
- les rôles inférés des remplaçants sont conservés dans un fichier séparé et ne déterminent plus le rôle principal du joueur-saison.

| Source de présence | Apparitions |
|---|---:|
| Titulaires confirmés | 25 065 |
| Remplaçants confirmés | 10 525 |
| Sans lien avec la composition | 35 |
| **Total** | **35 625** |

| Confiance du sous-rôle après correction | Apparitions |
|---|---:|
| Haute — titulaires seulement | 24 967 |
| Moyenne — 98 titulaires + 7 631 remplaçants | 7 729 |
| Faible — remplaçants trop éloignés spatialement | 2 894 |
| Aucune — sans lien de composition | 35 |

Les 2 894 observations faibles ne sont pas forcées dans un sous-rôle. Elles conservent leur poste large et le statut de remplaçant.

## 2. Profils saisonniers recalculés sur les titulaires

Les rôles principaux et les profils multi-rôles reposent désormais sur les titulaires confirmés seulement. Les remplaçants sont visibles dans un fichier d'usage séparé.

| Statut | Profils joueur-équipe-saison |
|---|---:|
| Rôle principal (>= 5 apparitions classées et >= 70 % des minutes classées) | 890 |
| Multi-rôles | 392 |
| Échantillon faible | 321 |
| Utilisation uniquement comme remplaçant | 253 |
| Sans minute | 544 |
| Minutes mais rôle non observé | 3 |
| **Total** | **2 403** |

La version précédente comptait 547 profils multi-rôles ; le recalcul en compte 392. Les 155 profils qui ne sont plus dans cette catégorie ne sont pas supprimés : ils sont redistribués selon leurs données de titulaires (échantillon faible, remplaçant uniquement, ou sans minute). Les minutes et usages de remplaçants restent consultables séparément.

## 3. Recoupements externes officiels

Dix références officielles ont été ajoutées au registre externe. Elles couvrent les formations, les feuilles de match et des descriptions de rôle de joueurs sur les trois saisons.

### Formations et feuilles de match

- **Lega Serie A — Atalanta–Pisa, J1 2025/26 :** feuille de match, onze de départ et schémas officiels 3-4-2-1 des deux équipes. [Rapport officiel](https://images.legaseriea.it/image/private/fl_attachment/prd/i8bvtbz3ratf6z0k8lai.pdf#page=2)
- **Lega Serie A — Como–Juventus, J24 2024/25 :** onze de départs et formations 4-2-3-1 ; le document comprend aussi les positions moyennes et événements de remplacement. [Rapport officiel](https://img.legaseriea.it/vimages/67a682c7/2024-25_A_UNICO_UNI_24_COMJUV_ENG.pdf#page=2)
- **Lega Serie A — Atalanta–Inter, J17 2025/26 :** formations 3-4-2-1 et 3-5-2, titulaires et remplacements. [Rapport officiel](https://images.legaseriea.it/image/private/fl_attachment/prd/hhfh0uuxl0bdk51vludz.pdf#page=2)

### Joueurs : cas de contrôle

- **Rafael Leão :** les compositions officielles de Milan le placent dans la ligne offensive du 4-3-3 en 2023/24, dans le trio offensif du 4-2-3-1 en 2024/25, puis dans le duo d'attaque du 3-5-2 en 2025/26. Le profil titulaire KPE retrouve ailier, ailier, puis avant-centre dominant. Sources : [Milan–Sassuolo 2023](https://www.acmilan.com/en/news/articles/serie-a/2023-12-30/ac-milan-v-sassuolo-the-official-line-ups), [Milan–Torino 2024](https://www.acmilan.com/en/news/articles/serie-a/2024-08-17/ac-milan-v-torino-official-line-ups), [Milan–Atalanta 2026](https://www.acmilan.com/en/news/articles/serie-a/2026-05-10/ac-milan-v-atalanta-official-line-ups).
- **Hakan Çalhanoğlu :** Inter le décrit comme un deep-lying playmaker / regista. Le modèle spatial le partage entre milieu défensif et milieu central ; un tag fonctionnel `REGISTA` doit donc compléter ces catégories plutôt que remplacer arbitrairement l'une par l'autre. [Profil officiel Inter](https://www.inter.it/en/teams/first-team/player/hakan-calhanoglu).
- **Charles De Ketelaere :** Atalanta le décrit comme milieu offensif/attaquant lors de son arrivée, puis comme attaquant dans son bilan 2023/24. Le statut hybride milieu offensif/avant-centre est conservé ; aucune correction forcée en poste unique. [Annonce officielle](https://en.atalanta.it/news/charles-de-ketelaere-is-an-atalanta-player) · [Bilan officiel](https://en.atalanta.it/news/de-ketelaere-is-fully-fledged-nerazzurro).

Ces références corroborent des cas et des schémas représentatifs ; elles ne constituent pas une vérification externe individuelle des 35 625 apparitions ni des 392 profils multi-rôles.

## 4. Fichiers livrés

- `player_match_tactical_role_observations_refined.csv` — 35 625 observations avec confiance corrigée et statut de présence.
- `player_season_tactical_roles_starter_only.csv` — 2 403 profils basés sur les titulaires.
- `player_tactical_role_trajectories_starter_only.csv` — 1 385 trajectoires.
- `club_season_tactical_role_profiles_starter_only.csv` — 360 profils club-saison-rôle.
- `substitute_role_usage_not_primary.csv` — usages inférés des remplaçants, séparés des rôles principaux.
- `external_evidence_register.csv` — 10 références officielles.
- `external_role_validation_report.json` — compteurs et garde-fous.

Générateur : `scripts/refine_kpe_tactical_role_evidence.py`.  
Workflow : `.github/workflows/kpe-serie-a-role-external-review.yml`.

## 5. Limites et décision

Les 2 894 rôles de remplaçants de confiance faible restent non résolus au niveau du sous-rôle. Les 35 apparitions sans lien de composition restent non classées. Les 392 profils multi-rôles sont désormais calculés sur les titulaires seulement, mais les sources externes disponibles ne valident pas individuellement chacun de ces profils.

**Verdict :** la base est plus fiable et mieux séparée entre rôle de titulaire et rôle d'entrée en cours de match. Elle reste exploratoire, pas certifiée. Aucune donnée brute modifiée, aucun entraînement, aucune écriture Neon, aucun déploiement, aucun odds/cote ni H2H.
