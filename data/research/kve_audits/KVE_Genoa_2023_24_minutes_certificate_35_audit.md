# KVE Formal Audit — Genoa 2023/24 — corrected reconciliation v2

- Audit ID: `KVE-GENOA-2023-24-MINUTES-044-V2`
- Date: 2026-12-23
- Repository: `banzajeancy099-code/Kenny_test_public`
- Branch: `kte-genoa-certified-minutes-overlay`
- Decision: **PASS_WITH_WARNINGS — NARROW MINUTES-ONLY SCOPE**
- Whole-dataset certification: **NOT GRANTED**
- Training authorization: **NOT GRANTED**

## Canonical artifacts

| Artifact | Path | Current interpretation |
|---|---|---|
| Main register | `data/research/genoa_2023_24_minutes_reconciliation_register_68.csv` | 68 unique keys |
| External ledger | `data/research/genoa_2023_24_external_review_batches_1_5.csv` | 44 unique externally reviewed keys |
| Certificate | `data/research/genoa_2023_24_minutes_certification_25.csv` | 44 unique certified keys; legacy filename |
| Remaining-key review | `data/research/genoa_2023_24_minutes_review_remaining_24.csv` | 24 keys outside the certificate; all NOT_CERTIFIED |
| Overlay audit | Produced by workflow artifact | SHA-256 values calculated from exact run inputs/outputs |

## Formal counts

| Control | Result |
|---|---:|
| Main register rows / unique keys | 68 / 68 |
| Ledger rows / unique keys | 44 / 44 |
| Certificate rows / unique keys | 44 / 44 |
| Certificate keys present in ledger | 44 / 44 |
| Ledger keys present in register | 44 / 44 |
| Numeric minute references in certificate | 43 |
| Interval-valued certificate references | 1 |
| Register rows marked resolved | 45 |
| Resolved register rows absent from ledger/certificate | 1 |
| Keys outside the certificate | 24 |

### Register status distribution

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

## Critical reconciliation defect

The master register contains 45 rows with `RESOLVED_EXTERNAL_AGREEMENT`, but the external evidence ledger and certificate contain 44 rows. The missing traceable case is:

- David Ankeye vs Sassuolo, 2024-05-12
- Key: `2024-05-12|76208|313104`
- Register external reference: 3 minutes
- Status in register: resolved
- Ledger/certificate: absent

This case is explicitly **not certified** until its source-level evidence is restored. This corrects the prior assumption that all 45 register-resolved rows were represented in the certificate.

## Certificate precision

The certificate has 43 numeric values and one `2-3` interval. The interval remains certified only as a bounded credited-minute range; it is not a numeric scalar. The derived KPE bridge therefore applies 43 numeric references and retains the original raw minute for the interval-valued row.

## 24-key review disposition

See `genoa_2023_24_minutes_review_remaining_24.csv`. The 24 rows are divided into:
- 8 single-source minute-log matches;
- 7 official event-chronology corroboration candidates;
- 2 provider/source conflicts;
- 4 pending second-source checks;
- 1 clock-convention review;
- 1 unresolved multi-provider conflict;
- 1 register-resolved case lacking a ledger row.

None of these 24 rows is promoted by this review. A direct minute log plus official event chronology can strengthen a case, but a second independent credited-minute source is still required before certificate promotion where the recorded provider values disagree.

## Fingerprint policy

The prior KVE report mixed Git blob SHAs with claims of current file integrity and contained stale counts (42/44/45). The rebuild workflow now computes SHA-256 for the exact bytes of the source archive, normalized source CSV, certificate, register, ledger, derived normalized CSV, overlay CSV and derived ZIP. Those fingerprints are in `genoa_2023_24_minutes_overlay_audit.json` inside the workflow artifact. They are not manually copied into this report because each run creates a new immutable output.

## External-minute overlay and KPE–KTE rebuild

