# KVE Formal Audit — Genoa 2023/24 — 39 certified minute reconciliations

- Audit ID: KVE-GENOA-2023-24-MINUTES-035
- Audit date: 2026-12-23
- Repository: `banzajeancy099-code/Kenny_test_public`
- Branch: `kte-training-engines-test`
- Audit result: **PASS_WITH_WARNINGS**
- Audit type: independent structural, referential, status, and eligibility audit of the existing 39-row external-minutes certificate.
- This is not a fresh re-verification of every cited external website and not a certification of the full Genoa player-match dataset.

## Audited artifacts and immutable input fingerprints

| Artifact | Path | Blob SHA |
|---|---|---|
| Certificate (39 rows; legacy filename suffix `_25`) | `data/research/genoa_2023_24_minutes_certification_25.csv` | `40944f24c06abf4d6bc8fd994ab40f6b5d860e28` |
| External review ledger | `data/research/genoa_2023_24_external_review_batches_1_5.csv` | `03e26c2b893f0fa6777cceb08aa5c44cd1ffb644` |
| Main 68-key discrepancy register | `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv` | `58b4fa6a0c086a463dd861de5efecb6dc7786ac8` |
| README before audit correction | `data/research/README_genoa_minutes_reconciliation_68.md` | `faecdb726c8fd7f9e27a48f9643184ae3bc9099a` |

## Formal checks

| ID | Control | Result | Evidence |
|---|---|---|---|
| KVE-01 | Certificate contains exactly 39 data rows | PASS | 39 rows parsed |
| KVE-02 | Certificate keys are unique | PASS | 39 unique `player_match_key` values |
| KVE-03 | Every certificate key exists in the 44-row evidence ledger | PASS | 0 missing keys |
| KVE-04 | Every certified key is marked `RESOLVED_EXTERNAL_AGREEMENT` in the ledger | PASS | 39/39 |
| KVE-05 | Certified external minute value matches the ledger reference exactly | PASS | 0 value/status mismatches |
| KVE-06 | Every certificate row has `CERTIFIED_EXTERNAL_RECONCILIATION` status | PASS | 35/35 |
| KVE-07 | Every certificate row has high review confidence | PASS | 35/35 |
| KVE-08 | No certified row is marked training eligible | PASS | 0 true; all 35 false |
| KVE-09 | Main discrepancy register integrity | PASS | 68 rows, 68 unique keys |
| KVE-10 | Ledger completeness/status accounting | PASS | 44 rows, 44 unique keys; 39 resolved + 1 supported provisional + 4 conflicts |
| KVE-11 | Documentation agrees with current artifacts | WARNING | README contained stale and contradictory counts/scope language; corrected in the accompanying documentation update |
| KVE-12 | Certificate filename accurately reflects row count | WARNING | Filename still says `certification_25` while file contains 35 rows; retained to avoid breaking references |
| KVE-13 | Certified reference is a single numeric minute value on every row | WARNING | 38 rows have a scalar value; Caleb Ekuban vs Salernitana (2024-01-21) retains the interval `2-3` while carrying the certified status. This is a bounded reconciliation, not a single exact minute. |

## Reconciliation summary

- 39/44 reviewed discrepancy cases are certified for external credited-minute reconciliation (79.55%).
- 5/44 remain deliberately uncertified: 1 `PROVISIONAL_EXTERNAL_SUPPORTED` and 4 `PROVISIONAL_PROVIDER_CONFLICT`.
- The 68-row master register contains 36 `RESOLVED_EXTERNAL_AGREEMENT`, 9 `PROVISIONAL_EXTERNAL_SUPPORTED`, 5 `PROVISIONAL_PROVIDER_CONFLICT`, 15 `EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED`, one `PROVISIONAL_ONE_MINUTE_CONVENTION`, one `PROVISIONAL_CLOCK_CONVENTION`, and one `UNRESOLVED_MULTI_PROVIDER_CONFLICT`.
- The 44-row ledger is a selected review subset, not the full 68-row register.

## Audit interpretation and limitations

The certificate is internally consistent with its evidence ledger. Four additional cases were promoted after source review: Caleb Ekuban vs Torino (17), George Pușcaș vs Atalanta (7), Silvan Hefti vs Frosinone (3), and Emil Bohinen vs Lecce (1). It preserves the raw SoccerData reconstruction and Bzzoiro minutes in separate columns and records an external reference value, sources, confidence, and review note. The certificate scope is only the 39 selected player-match credited-minute reconciliations.

This audit did not re-fetch or independently re-adjudicate all cited source pages. It does not validate source authenticity beyond the recorded provenance, event-feed completeness, player identity across the entire season, all 858 player-match records, the 38-match archive, or the semantic accuracy of every other statistical field. It does not certify the Genoa season dataset as a whole.

## KVE decision

**PASS_WITH_WARNINGS** for the narrow 39-row minutes-certificate integrity scope.

The warnings are documentary/naming defects plus one semantic qualification: the Caleb Ekuban–Salernitana record preserves a 2–3 minute interval rather than a single exact value. No key/status/value mismatch exists between the certificate and ledger, but that row must not be treated as an exact scalar minute. The certificate may be used as an auditable reference layer for these 39 minute cases only. It must not be merged into raw provider data as an overwrite.

## Explicit non-authorization

- `training_eligible=false` remains mandatory for all 39 rows.
- No KPE or KTE training is authorized.
- No Neon writes, database migration, deployment, or production certification is authorized.
- The remaining 33 discrepancy keys outside this 39-row certificate remain outside its scope (9 in the reviewed ledger plus 24 other keys in the master register).
