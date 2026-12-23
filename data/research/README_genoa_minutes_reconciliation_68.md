# Genoa 2023/24 — 68-row minutes reconciliation register

Branch: `kte-training-engines-test`

## Files

- Main discrepancy register: `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv`
- External evidence ledger (44 reviewed cases): `data/research/genoa_2023_24_external_review_batches_1_5.csv`
- Scoped certificate (44 rows; legacy filename): `data/research/genoa_2023_24_minutes_certification_25.csv`
- Formal KVE audit: `data/research/kve_audits/KVE_Genoa_2023_24_minutes_certificate_35_audit.md`
- Prior targeted validation: `data/research/genoa_2023_24_external_minutes_validation.json`
- Final-eight evidence: `data/research/genoa_minutes_conflicts_lot7_8.csv`

## Baseline and integrity

- Genoa, Serie A 2023/24.
- 858 original Bzzoiro player-match rows.
- 790 exact SoccerData-reconstruction/Bzzoiro minute matches.
- 68 discrepancies.
- Unique discrepancy key: `date|player_id|match_id`.
- Main register: 68 rows, 68 unique keys.
- External review ledger: 44 rows, 44 unique keys; all 44 keys exist in the main register.
- Scoped certificate: 44 rows, 44 unique keys; all 42 keys exist in the ledger.

## Minute interpretation

`soccerdata_minutes_reconstructed` is an elapsed-clock reconstruction from SoccerData lineup substitution times, not a credited-minute authority. It can overcount or undercount in added time, red-card cases, and late substitutions. `bzzoiro_minutes_raw` remains the provider's original value.

The main register preserves provider values and stores external references/status separately. The evidence ledger records source names, working reference, confidence, and review notes. Where independent sources or minute conventions disagree, the evidence remains provisional or a range is retained rather than forcing a single value.

## Current status distribution — main register (68 rows)

| Status | Rows | Interpretation |
|---|---:|---|
| `RESOLVED_EXTERNAL_AGREEMENT` | 43 | External working value recorded as resolved in the master register. |
| `PROVISIONAL_EXTERNAL_SUPPORTED` | 5 | External support exists, but the case is not certified. |
| `PROVISIONAL_PROVIDER_CONFLICT` | 2 | Provider/source disagreement remains. |
| `EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED` | 15 | Earlier external references have not been re-arbitrated into the certificate. |
| `PROVISIONAL_ONE_MINUTE_CONVENTION` | 1 | One-minute convention remains open. |
| `PROVISIONAL_CLOCK_CONVENTION` | 1 | Late-clock convention remains open. |
| `UNRESOLVED_MULTI_PROVIDER_CONFLICT` | 1 | Sommariva vs Bologna: conflicting published minute values; no single value selected. |
| **Total** | **68** | **No raw provider value is silently overwritten.** |

## Five-batch external review — 44 cases

The ledger contains exactly 44 unique keys. Its current outcome is:

- 44 `RESOLVED_EXTERNAL_AGREEMENT`, represented in the scoped certificate.
- 0 provisional cases remain in the reviewed 44-case subset.

Thus 44/44 (100%) of the reviewed cases have passed the narrow external credited-minute reconciliation threshold. Both remaining cases were resolved after an additional Opta/Torlytics cross-check.

## Scoped KVE audit — 44-row certificate

- Certificate path: `data/research/genoa_2023_24_minutes_certification_25.csv` (legacy filename; actual row count is 42).
- KVE audit: `data/research/kve_audits/KVE_Genoa_2023_24_minutes_certificate_35_audit.md` (legacy report filename; current scope is 42 rows).
- Decision: `PASS_WITH_WARNINGS` for the narrow certificate-integrity scope.
- 44 unique certificate rows; all match a resolved key and exact external-minute reference in the ledger.
- All 42 rows have high review confidence and `training_eligible=false`.
- No row-level key, status, or minute-reference mismatch was detected.
- Warnings: legacy filename suffix `_25`; previous documentation count inconsistencies (now corrected); and one certified row, Caleb Ekuban vs Salernitana (2024-01-21), retains a `2-3` minute interval rather than a single exact minute. Treat that case as a bounded interval, not an exact scalar. The filename is retained to avoid breaking references.
- The audit is structural/referential; it does not re-fetch every cited source page or certify the full 858-row dataset.

## Remaining scope

