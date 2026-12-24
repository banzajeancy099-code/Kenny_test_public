# Inventaire vérifié — données d'actions et séquences tactiques Serie A 2023/24–2025/26

**Statut :** `READ_ONLY_ARCHIVE_CONTENT_AUDIT — EXPERIMENTAL / NOT CERTIFIED`  
**Branche :** `kte-training-engines-test`  
**Sources examinées :** artefact Bzzoiro historique `17029916498` (3 440 fichiers, 21 404 565 octets) et artefact compositions/role bridge `17750931067` (1 168 fichiers, 3 006 371 octets).  
**Périmètre :** 1 140 enveloppes de match, 380 par saison. Analyse locale des JSON/CSV extraits ; aucun appel API, entraînement, écriture Neon ou déploiement.

## 1. Synthèse

| Élément demandé | Ce qui existe | Verdict |
|---|---|---|
| Passes avec horaires et coordonnées par action | Passes totales/précises, longues/courtes et zones de passe en agrégats joueur/équipe ; aucun flux de passes individuelles avec minute + coordonnées départ/arrivée dans les enveloppes inspectées | **Partiel : agrégats seulement** |
| Tirs avec horaires et coordonnées | Shotmap contenant minute, position (x/y), joueur, xG et type | **Oui : 28 333 tirs, 1 140/1 140 matchs** |
| Interceptions avec horaires et coordonnées | Totaux par équipe et joueur | **Non au niveau événement individuel** |
| Récupérations avec horaires et coordonnées | Totaux par équipe et joueur | **Non au niveau événement individuel** |
| Changements / substitutions horodatés | XI et listes de remplaçants dans 1 140 feuilles de match ; aucun événement entrant/sortant et minute de remplacement dans les fichiers examinés | **Présence des joueurs oui, chronologie des changements non** |
| Événements associés au score | Score final et score à la mi-temps ; tirs marqués dans la shotmap avec minute | **Partiel : pas de timeline complète des buts/événements** |
| Séquences récupération → progression → tir | Aucun flux d'actions ordonnées permettant de relier ces événements | **Absent / non démontré** |

## 2. Tirs : données horodatées et géolocalisées déjà présentes

Les 1 140 shotmaps sont non vides. Elles contiennent **28 333 tirs** au total.

| Saison | Matchs avec shotmap | Tirs | Tirs avec minute | Tirs avec coordonnées x/y |
|---|---:|---:|---:|---:|
| 2023/24 | 380/380 | 9 702 | 9 702 | 9 702 |
| 2024/25 | 380/380 | 9 250 | 9 250 | 9 250 |
| 2025/26 | 380/380 | 9 381 | 9 381 | 9 381 |
| **Total** | **1 140/1 140** | **28 333** | **28 333** | **28 333** |

Champs observés par tir : `min`, `pos.x`, `pos.y`, `player_id`, `xg`, `type`, `home`, `body`, `sit`, `xgot` et parfois `block`, `added`. 28 283 tirs ont un player_id renseigné ; 50 tirs ne l'ont pas. La shotmap permet donc une analyse des zones de tir, des types de tirs et du moment des tirs. Elle ne fournit pas les positions de tous les joueurs ni la séquence complète qui a précédé le tir.

## 3. Passes, interceptions et récupérations

Dans les 1 140 matchs, les statistiques d'équipe domicile et extérieur contiennent les agrégats de passes, passes précises, interceptions et récupérations. Les lignes joueur-match contiennent également les compteurs correspondants.

- 53 177 lignes joueur-match avec champs `total_pass`, `accurate_pass`, `interception` et `ball_recovery` présents.
- Les statistiques équipe incluent passes, passes précises, interceptions et récupérations pour les deux équipes sur les 1 140 matchs.
- Les champs `total_long_balls`, `accurate_long_balls`, `accurate_opposition_half_passes` et `total_opposition_half_passes` aident à caractériser la distribution et la progression globale.

**Limite déterminante :** ce sont des compteurs agrégés par match/joueur. Ils ne portent pas, action par action, une minute, une coordonnée de départ et d'arrivée, ni une relation vers l'action suivante. Ils ne permettent donc pas de calculer un PPDA événementiel robuste ni de reconstruire directement une récupération haute suivie d'une transition.

## 4. Changements et compositions

L'artefact séparé contient 1 140 fichiers de compositions confirmées. Chaque fichier expose les joueurs de départ et les remplaçants pour les deux équipes. L'inventaire des clés de ces fichiers ne montre pas de liste d'incidents, de paire joueur sortant/entrant ou de minute de remplacement.

Les compositions confirment donc la sélection et le statut titulaire/remplaçant, mais **pas le moment où chaque remplacement a eu lieu**. Les minutes individuelles jouées dans les statistiques joueur-match ne remplacent pas une chronologie fiable des changements.

## 5. État du score et événements de but

Les 1 140 `event_detail` contiennent les scores finaux domicile/extérieur et les scores à la mi-temps. Les 1 140 matchs contiennent aussi `xg_per_minute` avec minute et xG cumulé par équipe. La shotmap identifie les tirs de type `goal` et leur minute.

Ces données autorisent certaines analyses par score final/mi-temps et des analyses de tirs/buts horodatés. En revanche, les objets `event_detail` inspectés n'ont pas de tableau `events`, `incidents`, `timeline`, `substitutions` ou `comments`. On ne dispose donc pas d'une timeline exhaustive permettant d'associer chaque action à l'état exact du score après chaque but, carton ou changement.

## 6. Séquences de récupération et transition

Aucun des 1 140 objets inspectés ne contient un flux complet et ordonné d'actions individuelles avec type d'action, horodatage et coordonnées pour les passes, récupérations, interceptions et conduites. Les agrégats joueur/équipe et les tirs géolocalisés ne suffisent pas à reconstruire une séquence causale.

**Verdict :** séquences de récupération → progression → entrée dans le dernier tiers → tir **non disponibles dans l'archive inspectée**.

## 7. Conclusion opérationnelle

Nous possédons déjà :
1. les tirs géolocalisés et horodatés (28 333) ;
2. les agrégats de passes, interceptions et récupérations (équipe et joueur) ;
3. les scores finaux et mi-temps ;
4. les xG par minute ;
5. les XI et listes de remplaçants pour 1 140 matchs.

Il manque, ou n'est pas démontré dans ces artefacts :
1. les passes individuelles avec minute et coordonnées ;
2. les interceptions/récupérations individuelles avec minute et coordonnées ;
3. la timeline des substitutions avec joueur entrant/sortant et minute ;
4. la timeline complète des buts/cartons/événements avec état du score ;
5. les séquences ordonnées permettant de calculer les transitions et le pressing événementiel.

Ne pas re-télécharger les shotmaps ni les agrégats déjà présents. La prochaine collecte doit cibler uniquement les flux d'événements/timelines et leurs coordonnées, après identification du contrat d'API exact et un test contrôlé du quota Bzzoiro. Aucun entraînement KTE n'est autorisé sur la base de cet inventaire seul.
