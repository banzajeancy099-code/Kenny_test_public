# Registre opérationnel des lacunes — Serie A 2023/24 à 2025/26

Date de consolidation : 2026-12-17
Périmètre : 1 140 matchs, 380 par saison. Travail documentaire et de contrôle en lecture seule.

## Règles de traitement

- Les archives sources restent immuables ; toute récupération future doit être écrite dans un nouvel artefact dérivé avec provenance et hash.
- Une valeur post-match ne devient jamais un prédicteur pré-match.
- Pour chaque candidat prédicteur, preuve H-3 obligatoire : `source_available_at_utc <= target_fixture_kickoff_utc - 3 hours`, plus une référence indépendante vérifiable.
- Null, clé absente, zéro numérique, valeur invalide et valeur non applicable sont des états distincts.
- Aucun odds/cote, H2H, amical, match de coupe ou donnée financière de mercato.
- Aucun entraînement, écriture Neon, déploiement ou fusion de PR.

## Synthèse de couverture connue

| Lot | Base vérifiée | Lacune / anomalie établie | Statut |
|---|---:|---|---|
| Statistiques équipe-match | 158 840 lignes d'inventaire, 1 140 matchs, 760 observations équipe-match/saison | 67/69/73 clés distinctes selon saison ; xG 2025/26 à 759/760 sur les champs concernés ; le nombre exact de valeurs manquantes par métrique doit être recalculé depuis le CSV source complet | À approfondir |
| Journaux joueur-match | 53 177 lignes, 2 290 fichiers | Nulls connus ; ventilation par joueur, match, métrique et saison non encore consolidée dans ce registre | À approfondir |
| xG event_id 1428 | Anomalie isolée signalée dans l'audit précédent | Équipe extérieure absente dans l'archive xG 2025/26 ; le probe Bzzoiro antérieur n'a pas échantillonné cet événement | Non résolu |
| Affiliations historiques | 2 531 profils/snapshots | 749 current_club concordants avec club parent ; 1 782 divergents ; 2 200 champs joined renseignés mais non acceptés comme date effective | Non certifié |
| Dates effectives des transferts | 4 214 objets arrivée/départ examinés dans l'audit détaillé | 0 champ date-like et 0 champ candidat détecté dans ces objets ; corpus plus large 9 247 lignes, 389 groupes de doublons candidats / 411 lignes excédentaires ; 4 214 objets sans champ date exploitable selon audit antérieur | Non résolu |
| Compositions + première publication | Disponibilité recensée pour 1 140 événements ; audit ciblé de 27 matchs | Le statut de composition ne prouve pas le timestamp de première publication ; extraction exhaustive et preuve indépendante à terminer | Non certifié |

## 1. Statistiques équipe-match

Source de référence : artifact GitHub Actions 17045287054, fichier `team_match_field_inventory.csv`, SHA-256 précédemment contrôlé `ffcf4b1386a49018b8330dd655ca860255b2fb83b292586d14e274540d355e10`. L'inventaire compte 158 840 lignes, 1 140 matchs, deux équipes par match, aucune clé composite dupliquée sur saison + event_id + team_id + metric et aucune ligne orpheline vis-à-vis de l'inventaire des matchs.

Le contrôle antérieur compte 67, 69 et 73 clés statistiques distinctes sur 2023/24, 2024/25 et 2025/26. Le contrôle xG 2025/26 ne couvre que 759/760 observations pour `xg.estimated` et `xg.actual`. Cela établit une anomalie de couverture, mais pas une autorisation de remplir la valeur. Il faut recalculer par métrique les états value/null/absent/invalid à partir du CSV complet, puis comparer les réponses Bzzoiro pour les seuls événements ciblés.

## 2. Journaux statistiques joueur-match

Base connue : 53 177 lignes réparties dans 2 290 fichiers, avec de nombreuses valeurs nulles. Les agrégats joueur-équipe-saison (60 fichiers, 2 403 paires joueur-équipe) ne remplacent pas des journaux joueur-match. La prochaine extraction doit produire une clé stable saison + event_id + player_id + team_id + metric, compter les doublons, distinguer titulaire/remplaçant/minutes jouées et classifier chaque métrique selon son état. Les agrégats post-saison restent descriptifs.