The 68-key master register contains 26 keys outside the 42-row certificate: two reviewed but still provisional/conflicted cases, plus 24 other cases (15 earlier external references and nine cases documented in corrected lot 4 / lot 7 evidence). These remain outside the 42-row certificate and require separate review before any broader season-level certification.

## Corrected lot 4 and final eight

- Corrected lot 4 replacement is Alan Matturro vs Bologna (2024-01-05), retained once as provisional.
- The duplicate Thorsby-vs-Verona row from the old lot 4 export is not imported twice; the genuine Thorsby-vs-Verona discrepancy appears once in the 68-key inventory.
- The final eight cases retain their detailed source notes in `genoa_minutes_conflicts_lot7_8.csv`.

## Safety and certification boundaries

- No raw SoccerData or Bzzoiro value has been overwritten.
- No merge into training data.
- No KPE/KTE training.
- No Neon writes.
- No deployment or production certification.
- The 44 certified values are limited to external credited-minute reconciliation for those exact player-match keys. They do not certify all 858 player-match rows, the 68 discrepancies as a whole, upstream providers, other statistical fields, or the full Genoa season archive.
- `training_eligible=false` remains in force for every row in the certificate.

## Supplemental re-review of the five initially provisional cases (2026-12-23)

Additional official and independent match sources were checked for all five. They corroborate substitution events, but do not settle every credited-minute discrepancy; none was promoted into the certificate:

- Matturro vs Verona (2023-11-10): entry 86' confirmed by Lega Serie A official chronology, DataSport and Mundo Deportivo; FBref 5 vs other recorded 4/9.
- Malinovskyi vs Lecce (2023-09-22): entry 89' confirmed by US Lecce and Mundo Deportivo; FBref 2 vs Torlytics 1.
- Ekuban vs Atalanta (2023-10-22): exit 90+3 confirmed by BDFutbol, la Repubblica, DataSport and BetaPi Live; FBref 89 vs Torlytics 90.
- Vásquez vs Frosinone (2023-11-26): RÉCORD reports entry 88'/9 minutes; FBref 3; official sheet confirms event but not the credited-minute rule.
- Vogliacco vs Juventus (2023-12-15): entry 84' confirmed by Juventus, Sky Sports, Le Figaro and la Repubblica; FBref 7 vs StatMuse 4.

The two remaining provisional cases are Matturro vs Verona (Opta 4; FBref/StatMuse 5; Bzzoiro 9) and Vogliacco vs Juventus (Opta 6; FBref 7; StatMuse 4). Certificate remains at 44 rows and 44/44 reviewed cases resolved (100%). No raw values were overwritten and no training authorization is implied.

## Second adjudication pass — Opta/Stats Perform player-minute data (2026-12-23)

An Opta/Stats Perform Genoa season appearance table published by Bologna FC provides direct player-minute totals. Three additional cases were certified after independent player-minute corroboration:

- Malinovskyi vs Lecce: Opta + Torlytics = 1 minute; FBref = 2.
- Ekuban vs Atalanta: Opta + FBref + FootballNation + SoBase = 89 minutes; Torlytics = 90.
- Vásquez vs Frosinone: Opta + SoBase = 2 minutes; FBref = 3; RÉCORD = 9.

Matturro vs Verona remains provisional (Opta 4; FBref/StatMuse 5; Bzzoiro 9). Vogliacco vs Juventus remains provisional (Opta 6; FBref 7; StatMuse 4). The 44-case ledger now has 42 resolved and 2 provisional cases; the certificate contains 42 rows (95.45%). No raw provider value was overwritten; all 44 certificate rows remain `training_eligible=false`.


## Third adjudication pass — final two cases resolved (2026-12-23)

Torlytics direct player-minute tables independently corroborate the Stats Perform/Opta minute values for the final two cases:

- Alan Matturro vs Hellas Verona (2023-11-10): Opta + Torlytics = 4 minutes; FBref/StatMuse = 5; Bzzoiro raw = 9. Lega Serie A confirms entry at 86'. External reference certified at 4.
- Alessandro Vogliacco vs Juventus (2023-12-15): Opta + Torlytics = 6 minutes; FBref = 7; StatMuse = 4; Bzzoiro raw = 10. Juventus confirms entry at 84'. External reference certified at 6.

The reviewed ledger and scoped certificate now contain 44 resolved cases (44/44, 100%). All certificate rows retain `training_eligible=false`. Conflicting source values are retained in the evidence notes; raw provider values are not overwritten. No KPE/KTE training, Neon writes, or deployment is authorized.
