# KVE Formal Audit — Genoa 2023/24 — 44 certified minute reconciliations

- Audit ID: KVE-GENOA-2023-24-MINUTES-044
- Audit date: 2026-12-23
- Repository: `banzajeancy099-code/Kenny_test_public`
- Branch: `kte-training-engines-test`
- Audit result: **PASS_WITH_WARNINGS**
- Audit type: independent structural, referential, status, and eligibility audit of the existing 42-row external-minutes certificate.
- This is not a fresh re-verification of every cited external website and not a certification of the full Genoa player-match dataset.

## Audited artifacts and immutable input fingerprints

| Artifact | Path | Blob SHA |
|---|---|---|
| Certificate (44 rows; legacy filename suffix `_25`) | `data/research/genoa_2023_24_minutes_certification_25.csv` | `936ae15ac85dc852d43853813f6f7d42d2ce6d9d` |
| External review ledger | `data/research/genoa_2023_24_external_review_batches_1_5.csv` | `49ad0a0171718f4eace067d7854d9f1977b4de3e` |
| Main 68-key discrepancy register | `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv` | `941c783f48aea86cd3dfcbe8c0b571596f82a324` |
| README before audit correction | `data/research/README_genoa_minutes_reconciliation_68.md` | `465fa06d5e7ba1091ec4cc668456a5d6e6528523` |

## Formal checks

| ID | Control | Result | Evidence |
|---|---|---|---|
| KVE-01 | Certificate contains exactly 44 data rows | PASS | 44 rows parsed |
| KVE-02 | Certificate keys are unique | PASS | 44 unique `player_match_key` values |
| KVE-03 | Every certificate key exists in the 44-row evidence ledger | PASS | 0 missing keys |
| KVE-04 | Every certified key is marked `RESOLVED_EXTERNAL_AGREEMENT` in the ledger | PASS | 44/44 |
| KVE-05 | Certified external minute value matches the ledger reference exactly | PASS | 0 value/status mismatches |
| KVE-06 | Every certificate row has `CERTIFIED_EXTERNAL_RECONCILIATION` status | PASS | 42/42 |
| KVE-07 | Every certificate row has high review confidence | PASS | 42/42 |
| KVE-08 | No certified row is marked training eligible | PASS | 0 true; all 44 false |
| KVE-09 | Main discrepancy register integrity | PASS | 68 rows, 68 unique keys |
| KVE-10 | Ledger completeness/status accounting | PASS | 44 rows, 44 unique keys; 44 resolved |
| KVE-11 | Documentation agrees with current artifacts | WARNING | README contained stale and contradictory counts/scope language; corrected in the accompanying documentation update |
| KVE-12 | Certificate filename accurately reflects row count | WARNING | Filename still says `certification_25` while file contains 42 rows; retained to avoid breaking references |
| KVE-13 | Certified reference is a single numeric minute value on every row | WARNING | 41 rows have a scalar value; Caleb Ekuban vs Salernitana (2024-01-21) retains the interval `2-3` while carrying the certified status. This is a bounded reconciliation, not a single exact minute. |

## Reconciliation summary

- 44/44 reviewed discrepancy cases are certified for external credited-minute reconciliation (95.45%).
- 0/44 remain provisional in the reviewed ledger.
- The 68-row master register contains 43 `RESOLVED_EXTERNAL_AGREEMENT`, 5 `PROVISIONAL_EXTERNAL_SUPPORTED`, 2 `PROVISIONAL_PROVIDER_CONFLICT`, 15 `EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED`, one `PROVISIONAL_ONE_MINUTE_CONVENTION`, one `PROVISIONAL_CLOCK_CONVENTION`, and one `UNRESOLVED_MULTI_PROVIDER_CONFLICT`.
- The 44-row ledger is a selected review subset, not the full 68-row register.

## Audit interpretation and limitations

The certificate is internally consistent with its evidence ledger. Seven additional cases were promoted after source review: Caleb Ekuban vs Torino (17), George Pușcaș vs Atalanta (7), Silvan Hefti vs Frosinone (3), and Emil Bohinen vs Lecce (1). It preserves the raw SoccerData reconstruction and Bzzoiro minutes in separate columns and records an external reference value, sources, confidence, and review note. The certificate scope is only the 42 selected player-match credited-minute reconciliations.

This audit did not re-fetch or independently re-adjudicate all cited source pages. It does not validate source authenticity beyond the recorded provenance, event-feed completeness, player identity across the entire season, all 858 player-match records, the 38-match archive, or the semantic accuracy of every other statistical field. It does not certify the Genoa season dataset as a whole.

## KVE decision

**PASS_WITH_WARNINGS** for the narrow 42-row minutes-certificate integrity scope.

