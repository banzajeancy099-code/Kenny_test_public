# Hellas Verona 2023/24 — official player appearance recovery

## Scope and certification boundary

Build a master register for all 38 Hellas Verona Serie A matches in 2023/24. Record starters, substitutes who entered, and bench-only players separately. Minutes are accepted only when stated in the final official Lega Serie A match report. A bench-only player is not an appearance. Missing from a match sheet does not mean absent from the club. Unknown minutes remain null; never infer zero or estimate minutes.

This work is a source-recovery and audit task only. It does not authorize KPE certification, KTE training, model deployment, or Neon writes.

## Verified progress carried forward from the prior extraction session

| Matchday | Match | Date | Status |
|---|---|---:|---|
| 1 | Empoli 0–1 Hellas Verona | 2023-08-19 | Complete — final Lega report and official minutes |
| 3 | Sassuolo 3–1 Hellas Verona | 2023-09-01 | Complete — final Lega report and official minutes |
| 5 | Milan 1–0 Hellas Verona | 2023-09-23 | Complete — final Lega report and official minutes |
| 11 | Hellas Verona 1–3 Monza | 2023-11-05 | Complete — final Lega report and official minutes |
| 22 | Hellas Verona 1–1 Frosinone | 2024-01-28 | Complete — final Lega report and official minutes |
| 29 | Hellas Verona 1–3 Milan | 2024-03-17 | Extracted; minutes/report must be rechecked before certification |
| 32 | Atalanta 2–2 Hellas Verona | 2024-04-15 | Complete — corrected final Lega report; discard earlier pre-match-sheet extract |
| 38 | Hellas Verona 2–2 Inter | 2024-05-26 | Partial — club report gives starters, entrants and bench; official minutes not yet verified |

The seven complete/extracted matchdays are 1, 3, 5, 11, 22, 29 and 32. Matchday 29 remains subject to an explicit final-report recheck. Matchday 38 is partial and must not be counted as a complete official-minutes sheet.

## Current GitHub repository state

The active working branch is `kte-training-engines-test`. At the time this file was added, the branch head was `873e5d11fcb81a4f3df827f9f8782a291197464d`. The appearance CSVs produced in the separate extraction session have not yet been committed to this repository; this document does not claim that they are present in GitHub.

## Remaining work

1. Recover the final official Lega Serie A report for every remaining matchday.
2. Verify matchday 29 against the final report, not a pre-match programme.
3. Recover official minutes for matchday 38; keep them null until the Lega source is found.
4. For each report, capture the 11 starters, substitutes who entered, bench-only players, exact official minutes, source URL and evidence status.
5. Merge all 38 match sheets into `HELLAS_VERONA_2023_24_38_MATCH_PLAYER_APPEARANCES.csv`.
6. Run duplicate, roster-identity, appearance/minutes consistency and source-provenance audits.
7. Keep the output exploratory until every matchday and every semantic field has passed review.

## Evidence rules

- Use final post-match Lega Serie A reports for official minutes.
- Do not use pre-match programmes as proof of actual appearances.
- Do not turn null minutes into zero.
- Do not count bench-only players as appearances.
- Do not infer club membership from absence on an individual match sheet.
- Preserve source URLs and an auditable status for every row.
- No odds, H2H, friendlies, Neon writes, certification or training.

## DNS fallback change — 2026-12-21

The collector now retries the Lega host after a standard resolver/network failure by querying Cloudflare DNS-over-HTTPS and, if needed, Google DNS-over-HTTPS for current A/AAAA records. The resolved addresses are used only for that request; no CDN address is hard-coded. The request URL remains the original `https://img.legaseriea.it/...` URL, so HTTPS hostname verification and certificate validation remain active. The fallback bypasses environment proxies for the Lega request to ensure the DoH-resolved destination is used.

This change is committed in the collector. It has **not yet been exercised by a new Actions run**: the latest observed recovery runs still target earlier commits. A manual `workflow_dispatch` run from branch `kte-training-engines-test` is required to test the new code. Until that run produces a source audit, no improvement in download coverage is claimed.


## Second recovery run — DNS-over-HTTPS also unavailable (2026-12-21)

Run `50752176642` executed commit `c0571f34e44f90c4e8e74b0c914ab67fbc914243` with the DoH fallback enabled. It produced the same coverage as the first run: 1/8 downloaded (the official Hellas Verona club report for MD38), 7/8 failed, and 30 matchdays remain absent from the manifest. Each Lega PDF failure now reports `DNS-over-HTTPS could not resolve img.legaseriea.it`. Thus the fallback did not establish DNS connectivity from this runner; this is not evidence that the official PDFs are missing or invalid.

Do not add CDN IP literals or substitute unofficial mirrors. A different official delivery route has been observed on current Lega match-centre pages: the official `Match Report Download` link can point to `images.legaseriea.it/raw/private/fl_attachment/...`. However, no verified 2023/24 Hellas Verona match-report links on that host have yet been identified, so this route is a lead, not a confirmed replacement. Any automated systematic retrieval should also be checked against Lega Serie A's applicable terms/permissions before proceeding.

Current status remains `NOT_CERTIFIED`; `training_started=false`; `neon_written=false`.

## Official image-host diagnostic probe — 2026-12-21

An official Lega Serie A match page exposes its current `Match Report Download` link on `images.legaseriea.it/raw/private/fl_attachment/prd/...`. A sample PDF was opened and verified as an official Lega report (Hellas Verona–Cremonese, 15/09/2025). This confirms the new host/path format exists, but does **not** establish that historical 2023/24 report links are available there.

Added `scripts/probe_lega_official_delivery.py` and a non-blocking diagnostic step in the recovery workflow. The probe requests one known official 2025/26 report solely to test runner DNS/HTTPS access to `images.legaseriea.it`; it records DNS, HTTP, PDF-signature, size and SHA-256 results in `artifacts/hellas_verona_2023_24/official_delivery_host_probe.json`. The sample report is explicitly diagnostic only and must never be included in 2023/24 training data.

The next run must establish whether the GitHub runner can reach this official host. If successful, the next task is to locate and verify historical 2023/24 match-page download links; no replacement historical URLs are assumed or fabricated.
