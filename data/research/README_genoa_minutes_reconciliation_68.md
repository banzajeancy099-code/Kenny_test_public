# Genoa 2023/24 — 68-row minutes reconciliation register

Branch: `kte-training-engines-test`

## Files

- Main register: `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv`
- External evidence ledger for the 44 formerly pending cases: `data/research/genoa_2023_24_external_review_batches_1_5.csv`
- Prior targeted validation: `data/research/genoa_2023_24_external_minutes_validation.json`
- Final eight review: `data/research/genoa_minutes_conflicts_lot7_8.csv`

## Baseline and integrity

- Genoa, Serie A 2023/24.
- 858 original Bzzoiro player-match rows.
- 790 exact SoccerData-reconstruction/Bzzoiro minute matches.
- 68 discrepancies.
- Unique discrepancy key: `date|player_id|match_id`.
- 68 rows in the main register; 68 unique keys; no duplicate keys.
- The 44 formerly pending rows have been reviewed in five external-source batches (10 + 10 + 10 + 10 + 4) and are recorded in the companion evidence ledger.
- No pending row remains in the register after those five batches.

## Minute interpretation

`soccerdata_minutes_reconstructed` is an elapsed-clock reconstruction from SoccerData lineup substitution times, not a credited-minute authority. It can overcount or undercount in added time, red-card cases, and late substitutions. `bzzoiro_minutes_raw` remains the provider's original value. The main register keeps both original values and a separate external reference/status; the companion ledger records source names, working reference, confidence and review notes for the 44 newly reviewed cases.

An external value is not automatically ground truth. If independent sources disagree (including 1-minute conventions), the ledger preserves a range or provisional status rather than forcing a single value.

## Current status distribution (68 rows)

| Status | Rows | Interpretation |
|---|---:|---|
| `RESOLVED_EXTERNAL_AGREEMENT` | 36 | Independent sources support a working value; raw providers remain unchanged. |
| `PROVISIONAL_EXTERNAL_SUPPORTED` | 8 | External support exists, but further confirmation or convention review is still appropriate. |
| `PROVISIONAL_PROVIDER_CONFLICT` | 6 | External sources disagree; ranges or unresolved conventions retained. |
| `PROVISIONAL_ONE_MINUTE_CONVENTION` | 1 | One-minute discrepancy not certified. |
| `PROVISIONAL_CLOCK_CONVENTION` | 1 | Late-clock convention discrepancy not certified. |
| `UNRESOLVED_MULTI_PROVIDER_CONFLICT` | 1 | Sommariva vs Bologna: conflicting published minute values; no single value selected. |
| `EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED` | 15 | Earlier external references remain documented but have not yet been re-arbitrated in the five new batches. |
| **Total** | **68** | **No row is silently overwritten.** |


## Five-batch external review result

The companion ledger contains exactly 44 unique keys, all present in the main 68-row register, with no duplicates or missing matches. Across those 44 newly reviewed cases, the recorded outcomes are 35 externally agreed and now scoped-certified values, 5 externally supported provisional values, and 4 provider/convention conflicts retained without forced resolution. The remaining 24 rows in the 68-key register are the 15 earlier references not yet re-arbitrated and the 9 cases previously documented in the corrected lot 4 / lot 7 evidence.

## Follow-up review of the remaining 19 cases

A further evidence pass reviewed all 19 non-resolved rows from the five-batch ledger. Ten rows now meet the scoped external-reconciliation threshold and were promoted to `RESOLVED_EXTERNAL_AGREEMENT` and added to the 35-row certificate. The remaining nine are deliberately not certified: five remain externally supported but require stronger independent minute confirmation; four retain provider/convention conflicts and must preserve their competing values/ranges. No original provider value was overwritten and all certificate rows remain `training_eligible=false`.

Newly promoted keys: Aaron Martín vs Torino (2023-09-03); Mateo Retegui vs Torino (2023-09-03); Albert Guðmundsson vs Lecce (2023-09-22); Pablo Galdames vs Atalanta (2023-10-22); Seydou Fini vs Atalanta (2023-10-22); Ruslan Malinovskyi vs Verona (2023-11-10); Alessandro Vogliacco vs Torino (2024-01-13); Kevin Strootman vs Torino (2024-01-13); Caleb Ekuban vs Salernitana (2024-01-21); Emil Bohinen vs Juventus (2024-03-17).

## Corrected lot 4 and final eight

- Corrected lot 4 replacement is Alan Matturro vs Bologna (2024-01-05), retained once as provisional.
- The duplicate Thorsby-vs-Verona row from the old lot 4 export is not imported twice; the genuine Thorsby-vs-Verona discrepancy appears once in the 68-key inventory.
- The final eight cases retain their detailed source notes in `genoa_minutes_conflicts_lot7_8.csv`.

## Safety and certification

- No raw SoccerData or Bzzoiro value has been overwritten.
- No merge into training data.
- No KPE/KTE training.
- No Neon writes.
- No production certification.
- The 26 externally agreed working values are review decisions, not permission to alter source records or train.

## Scoped KVE certification — 25 external minute reconciliations

- Certificate register: `data/research/genoa_2023_24_minutes_certification_25.csv`.
- Exactly 25 rows previously marked `RESOLVED_EXTERNAL_AGREEMENT` in the five-batch evidence ledger were promoted to `CERTIFIED_EXTERNAL_RECONCILIATION` for the narrow purpose of external credited-minute reconciliation.
- The certificate preserves the original SoccerData reconstruction and Bzzoiro raw minutes, the selected external reference, the source names, confidence and review note for every key.
- Certification scope is strictly limited to reconciliation of these 25 player-match minute records. It does not certify all 858 player-match rows, the 68 discrepancies as a whole, the upstream providers, the full KPE dataset, or the Genoa season archive.
- `training_eligible=false` for every certified row. No raw value is overwritten; no merge, KPE/KTE training, Neon write, or production certification is authorized by this certificate.
- The remaining 19 rows from the 44-case review remain provisional or conflicted; the 15 earlier references and 9 prior lot 4/lot 7 cases remain outside this 25-row certificate.

This is a complete 68-key discrepancy inventory and an external-review record for all 44 formerly pending cases. It is not a claim that all 68 minute values are production-certified.
