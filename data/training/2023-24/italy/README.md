# KTE Italy Serie A 2023/24 — engine input

This is a single-championship, single-season input for Italy Serie A 2023/24 only.

- 380 finished fixtures, 380 unique event IDs, 20 clubs, 38 rounds.
- 105 columns total, including 88 candidate features.
- Player match log source coverage: 17,698 rows across all 380 events.
- Six season stages are mapped from matchday progress using the agreed 0–<10%, 10–<25%, 25–<50%, 50–<65%, 65–<90%, 90–100% thresholds.
- Feature snapshots are computed before appending the results of fixtures with the same kickoff timestamp.
- No odds, H2H, cup matches, friendlies, or imputation.
- Target labels are retained only as labels, never as predictors.

## Important correction
The previously generated `fixtures_index.csv` was invalid: it repeated Empoli vs Hellas Verona across the season. This input rejects that index and reconstructs fixtures from each raw event's `event_detail`.

## Certification
The data is exploratory and NOT H-3 certified. The evidence registry deliberately contains no fabricated proofs. The KTE preflight must reject all candidate features until match-by-match source references, observed_at, available_at and certification are independently verified.

No model fitting, Neon write, production deployment, or promotion is authorized by this package.
