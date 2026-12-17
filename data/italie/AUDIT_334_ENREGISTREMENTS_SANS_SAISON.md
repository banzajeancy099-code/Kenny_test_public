# Audit complémentaire — 334 enregistrements initialement sans saison

Date de l'audit : 2026-12-17  
Périmètre : archive italienne extraite du registre consolidé `kte-h3-pending-data-queue`.  
Nature : audit de classification en lecture seule. Ce document ne certifie aucune variable pour l'entraînement.

## 1. Résultat

Les 334 enregistrements dont le champ supérieur `season` était vide se répartissent ainsi :

| Type | Nombre | Décision |
|---|---:|---|
| SOURCE_ARCHIVE_RECORD | 208 | 63 possèdent une saison explicite dans `payload`; 145 restent sans saison exploitable |
| SQUAD_SNAPSHOT | 60 | Saison explicite dans `payload.season` et `payload.season_label` |
| TRANSFER_OBSERVATION | 60 | Saison explicite dans `payload.season` et `payload.season_label` |
| POST_MATCH_OBSERVATION | 1 | Journal de récupération sans saison ni événement exploitable dans le payload |
| DERIVED_AUDIT_RECORD | 5 | Aucun champ de saison structuré dans le payload |
| **Total** | **334** | |

**120 enregistrements** (60 effectifs + 60 transferts) sont directement reclassables par la saison explicite de leur payload.  
**63 SOURCE_ARCHIVE_RECORD** supplémentaires ont une saison explicite dans leur payload (60 fiches de club `record.json`, plus 3 fiches de compétition).  
Au total, **183 enregistrements** disposent donc d'une saison explicite récupérable dans leur payload. Cette récupération ne modifie pas les archives sources et ne prouve pas l'admissibilité temporelle H-3.

## 2. Répartition des 120 effectifs et transferts

Les deux types contiennent chacun 20 enregistrements par saison :

| Saison | SQUAD_SNAPSHOT | TRANSFER_OBSERVATION |
|---|---:|---:|
| 2023/24 | 20 | 20 |
| 2024/25 | 20 | 20 |
| 2025/26 | 20 | 20 |
| **Total** | **60** | **60** |

La saison est portée explicitement par `payload.season` (2023, 2024 ou 2025) et `payload.season_label` (23/24, 24/25 ou 25/26). La correspondance d'affichage est donc documentée par les données elles-mêmes, pas par une déduction à partir du nom du dossier.

**Limite mercato :** les observations de transferts restent des observations de mouvements. Elles ne démontrent ni le temps de jeu futur, ni l'impact sportif du joueur, ni une amélioration collective. Les frais et valeurs financières Transfermarkt restent exclus des variables Kenny.

## 3. SOURCE_ARCHIVE_RECORD : 208 enregistrements

### 3.1 Saison explicite dans le payload — 63

- 60 fichiers `clubs/.../record.json`, soit 20 clubs par saison sur 2023/24, 2024/25 et 2025/26.
- 3 fichiers de compétition, avec `payload.season` égal à 2023, 2024 et 2025.

Ces 63 lignes peuvent recevoir une étiquette de saison dans un index dérivé, en conservant le payload original et la provenance.

### 3.2 Pas de saison structurée — 145

- 20 lignes de `italy_collective_by_club.csv`.
- 120 lignes de `italy_collective_by_phase.csv`.
- 1 journal `italy_historical_collection.log`.
- 2 fichiers de découverte DataFC `search_results.json`.
- 2 fichiers de signature DataFC `search_signature.json`.

Les 140 lignes collectives ne contiennent pas de saison structurée dans leur payload. Même si des indices contextuels ou des résultats semblent compatibles avec une saison, aucune saison ne leur est attribuée dans cet audit. Les 5 autres éléments sont des journaux ou métadonnées de découverte, pas des observations de match utilisables.

## 4. Éléments maintenus non classés

- 5 DERIVED_AUDIT_RECORD sans saison structurée dans leur payload (rapports de découverte/audit et journal de contrôle).
- 1 POST_MATCH_OBSERVATION correspondant à un journal de récupération, sans identifiant de match ni saison exploitable dans le payload.
- Les 145 SOURCE_ARCHIVE_RECORD décrits en section 3.2.

Ces lignes ne doivent pas être forcées dans une saison. Une preuve source plus précise serait nécessaire pour les reclasser.

## 5. Contrôles temporels et utilisation

- La présence d'une saison dans un payload permet une classification historique, pas une preuve de disponibilité avant le coup d'envoi.
- Les champs `fetched_at`, `cached`, le nom de l'archive ou la date de collecte ne remplacent pas une preuve indépendante de publication/disponibilité avant H-3.
- Les snapshots d'effectif et de transferts peuvent être rétrospectifs ou actualisés après la saison. Ils restent `NOT_CERTIFIED` pour les prédicteurs pré-match tant que la date réelle de disponibilité n'est pas établie.
- Les statistiques collectives de fin de saison ne doivent pas être utilisées comme prédicteurs de matchs de cette même saison : elles contiennent une information postérieure aux matchs concernés.
- Aucun champ de cote n'est admis.
- Aucun entraînement, aucune écriture Neon, aucun appel Bzzoiro et aucun déploiement n'ont été effectués.

## 6. Conclusion

La classification des saisons peut être enrichie de **183 lignes** sur la base de champs explicites présents dans les payloads. Les **151 autres lignes** restent sans saison attribuée : 145 archives sources, 5 audits dérivés et 1 journal post-match.

Cette opération est uniquement un enrichissement d'index/provenance. **Le nombre de lignes certifiées H-3 reste inchangé : 0.** Aucun enregistrement de ce rapport n'est autorisé pour l'entraînement par le seul fait de sa saison retrouvée.