The workflow:
1. Downloads the archived KPE artifact from run `50544970909` and raw Bzzoiro artifact from run `50518176111`.
2. Builds a derived 858-row overlay, never modifying either source archive.
3. Applies 43 numeric certified references; preserves the 1 interval case without coercion.
4. Rebuilds the 38-match, leakage-aware player and match bridge.
5. Recalculates seven preselected KTE candidate variables.
6. Reconstructs the 38-match Genoa collective history.
7. Verifies no same-match post-match predictors, no odds/H2H, no Neon writes, no training and no deployment.

The raw-minute overlap comparison is intentionally performed on the original Bzzoiro values to preserve comparability with the existing KTE baseline. Effective certified minutes are used for the revised KPE player histories. Both representations remain available.

## Event-feed validation

The 38-match Bzzoiro shotmap archive contains 87 goal markers against 90 goals in the final-score ledger. The difference is classified as an event-coverage gap. Shotmaps are not treated as a complete event feed and no score or goal event is fabricated. The 38-row coverage audit is emitted with the workflow artifact; official event reports must still be reconciled before event certification.

## Safety and decision

- All 44 existing certificate rows retain `training_eligible=false`.
- The 24 outside-certificate rows remain `NOT_CERTIFIED`.
- No raw Bzzoiro or SoccerData source values are overwritten.
- No KPE/KTE training, Neon write, migration, deployment or production certification is authorized.

**Final KVE decision:** PASS_WITH_WARNINGS for the 44-row external credited-minute certificate structure only. The whole 858-row Genoa dataset, the 68 discrepancy register, all statistical semantics, the H-3 cutoff and the complete event feed remain uncertified.


## External review of the 3-goal shotmap coverage gap

The 38-match Bzzoiro shotmap archive contains 87 goal markers against 90 goals in the final-score ledger. A fixture-level review identifies the entire three-goal difference in two matches:

- Genoa 0–1 AC Milan (2023-10-07): Pulisic scored at 87'; AC Milan's official match report confirms the goal, while the Bzzoiro shotmap has zero goal markers for the fixture.
- Atalanta 2–0 Genoa (2023-10-22): Lookman scored at 68' and Éderson in stoppage time; Atalanta's official report and ANSA confirm both goals, while the Bzzoiro shotmap has zero goal markers for the fixture.

The score and identities of the three goals are externally corroborated. The raw shotmap coverage remains incomplete; no synthetic shotmap records have been inserted. See `data/research/genoa_2023_24_shotmap_goal_gap_external_review.csv`. This does not complete the full 38-match event audit (substitutions, cards, VAR and all other events remain to be checked).


## Reproducible SHA-256 fingerprint snapshot

Generated by successful workflow run [51245052152](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51245052152), artifact `17626046682` (`kte-genoa-certified-minutes-kpe-kte-audit`). These hashes identify the exact bytes used in that run:

| Object | SHA-256 |
|---|---|
| Immutable KPE source archive | `96d11d8443ae99195992f2df486bc307f988fcaa361168092ffbbacabc1f5fbc` |
| Source normalized player-match CSV | `bdbc89bb80a300ba71a54c15894e4aaf4fc6e8c9e31a8661471d8ce4aac9a665` |
| 44-row certificate | `2980b14b55a5bb4eafdd72798a39e280eb42e849b353990cb4af0116c425733a` |
| 68-row register | `abb2a4b1b07d5b21085ada8daec527850fd689f6261b1e4fa577f68c31040de4` |
| 44-row external evidence ledger | `fc8fecb2a21092a529f4c37436e78a3f469700a3c0aa805b63d9cefe83624f24` |
| Derived normalized player-match CSV | `89db38824abc1ee1ba02837279f2bdf93097f7341096732b802903c8b4201d53` |
| 858-row external-minute overlay CSV | `8aba009a969043d35cd15fbfd83f09624b112b3cbbe916b2641ce3c3c9908483` |
| Derived KPE archive | `f87564d6127255aae30ae588807591349777f1ba79a2ca6819ab6692ce93bbe2` |
| 38-match shotmap goal-coverage CSV | `837cc8a778f5c96359e620713ccfcf00679c6543120433b17d9636caae455bf1` |

The raw source artifact itself is retained as GitHub Actions artifact `17322195784`; the original KPE source artifact is `17332731364`. Neither source artifact was modified by this run. The overlay is a derived artifact with its own hash.
