# KVE Genoa 2023/24 — reconciliation correction v2

**Scope:** 68 minute-discrepancy keys, 44 externally reviewed rows, 44 certificate rows.  
**Branch:** `kte-genoa-certified-minutes-overlay`  
**Status:** `PASS_WITH_WARNINGS — MINUTES-ONLY SUBSET`; not a whole-dataset certification.

## Corrected counts

The primary register contains 68 unique keys. Its current status distribution is:

| Register status | Rows |
|---|---:|
| RESOLVED_EXTERNAL_AGREEMENT | 45 |
| EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED | 15 |
| PROVISIONAL_EXTERNAL_SUPPORTED | 4 |
| PROVISIONAL_ONE_MINUTE_CONVENTION | 1 |
| PROVISIONAL_PROVIDER_CONFLICT | 1 |
| PROVISIONAL_CLOCK_CONVENTION | 1 |
| UNRESOLVED_MULTI_PROVIDER_CONFLICT | 1 |
| **Total** | **68** |

The external review ledger contains 44 unique keys and the certificate contains the same 44 keys. Therefore 44/44 ledger rows are represented in the certificate. The register has 45 rows marked resolved, but one key — `2024-05-12|76208|313104` (David Ankeye vs Sassuolo) — is marked resolved in the register without a corresponding row in the external evidence ledger or certificate. It is **not** counted as certified.

There are consequently **24 register keys outside the 44-row certificate**:
- 23 not certified by the existing ledger/certificate;
- 1 register-only resolved row with missing traceable evidence.

The certificate contains 43 numeric minute values and one interval `2-3`. The interval is retained as a certified evidence range but is not converted to a single numeric value for model features.

## Fingerprint policy

The overlay workflow emits SHA-256 fingerprints for:
- immutable KPE source archive;
- source normalized CSV;
- certificate, register and external ledger;
- derived normalized CSV;
- full derived archive;
- 858-row overlay CSV.

Fingerprints are generated from the exact bytes used by the workflow, not manually copied from an earlier run. See `genoa_2023_24_minutes_overlay_audit.json` in the workflow artifact.

## External minute overlay

- Source archive is downloaded read-only from KPE workflow run `50544970909`.
- 858 player-match rows are retained with unchanged keys.
- 43 numeric certified references are applied only in a derived ZIP.
- The interval-valued case remains non-numeric and is not applied.
- Original Bzzoiro minutes and original participation status are retained in `minutes_raw_bzzoiro` and `participation_status_raw`.
- All uncertified rows continue to use original Bzzoiro minutes.
- `training_eligible=false`; no supervised training, Neon writes, odds or H2H.

## 24-key review

See `genoa_2023_24_minutes_review_remaining_24.csv`. This is a source-led research register, not a new certificate. A single FBref/StatMuse/Datasport match-log result or an official substitution timeline alone does not automatically satisfy the two-independent-minute-source rule. Conflicts and unverified keys remain open.

## KPE–KTE rebuild

The companion workflow rebuilds:
- 38 match-level bridge rows;
- player-level histories using strictly prior Genoa matches;
- the seven preselected KTE candidate variables:
  1. season goals per 90;
  2. season assists per 90;
  3. season completed passes per 90;
  4. season tackles won per 90;
  5. season clearances per 90;
  6. recent-five goals per 90;
  7. recent-five tackles won per 90.

The 380-row Serie A candidate matrix remains exploratory. Only Genoa's 38 rows receive Genoa-derived player features; other clubs remain null. No training is started.

## Event validation

The original Bzzoiro archive contains 38 match-level shotmaps and 87 shotmap goal events, while the season score ledger totals 90 goals. Shotmaps are not a complete event feed; the three-goal difference is an unresolved coverage gap, not proof of three missing goals in the match record. Official match reports and provider event timelines must be reconciled match by match before event certification.
