# KTE — Serie A descriptive memory, 2023/24–2025/26

**Build status:** `EXPERIMENTAL_DESCRIPTIVE_MEMORY_NOT_CERTIFIED`  
**GitHub Actions run:** [51474834519](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51474834519) — success  
**Artifact:** `kte-serie-a-three-season-descriptive-memory` (90-day Actions retention)

## Coverage

| Season | Matches | Clubs | Rounds | Goals |
|---|---:|---:|---:|---:|
| 2023/24 | 380 | 20 | 38 | 992 |
| 2024/25 | 380 | 20 | 38 | 973 |
| 2025/26 | 380 | 20 | 38 | 922 |
| **Total** | **1,140** | **60 club-season records** | **114 round-seasons** | **2,887** |

The 2024/25 reference contains 370 rows marked `SOURCE_FT` and 10 rows recovered from the upstream OpenFootball text archive. They remain explicitly labelled by provenance in the generated JSON; they were not silently relabelled as direct FT source rows.

## Built descriptive outputs

- One independent championship memory per season.
- One memory per club-season, including goals for/against, points, points per match, goal difference, clean sheets, failed-to-score rate, home/away profiles, and six phase profiles.
- Retrospective chronological club trajectories ordered by played date/time.
- Final standings derived from the completed match scores.
- Cross-season comparisons for clubs whose normalized source team names match exactly: 25 distinct club identities, 15 appearing in all three seasons, 5 in two seasons, and 5 in one season; 35 consecutive-season transitions.

**Identity constraint:** cross-season club matching uses exact normalized source team names only. No speculative alias merges were made.

## Scope and safety

This is retrospective descriptive memory, not predictive training. The run used completed results only and did not fit a prediction model. It used no odds, H2H, friendlies, cups, imputations, Neon writes, or deployment. H-3 temporal certification remains false.

The 16 postponed/reprogrammed fixtures remain a separate calendar-evidence workstream. This build orders matches by the played date/time in the results reference; it does not infer first official programming or independently certify the postponement history.

## Source integrity

- Source: `data/training/italy_openfootball_results_reference_2023-24_to_2025-26.json`
- SHA-256: `55b9281ee892e70be45538a7e2ea5ded3816c3e137dee9763c1c3113f76825ea`
- Source kind: `RESULTS_ONLY_REFERENCE_NOT_TRAINING_DATA`

The full machine-readable memory and report are attached to the linked Actions run as an artifact. This repository report is a durable summary, not a certification of the source's pre-match publication timestamps.
