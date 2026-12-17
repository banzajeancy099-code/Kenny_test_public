# Italy Serie A — archive recovery (2023/24–2025/26)

## Status

Recovered from existing GitHub Actions archives only. This is an archive consolidation and integrity check, not a new data collection or a temporal certification.

- No new API calls.
- No Neon writes.
- No model training or deployment.
- No odds or H2H requested.
- No source rows deleted or automatically merged.

## Source artifacts

| Purpose | Artifact ID |
|---|---:|
| Historical collection (raw events, player logs, transfers) | 17029916498 |
| Final player/team-season recovery | 17084998349 |
| Typed team-match audit | 17045287054 |
| Club-season descriptive statistics | 17043851384 |

All four source ZIP archives passed integrity testing.

## Recovered inventory

| Season | Event JSON files | Player match logs | Team-scoped player-season files | Transfer rows |
|---|---:|---:|---:|---:|
| 2023/24 | 380 | 753 | 20 | 2,889 |
| 2024/25 | 380 | 765 | 20 | 2,930 |
| 2025/26 | 380 | 772 | 20 | 3,428 |
| **Total** | **1,140** | **2,290** | **60** | **9,247** |

The 60 club-season descriptive files are included as retrospective controls only. They are not certified pre-match predictors.

## Duplicate archive verification

The historical collection archive and final recovery archive share 3,438 season-relative file paths. All 3,438 shared files have identical SHA-256 hashes. No differing shared file was found. The final recovery archive is therefore used as the canonical copy; the earlier archive is not duplicated into the consolidated package.

## Typed team-match audit

The typed CSV outputs are retained as supporting audit evidence. They can verify the typed representation of values already present in the raw JSON. They are derived outputs and cannot recover or create missing values.

## Transfer review — candidates only

Candidate groups use the same player ID, transfer date, from-team ID, to-team ID, and transfer type. These are review candidates, not confirmed duplicates. All original transfer rows remain preserved.

| Season | Rows | Candidate groups | Excess rows if later deduplicated | Missing from-team IDs | Missing to-team IDs | Missing from-team names | Missing to-team names |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023/24 | 2,889 | 39 | 39 | 204 | 133 | 15 | 12 |
| 2024/25 | 2,930 | 44 | 44 | 207 | 88 | 17 | 11 |
| 2025/26 | 3,428 | 306 | 328 | 195 | 127 | 18 | 18 |
| **Total** | **9,247** | **389** | **411** | **606** | **348** | **50** | **41** |

Name variants are present among candidate groups. Alias normalization and ID reconciliation still require a separate review. No alias is promoted to a canonical team identity based only on a text match.

## Still unrecovered

- The away-side xG observation for event_id 1428 remains missing; no independent copy was identified in the reviewed archives.
- Metrics absent from the raw event JSON remain unrecovered; no independent archive copy was identified.
- No H-3 temporal proof is established by this recovery. Retrospective season aggregates remain descriptive only.

## Consolidated package

The ZIP package consolidates the final recovery archive with the typed team-match audit, one copy of the club-season descriptive audit, and a machine-readable recovery report. The original source archives remain unchanged.