## 3. xG — event_id 1428

L'anomalie connue concerne l'observation xG de l'équipe extérieure en 2025/26. Le probe Bzzoiro précédent a interrogé six autres événements (312967, 312777, 307292, 307313, 1083, 1094) et n'a donc pas testé event_id 1428. Aucune valeur ne doit être copiée depuis une autre saison, une autre équipe ou un agrégat. Récupération ciblée à faire : détail du match + statistiques, contrôle de l'identité du match et des deux équipes, conservation du payload brut, comparaison champ par champ. Même si la valeur est retrouvée, elle sera classée post-match tant qu'une preuve H-3 indépendante n'existe pas.

## 4. Affiliations historiques des joueurs

L'audit source compte 2 531 joueurs : 749 profils ont un `current_club` égal au club parent du snapshot ; 1 782 diffèrent ; aucun identifiant current_club n'est absent ; 2 200 champs `joined` sont non vides. Une divergence de club courant n'invalide pas l'affiliation historique du snapshot et ne permet pas d'identifier la date du changement. Le champ `joined` est un champ de profil courant, pas une preuve suffisante de date effective. Il faut une observation datée indépendante (registre fédéral/club) et conserver séparément date d'annonce, date d'enregistrement et date effective.

## 5. Dates effectives des transferts

L'audit détaillé de 4 214 objets arrivée/départ a trouvé zéro champ date-like et zéro champ candidat de date effective/annonce dans les objets examinés. Le registre plus large compte 9 247 lignes et 389 groupes de doublons candidats (411 lignes excédentaires). Les 2 200 champs `joined` ne doivent pas être utilisés comme substituts. FIGC : les dates observées dans les fichiers examinés correspondent à des mandats d'agents, pas à la date effective du transfert. Inter : date de publication d'annonce, pas date effective. La récupération doit rechercher les actes/communiqués officiels et enregistrements fédéraux, avec joueur, club source, club destination, type de mouvement et sémantique de date explicités. Aucun montant, valeur marchande, dépense ou recette.

## 6. Compositions et première publication

L'inventaire précédent recense une disponibilité de composition pour 1 140 événements et un audit ciblé de 27 matchs. Il faut distinguer : composition annoncée, composition confirmée, composition réellement alignée et horodatage de première publication. Un champ `confirmed`, une heure de coup d'envoi ou un horodatage de collecte ne prouve pas la première publication. Pour chaque équipe et match, enregistrer URL/référence officielle, contenu/hash, `published_at_utc`, `observed_at_utc`, fuseau, version/correction et preuve d'archive indépendante. À défaut, laisser le timestamp inconnu et H-3 non certifié.

## Registre des prochaines opérations ciblées

| Priorité | Cible | Action de contrôle | Sortie attendue |
|---:|---|---|---|
| 1 | event_id 1428 | Probe Bzzoiro détail + stats, identité, comparaison xG | payload brut + diff champ par champ |
| 2 | 1 140 matchs / équipe | Recalcul états par métrique depuis inventaire source | CSV de couverture null/absent/invalid |
| 3 | 53 177 lignes joueur-match | Normaliser clé joueur-match et couverture par métrique | registre de couverture + doublons |
| 4 | 2 531 affiliations | Rapprocher chaque profil du snapshot et des preuves officielles datées | registre d'affiliation multi-dates |
| 5 | 9 247 transferts | Dédupliquer en candidats sans supprimer, rechercher dates officielles | registre annonce/enregistrement/effet |
| 6 | 1 140 compositions | Vérifier pages officielles, première publication et corrections | registre match-équipe-publication |

## Conclusion

Les six domaines sont maintenant cadrés avec leurs bases connues et leurs lacunes démontrées. Ce document n'affirme pas que les données manquantes ont été récupérées : les opérations ciblées restent à exécuter et les fichiers sources complets doivent être interrogés pour produire les décomptes détaillés. H-3 certifié : **0**. Aucune donnée brute modifiée, aucun appel fournisseur supplémentaire dans cette consolidation, aucun entraînement, aucune écriture Neon, aucun déploiement.
