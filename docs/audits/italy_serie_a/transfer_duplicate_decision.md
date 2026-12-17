# Décision – groupes de transferts candidats au dédoublonnage

## Résultat de l'audit
| Saison | Groupes candidats | Lignes excédentaires |
|---|---:|---:|
| 2023/24 | 39 | 39 |
| 2024/25 | 44 | 44 |
| 2025/26 | 306 | 328 |
| **Total** | **389** | **411** |

## Décision de traitement
- **411 lignes excédentaires** : marquées comme candidates au dédoublonnage.
- **389 groupes** : conservés.
- **Données brutes** : intactes.
- **Matchs et journées** : aucune suppression.
- **Suppression définitive** : interdite tant que la sémantique des enregistrements n'est pas confirmée par une preuve fournisseur ou un registre officiel.

## Base de regroupement
Clé provisoire : identifiant joueur + date de transfert + club source + club destination + type de transfert.

Dans les 389 groupes, les différences observées concernent les identifiants d'enregistrement et les variantes textuelles des noms de clubs. Aucun autre champ métier non lié à l'identifiant ou au nom du club ne variait dans l'analyse fournie.

## Contrôle des apparitions / journées
Les journaux de joueurs contiennent 1 605 apparitions positives en minutes associées à 79 groupes. Ces apparitions sont des observations sportives distinctes ; elles ne sont pas des doublons de transferts. Aucun match sur la date calendaire déclarée du transfert n'a été observé dans le rapprochement effectué. Cela ne prouve toutefois pas la date légale d'enregistrement.

## Cas à ne pas fusionner automatiquement
Un groupe 2025/26 pour le joueur 146867 (Gabriele Di Paola), daté du 2025-11-04, présente deux codes de type de transfert différents (3 et 1). Il reste un conflit explicite, non résolu.

## Limites
- La signification officielle des codes de type de transfert n'est pas établie.
- Les dates de transfert peuvent être des dates par défaut ou de lot ; elles ne sont pas une preuve autonome d'entrée en vigueur.
- 803 enregistrements candidats dédoublonnés provisoirement ont au moins un identifiant d'extrémité d'équipe manquant dans l'analyse précédente (294, 241, 268 par saison).
- Les apparitions rétrospectives ne remplacent pas les documents officiels d'enregistrement.

**Décision finale : conserver toutes les lignes sources et tous les groupes ; maintenir 411 lignes en statut candidat seulement.**
