# Genoa 2023/24 — 68-row minutes reconciliation register

**Current audit branch:** `kte-genoa-certified-minutes-overlay`  
**Scope:** external credited-minute reconciliation only; not a whole-season statistical certification.

## Canonical files

- Main discrepancy register: `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv`
- External evidence ledger: `data/research/genoa_2023_24_external_review_batches_1_5.csv`
- 44-row certificate (legacy filename): `data/research/genoa_2023_24_minutes_certification_25.csv`
- Corrected KVE report: `data/research/kve_audits/KVE_Genoa_2023_24_minutes_reconciliation_v2.md`
- Review of the 24 keys outside the certificate: `data/research/genoa_2023_24_minutes_review_remaining_24.csv`
- Overlay builder: `scripts/build_genoa_external_minutes_overlay.py`
- Three missing shotmap goal markers externally reviewed: `data/research/genoa_2023_24_shotmap_goal_gap_external_review.csv`
- KPE–KTE rebuild workflow: `.github/workflows/kte-genoa-certified-minutes-overlay.yml`

## Reconciled counts

- Original Bzzoiro source: 858 player-match rows.
- Main register: 68 rows / 68 unique keys.
- External evidence ledger: 44 rows / 44 unique keys.
- Certificate: 44 rows / 44 unique keys.
- Ledger keys and certificate keys: exact 44/44 match.
- Main register status `RESOLVED_EXTERNAL_AGREEMENT`: 45 rows.
- One of those 45 resolved register rows — David Ankeye vs Sassuolo, 2024-05-12 (`2024-05-12|76208|313104`) — has no corresponding row in the external ledger or certificate. It is not counted as certified.
- Therefore 24 register keys sit outside the certificate: 23 not certified by the reviewed ledger plus this one register-only row.

### Main register status distribution

| Status | Rows |
|---|---:|
| `RESOLVED_EXTERNAL_AGREEMENT` | 45 |
| `EXTERNAL_REFERENCE_AVAILABLE_NOT_CERTIFIED` | 15 |
| `PROVISIONAL_EXTERNAL_SUPPORTED` | 4 |
| `PROVISIONAL_ONE_MINUTE_CONVENTION` | 1 |
| `PROVISIONAL_PROVIDER_CONFLICT` | 1 |
| `PROVISIONAL_CLOCK_CONVENTION` | 1 |
| `UNRESOLVED_MULTI_PROVIDER_CONFLICT` | 1 |
| **Total** | **68** |

## Minute conventions

`soccerdata_minutes_reconstructed` is an elapsed-clock reconstruction, not an authoritative credited-minute source. Late substitutions, added time, dismissals and full-match conventions can produce legitimate differences between providers.

The 44-row certificate contains:
- 43 numeric external minute references;
- 1 bounded interval, `2-3`, for Caleb Ekuban vs Salernitana (2024-01-21).

The interval remains a range and is not coerced into a scalar for the rebuilt KPE history.

## 24-key independent review

The new review file records all 24 keys outside the certificate. Current outcomes:
- 8 direct single-source minute-log matches found;
- 7 official chronology corroboration candidates;
- 2 explicit provider/source conflicts;
- 4 cases still awaiting a second source;
- 1 clock-convention case;
- 1 unresolved multi-provider case;
- 1 register-only resolved row without ledger evidence.

These are research dispositions, not new certifications. Every row remains `NOT_CERTIFIED` in the review file until the evidence threshold is met.

## Overlay and rebuild policy

The new workflow downloads the immutable KPE archive (run `50544970909`) and raw Bzzoiro capture (run `50518176111`). It produces a derived ZIP and an 858-row sidecar. It does not edit the source archive.

- 43 numeric certified values are applied only to the derived KPE view.
- The one interval case remains non-numeric and is not applied.
- Raw Bzzoiro minutes and raw participation statuses are preserved in separate columns.
- Uncertified cases continue to use original Bzzoiro values.
- The player history uses effective certified minutes; KTE overlap verification continues to compare raw Bzzoiro minutes against the historical KTE baseline.
- All certified rows retain `training_eligible=false`.

## Event-feed coverage

The Bzzoiro archive contains 38 shotmaps with 87 goal markers. The final-score ledger contains 90 goals. The 3-goal difference is a shotmap coverage gap, not evidence that the final scores are wrong. The new workflow emits a 38-match comparison CSV; official event-level reconciliation remains open.

## Safety boundary

- No KPE or KTE training is launched.
- No Neon writes.
- No odds/cotes or H2H.
- No deployment.
- No raw source archive overwrite.
- The 44 certified cases certify only external credited minutes for those exact player-match keys, not all 858 rows or any other statistical variable.
