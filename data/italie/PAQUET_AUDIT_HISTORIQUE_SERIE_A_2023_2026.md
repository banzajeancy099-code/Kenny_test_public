# Audit de récupération — Serie A 2023/24 à 2025/26

Date de contrôle : 2026-12-17  
Périmètre : Serie A, saisons 2023/24, 2024/25 et 2025/26.  
Décision : **paquet documentaire/rétrospectif contrôlé ; entraînement KTE bloqué**.

## 1. Archives joueur-match et joueur-équipe-saison récupérées

Les artefacts GitHub Actions des runs [49986012644](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49986012644) et [49833693697](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49833693697) ont été retrouvés, téléchargés et contrôlés.

| Saison | Matchs | Joueurs distincts | Lignes joueur-match | Lignes joueur-équipe-saison | Équipes |
|---|---:|---:|---:|---:|---:|
| 2023/24 | 380 | 753 | 17 698 | 788 | 20 |
| 2024/25 | 380 | 765 | 17 704 | 812 | 20 |
| 2025/26 | 380 | 772 | 17 775 | 803 | 20 |
| **Total** | **1 140** | — | **53 177** | **2 403** | **20 par saison** |

Les trois saisons ont 380 fichiers de match, 20 équipes et un index joueur-match récupéré. Les agrégats équipe-saison ont été extraits sous les deux schémas présents dans l'archive.

## 2. Contrôles de liaison

- 0 référence joueur-match vers un match absent de la saison.
- 0 discordance entre player_id du fichier et player_id de la ligne.
- 0 team_id joueur-match qui ne corresponde pas à l'équipe domicile ou extérieure du match.
- 0 doublon sur la clé joueur + match + équipe.
- 0 joueur d'un agrégat équipe-saison sans présence correspondante dans les journaux joueur-match.
- 27/27 archives de compositions reliées à un match existant.
- 0 discordance d'équipe dans les compositions.
- 0 joueur des compositions absent du registre joueur-saison.

Ces contrôles prouvent la cohérence des identifiants dans les archives récupérées ; ils ne prouvent pas une affiliation juridique effective à une date donnée.

## 3. Compositions

L'artefact [49988324436](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/49988324436) contient 27 matchs de 2023/24 :
- 54 équipes, 594 titulaires et 680 remplaçants ;
- 27 statuts de composition « confirmed » ;
- 54 listes d'indisponibles présentes mais vides.

Les listes vides ne prouvent pas l'absence de blessure ou de suspension. Le champ updated_at est tardif et ne prouve pas la première publication. Couverture : 27/1 140 matchs (2,37 %), sans certification H-3.

## 4. Entraîneurs

Les métadonnées événement donnent un identifiant d'entraîneur sur :
- 2023/24 : 174/760 côtés-match (22,89 %) ;
- 2024/25 : 760/760 ;
- 2025/26 : 760/760 ;
- total : 1 694/2 280 (74,30 %).

Les identifiants présents ne prouvent ni la date de nomination, ni la date de prise de fonction, ni la date de départ, ni les périodes d'intérim. Aucune chronologie de mandat n'est certifiée et aucune preuve H-3 n'est établie.

## 5. Blessures et suspensions

Le registre de sources officielles contient 8 références documentaires/index. Il comprend notamment un index disciplinaire FIGC, des décisions d'appel identifiées, un communiqué médical de club et des rapports de match Lega. Aucune de ces entrées n'a été reliée à une indisponibilité précise par joueur et match avec dates d'effet vérifiées. Aucun intervalle d'absence n'est inféré. **0 indisponibilité certifiée ; 0 preuve H-3.**

## 6. Archives de clubs distinctes

Le nouvel artefact de collecte quatre domaines [50171224720](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/50171224720) a réussi. Son archive contient 180 fichiers d'archives de clubs de Serie A (20 clubs × 3 années × record/squad/transfers). Ces identifiants de clubs ne disposent pas encore d'une table de correspondance certifiée avec les team_id Bzzoiro ; ces fichiers restent une source séparée, non fusionnée automatiquement.

## 7. Sécurité et admissibilité

- Les tableaux dérivés du paquet excluent les champs financiers et les champs de cotes.
- Les archives sources brutes n'ont pas été modifiées.
- Les statistiques joueur-match sont post-match ; les agrégats joueur-équipe-saison sont rétrospectifs.
- Les compositions et les métadonnées entraîneurs ne disposent pas de preuve indépendante de première disponibilité H-3.
- Aucun entraînement KTE, aucune écriture Neon, aucun déploiement ou promotion production.

**Conclusion :** récupération des archives joueur-match et joueur-équipe-saison effectuée ; liens internes contrôlés sans anomalie sur les clés vérifiées ; compositions partielles ; entraîneurs incomplets en 2023/24 ; indisponibilités non certifiées. Le paquet est destiné à l'audit et à l'analyse rétrospective, pas à l'entraînement historique pré-match.

Paquet contrôlé généré dans cette session : `kenny_italy_serie_a_audit_package_2026-12-17.zip`  
SHA-256 : `cbc80d0b744e6f7de4f2f593330b2b36397f25819f8c1fa7ec912cd06d983b9d`