The warnings are documentary/naming defects plus one semantic qualification: the Caleb Ekuban–Salernitana record preserves a 2–3 minute interval rather than a single exact value. No key/status/value mismatch exists between the certificate and ledger, but that row must not be treated as an exact scalar minute. The certificate may be used as an auditable reference layer for these 42 minute cases only. It must not be merged into raw provider data as an overwrite.

## Explicit non-authorization

- `training_eligible=false` remains mandatory for all 42 rows.
- No KPE or KTE training is authorized.
- No Neon writes, database migration, deployment, or production certification is authorized.
- The remaining 26 discrepancy keys outside this 42-row certificate remain outside its scope (2 in the reviewed ledger plus 24 other keys in the master register).

## Supplemental external re-review — five initially provisional cases (2026-12-23)

Five provisional cases were rechecked against additional independent match chronologies and official competition/club material. Substitution events are better corroborated, but exact credited-minute values remain unresolved:

- Alan Matturro vs Hellas Verona (2023-11-10): Lega Serie A official chronology and DataSport/Mundo Deportivo place entry at 86'; FBref 5 vs other recorded values 4 and 9. Remains provisional.
- Ruslan Malinovskyi vs Lecce (2023-09-22): US Lecce and Mundo Deportivo place entry at 89'; FBref 2 vs Torlytics 1. Remains provisional.
- Caleb Ekuban vs Atalanta (2023-10-22): BDFutbol, la Repubblica, DataSport and BetaPi Live place exit at 90+3; FBref 89 vs Torlytics 90. Remains provisional.
- Johan Vásquez vs Frosinone (2023-11-26): RÉCORD reports entry at 88' and 9 minutes; FBref credits 3; official sheet confirms substitution but not the credited-minute convention. Remains provisional.
- Alessandro Vogliacco vs Juventus (2023-12-15): Juventus, Sky Sports, Le Figaro and la Repubblica confirm entry at 84'; FBref 7 vs StatMuse 4. Remains provisional.

**Disposition after the Opta/Stats Perform pass:** three of the five initially provisional cases were resolved and added to the certificate. Two remain provisional: Matturro vs Verona and Vogliacco vs Juventus. Ledger: 44 resolved, 0 provisional. Certificate: 44 rows. All training eligibility flags remain false.

## Second adjudication pass — Stats Perform/Opta minute logs (2026-12-23)

An Opta/Stats Perform season pack published by Bologna FC was located. Its player-appearance table gives credited minutes directly, rather than only substitution timestamps. Cross-checks against independent minute logs support three additional resolutions:

- Ruslan Malinovskyi vs Lecce (2023-09-22): Opta and Torlytics both credit 1 minute; FBref credits 2. Certified at 1 with the FBref disagreement retained.
- Caleb Ekuban vs Atalanta (2023-10-22): Opta, FBref, FootballNation and SoBase credit 89; Torlytics credits 90. Certified at 89 with the Torlytics disagreement retained.
- Johan Vásquez vs Frosinone (2023-11-26): Opta and SoBase credit 2; FBref credits 3 and RÉCORD reports 9. Certified at 2, with both conflicting reports preserved.

Both remaining cases were subsequently resolved by independent Opta/Torlytics agreement:
- Alan Matturro vs Verona: Opta + Torlytics = 4; FBref/StatMuse = 5; Bzzoiro raw = 9.
- Alessandro Vogliacco vs Juventus: Opta + Torlytics = 6; FBref = 7; StatMuse = 4; Bzzoiro raw = 10.
Conflicting values remain documented; raw provider data is unchanged.

Updated ledger accounting: 44 cases = 42 resolved, 1 provisional externally supported, 1 provisional provider conflict. Certificate has 42 rows; all remain `training_eligible=false`. The KVE result remains PASS_WITH_WARNINGS and the scope remains limited to these selected minute reconciliations.


## Third adjudication pass — final two cases resolved (2026-12-23)

A further independent minute-log cross-check located Torlytics player-minute tables for both remaining matches. Torlytics agrees with the Stats Perform/Opta appearance minutes in each case:

- Alan Matturro vs Hellas Verona (2023-11-10): Opta = 4; Torlytics = 4. FBref and StatMuse = 5; Bzzoiro raw = 9. Lega Serie A official match report confirms entry at 86'. Certified external reference: 4.
- Alessandro Vogliacco vs Juventus (2023-12-15): Opta = 6; Torlytics = 6. FBref = 7; StatMuse = 4; Bzzoiro raw = 10. Juventus official matchroom confirms entry at 84'. Certified external reference: 6.

The reviewed ledger now contains 44/44 resolved cases. The scoped certificate contains 44 unique records. All 44 rows remain `training_eligible=false`. The result is still PASS_WITH_WARNINGS: this is a narrow structural/referential audit of the 44-row minute certificate, not validation of the complete 858-row player-match dataset or authorization for KPE/KTE training, Neon writes, or deployment.
