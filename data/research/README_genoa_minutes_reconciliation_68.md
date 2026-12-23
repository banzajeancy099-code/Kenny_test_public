# Genoa 2023/24 — 68-row minutes reconciliation register

Branch: `kte-training-engines-test`

## Register

- CSV: `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv`
- Scope: Genoa, Serie A 2023/24.
- Rows: 68 discrepancies, reconstructed from the original SoccerData and Bzzoiro GitHub Actions artifacts.
- Unique key: `date|player_id|match_id`.
- Raw values are retained in separate columns: `soccerdata_minutes_reconstructed` and `bzzoiro_minutes_raw`.

## Reproducible source reconstruction

The SoccerData Actions artifact `17592831603` contains `genoa_lineups.csv` and the match sheets. The KPE/Bzzoiro artifact `17332731364` contains `engine_inputs/appearances.csv` and `engine_inputs/players.csv`.

The register was rebuilt by:
1. Selecting Genoa lineup rows with `appearances = 1` (578 played rows).
2. Reconstructing elapsed minutes from SoccerData substitution clocks: `end - start`, with `start = 0` and `end = 90`. This is an elapsed-clock estimate, not credited-minute ground truth.
3. Joining player/date identities to the 858 Bzzoiro player-match rows using normalized player names and the original player IDs.
4. Filling the 280 rows absent from the played SoccerData lineup with 0 only where Bzzoiro participation also records 0 minutes.
5. Selecting rows where reconstructed SoccerData minutes differ from Bzzoiro minutes.

Checks on the reconstructed register:
- 858 Bzzoiro player-match rows in the source.
- 578 played rows joined to SoccerData.
- 280 unused rows with zero minutes.
- 68 minute discrepancies.
- 68 unique player/date/match keys; no duplicate keys.
- 10 CSV columns on every data row.

The repository's comparison audit JSON independently records 858 matched identities, 790 exact minute matches and 68 discrepancies. Its mean absolute difference is a historical audit statistic; the reconstruction here should not be treated as certified credited minutes.

## Evidence/status currently attached

- 15 rows have an external reference recorded in `genoa_2023_24_external_minutes_validation.json`. Those references are not automatically certified truth.
- The eight final-lot cases retain their individual statuses and external sources from `genoa_minutes_conflicts_lot7_8.csv`.
- The corrected lot 4 replacement, Alan Matturro vs Bologna (2024-01-05), is present once as provisional, with the cited 6-minute working reference. The erroneous lot 4 Thorsby-vs-Verona duplicate is not used as a second row; that player-match remains only once because it is a genuine discrepancy also present in the external-validation audit.
- The prior lot 1–6 CSV exports are not all stored in this branch. Therefore their historical lot labels and detailed notes have not been fabricated or inferred for the remaining rows.

## Current state

- 1 row: `RESOLVED_EXTERNAL_AGREEMENT` (Ankeye vs Sassuolo).
- 8 rows: the lot 7 cases (6 provisional, 1 externally resolved, 1 unresolved).
- 1 additional row: corrected lot 4 replacement, Alan Matturro vs Bologna (provisional).
- 15 rows: earlier external references available but not certified.
- 44 rows: pending an individual external re-check.

These categories overlap conceptually only in the source evidence history; each row has exactly one current status in the CSV. A working reference is not a certified final value.

## Safety

- No Bzzoiro or SoccerData raw value has been overwritten.
- No merge into training data.
- No KPE/KTE training.
- No Neon writes.
- No production certification.

This register is a complete **68-key discrepancy inventory**, not a claim that all 68 minutes are already resolved.
