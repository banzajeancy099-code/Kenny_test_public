# Hellas Verona 2023/24 — official player appearance recovery

## Scope and certification boundary

Build a master register for all 38 Hellas Verona Serie A matches in 2023/24. Record starters, substitutes who entered, and bench-only players separately. Minutes are accepted only when stated in the final official Lega Serie A match report. A bench-only player is not an appearance. Missing from a match sheet does not mean absent from the club. Unknown minutes remain null; never infer zero or estimate minutes.

This work is a source-recovery and audit task only. It does not authorize KPE certification, KTE training, model deployment, or Neon writes.

## Verified progress carried forward from the prior extraction session

| Matchday | Match | Date | Status |
|---|---|---:|---|
| 1 | Empoli 0–1 Hellas Verona | 2023-08-19 | Complete — final Lega report checked; 11 starters, 5 entrants, 7 unused substitutes, exact MIN values |
| 3 | Sassuolo 3–1 Hellas Verona | 2023-09-01 | Complete — final Lega report checked; 11 starters, 5 entrants, 6 unused substitutes, exact MIN values |
| 5 | Milan 1–0 Hellas Verona | 2023-09-23 | Recheck required — previous extraction not currently source-audited in GitHub |
| 11 | Hellas Verona 1–3 Monza | 2023-11-05 | Recheck required — previous extraction not currently source-audited in GitHub |
| 22 | Hellas Verona 1–1 Frosinone | 2024-01-28 | Recheck required — previous extraction not currently source-audited in GitHub |
| 29 | Hellas Verona 1–3 Milan | 2024-03-17 | Recheck required — final report link needs revalidation before the previous extraction is reused |
| 32 | Atalanta 2–2 Hellas Verona | 2024-04-15 | Recheck required — corrected final report identified; player rows/minutes not re-audited in GitHub |
| 38 | Hellas Verona 2–2 Inter | 2024-05-26 | Partial — club report gives starters, entrants and bench; official minutes not yet verified |

MD1, MD3, MD7 and MD12 now have GitHub CSVs with player rows and minutes checked directly against final official Lega reports in this recovery pass. The previously extracted MD5, MD11, MD22, MD29 and MD32 sheets remain historical work products that need a fresh row-by-row source audit before they can be reused. MD38 is partial.

## Current GitHub repository state

The active working branch is `kte-training-engines-test`. At the time this file was added, the branch head was `873e5d11fcb81a4f3df827f9f8782a291197464d`. The current verified appearance CSVs are MD1, MD3, MD7 and MD12, plus a four-matchday consolidation file containing 92 player/bench rows. The other earlier local extracts are not treated as GitHub-verified files until re-audited.

## MD1 source audit — 2026-12-21

The final official Lega report for Empoli 0–1 Hellas Verona (2023-08-19) was opened and checked on page 5. The player-statistics table explicitly defines MIN as minutes played and lists exact minutes for all 16 Verona appearances. The lineup and bench on page 2, plus the substitution chronology on page 3, reconcile to 11 starters, five entrants and seven unused substitutes. The resulting 23-row CSV is `HELLAS_VERONA_2023_24_MATCH01_OFFICIAL_PLAYER_APPEARANCES.csv`. Source: https://img.legaseriea.it/vimages/64e34981/2023-24_A_UNICO_UNI_1_EMPVER.pdf. The consolidated file is now `HELLAS_VERONA_2023_24_3_MATCHDAYS_PLAYER_APPEARANCES.csv` (70 rows, including the header).

## MD3 source audit — 2026-12-21

The final official Lega report for Sassuolo 3–1 Hellas Verona (2023-09-01) was opened and checked on page 5. The player-statistics table explicitly defines `M` as minutes played and lists exact minutes for all 16 Verona appearances. The lineup and bench on page 2, plus the substitution chronology on page 3, reconcile to 11 starters, five entrants and six unused substitutes. The resulting 22-row CSV is `HELLAS_VERONA_2023_24_MATCH03_OFFICIAL_PLAYER_APPEARANCES.csv`. Source: https://img.legaseriea.it/vimages/64f2f9a8/2023-24_A_UNICO_UNI_3_SASVER_ENG.pdf. The consolidated file is now `HELLAS_VERONA_2023_24_4_MATCHDAYS_PLAYER_APPEARANCES.csv` (92 rows, including the header).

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

## Historical final-report discoveries — 2026-12-21

Five additional official Lega final match reports for Hellas Verona 2023/24 were located and inspected. Their PDFs contain final scores, lineups/substitutes, match event timelines and official player-statistics tables with the `MIN` (minutes played) field:

| MD | Fixture | Date | Official final report |
|---:|---|---|---|
| 13 | Hellas Verona 2–2 Lecce | 2023-11-27 | https://img.legaseriea.it/vimages/6565a339/2023-24_A_UNICO_UNI_13_VERLEC.pdf |
| 19 | Inter 2–1 Hellas Verona | 2024-01-06 | https://img.legaseriea.it/vimages/659a5b7a/2023-24_A_UNICO_UNI_19_INTVER.pdf |
| 26 | Bologna 2–0 Hellas Verona | 2024-02-23 | https://img.legaseriea.it/vimages/65d9a5f1/2023-24_A_UNICO_UNI_26_BOLVER.pdf |
| 30 | Cagliari 1–1 Hellas Verona | 2024-04-01 | https://img.legaseriea.it/vimages/660bb94f/2023-24_A_UNICO_UNI_30_CAGVER.pdf |
| 35 | Hellas Verona 2–1 Fiorentina | 2024-05-05 | https://img.legaseriea.it/vimages/6638ae01/2023-24_A_UNICO_UNI_35_VERFIO.pdf |

Evidence was inspected in the official PDFs: MD13 shows lineups, substitutions and the player MIN table; MD19 shows final lineups and substitution chronology; MD26 and MD30 explicitly label the player-statistics MIN column as minutes played; MD35 exposes individual player MIN values. The exact URLs and evidence status are registered separately in `data/training/2023-24/hellas_verona_2023_24/official_report_candidate_registry.csv`.

Important exclusions: the indexed MD2, MD6 and MD7 PDFs encountered during this search are pre-match programmes (they contain pre-match squad/season information and were created before kickoff), not final match reports. They are not accepted as proof of actual appearances or minutes.

These five discoveries are **source identification only**. They have not been downloaded by the GitHub runner, parsed into appearance CSVs, or independently reconciled against the existing local extractions. The old `img.legaseriea.it` host remains unreachable from the runner; the successful probe of `images.legaseriea.it` used only a 2025/26 diagnostic report and does not provide a verified historical 2023/24 replacement URL. The main manifest therefore records the older extracts as requiring recheck; it does not claim that they are ready for reuse.

The candidate registry is a research ledger, not training data. Certification remains `NOT_CERTIFIED`; no training or Neon writes are authorized.


## Additional verified final reports — 2026-12-21

Two more official Lega Serie A final reports were located and inspected:

| MD | Fixture | Date | Official final report |
|---:|---|---|---|
| 21 | Roma 2–1 Hellas Verona | 2024-01-20 | https://img.legaseriea.it/vimages/65acf378/2023-24_A_UNICO_UNI_21_ROMVER.pdf |
| 27 | Hellas Verona 1–0 Sassuolo | 2024-03-03 | https://img.legaseriea.it/vimages/65e59bed/2023-24_A_UNICO_UNI_27_VERSAS_ENG.pdf |

Both PDFs were opened and checked as final reports: final score and match date are present, followed by starting lineups, bench lists, substitution chronology and player-statistics tables. MD21's player-statistics legend explicitly defines MIN as minutes played; MD27's official player table contains exact minute values for Verona players. These records have been appended to the candidate registry.

The candidate registry now contains seven newly identified final reports (MD13, 19, 21, 26, 27, 30 and 35). Combined with the eight previously registered source records in the main manifest, **15 matchdays have source records identified**. This is not 15 downloaded or parsed match sheets: the seven candidate-registry additions remain source-identification evidence only. The main manifest records older extracts as requiring recheck because the GitHub runner's access to the legacy PDF host is still unresolved. No master 38-match CSV has been produced in GitHub; no certification, training or Neon write has occurred.


## Further verified final report — 2026-12-21

The official final report for MD16, Fiorentina 1–0 Hellas Verona (2023-12-17), was opened and inspected:
https://img.legaseriea.it/vimages/65800c86/2023-24_A_UNICO_UNI_16_FIOVER.pdf

The PDF shows the final score, official starting lineups and bench, substitutions, and the player-statistics table with individual MIN (minutes played) values. It was printed on 2023-12-18. The source is registered in the candidate registry.

The candidate registry now contains eight additional identified final reports (MD13, 16, 19, 21, 26, 27, 30 and 35). Combined with the eight earlier manifest records, **16 matchdays have source records identified**. This remains a source-discovery count, not a download, extraction or certification count. The candidate reports have not been parsed into the master appearance CSV, and the main manifest remains unchanged while the legacy PDF-host DNS issue is unresolved.

During the same search, an indexed MD37 document was found to be a 13-page pre-match programme rather than a final match report, and was excluded. The indexed MD18 document returned was an Udinese–Bologna pre-match programme, not the Verona match report, and was also excluded.


## Secondary club-report evidence and rejected programme leads — 2026-12-21

The search did not establish any additional historical 2023/24 Lega final-report PDF beyond the eight reports already in the candidate registry. Several indexed files were checked and rejected because they are pre-match programmes:
- MD20 Verona–Empoli: PDF dated/created 11/01/2024 for the fixture on 13/01/2024; its 13-page content is a squad/season preview, not a final report.
- MD37 Salernitana–Verona: PDF created 17/05/2024 for the fixture on 20/05/2024; it is a 13-page preview with season squads and prior results, not a final report.
- MD6 Verona–Atalanta: PDF created 25/09/2023 before the 27/09/2023 fixture; it is a squad preview, not a final report.

A separate official Hellas Verona club match report was located for MD15, Hellas Verona 1–1 Lazio (09/12/2023):
https://www.hellasverona.it/en/news/2023-24-serie-a-tim-carattere-hellas-al-bentegodi-i-gialloblu-fermano-la-lazio-in-rimonta?cat=669

It records Verona's starting XI, five substitutions with entry times, and unused substitutes. This is useful secondary evidence for appearance status, but it is **not** a Lega final report and does not provide the official per-player MIN statistics table. It is therefore not added to the Lega final-report candidate registry and cannot replace the missing official minutes source. The club's MD33 and MD34 reports similarly provide lineups/substitution information, not the required Lega MIN table; they remain secondary corroboration only.

The official club fixture calendar confirms the matchday mapping used in this recovery, including MD14 Udinese–Verona, MD15 Verona–Lazio, MD17 Verona–Cagliari, MD18 Verona–Salernitana, MD20 Verona–Empoli, MD24 Monza–Verona, MD25 Verona–Juventus, MD28 Lecce–Verona, MD31 Verona–Genoa, MD33 Verona–Udinese, MD34 Lazio–Verona, MD36 Verona–Torino and MD37 Salernitana–Verona.

Registry count is unchanged: eight candidate Lega final reports (MD13, 16, 19, 21, 26, 27, 30, 35), plus eight earlier manifest sources (MD1, 3, 5, 11, 22, 29, 32, 38). Thus 16/38 matchdays have Lega source records identified; this does not mean all 16 have been downloaded and parsed. The master 38-match CSV is still not present in GitHub. Certification remains blocked; no KPE/KTE training or Neon writes have occurred.


## New verified final report — 2026-12-21 (MD23)

The official Lega Serie A final report for **MD23, Napoli 2–1 Hellas Verona (2024-02-04)** was located and inspected:
https://img.legaseriea.it/vimages/65c0a56d/2023-24_A_UNICO_UNI_23_NAPVER.pdf

The report was printed on 2024-02-05. It contains the final score, both starting lineups and benches, the match event/substitution chronology, and the player-statistics table. The Verona section lists individual `MIN` values, and the report legend explicitly defines `MIN` as minutes played (PDF extracted lines 331–358). The source has been appended to the candidate registry as `VERIFIED_FINAL_REPORT`.

The candidate registry now contains **nine** additional identified final reports (MD13, 16, 19, 21, 23, 26, 27, 30, 35). Combined with the ten manifest source records (MD1, 3, 5, 7, 11, 12, 22, 29, 32, 38), **21/38 matchdays have a Lega source record identified**. This is a source-identification count only: the nine candidate reports have not been downloaded by the GitHub runner or parsed into the master appearance CSV. Therefore **21 matchdays still lack an identified Lega final-report source**, and the 38-match master remains incomplete.

Search results for MD25, MD28, MD33 and MD36 were checked but the returned PDFs were programmes for other fixtures or pre-match material, not final Verona match reports. They were not accepted. The previously identified MD20 preview remains excluded. Secondary club reports remain corroboration only and cannot replace the official Lega MIN table.

No appearance rows were fabricated from fixture results or secondary sources. The main download manifest remains unchanged while the legacy PDF-host access issue is unresolved. Certification remains `NOT_CERTIFIED`; no KPE/KTE training and no Neon writes have occurred.


## Additional verified final report — 2026-12-21 (MD24)

The official Lega Serie A final report for **MD24, Monza 0–0 Hellas Verona (2024-02-11)** was located and inspected:
https://img.legaseriea.it/vimages/65c9e1dd/2023-24_A_UNICO_UNI_24_MONVER_ENG.pdf

The PDF is a post-match report created on 2024-02-12. It contains the final score and lineups (PDF lines 0–75), substitutions (157–182), and the player-statistics table. The legend explicitly defines `M` as minutes played, and the Verona player rows provide individual values (lines 264–277). This source has been appended to the candidate registry with `VERIFIED_FINAL_REPORT` status.

The candidate registry now contains **10** additional identified final reports (MD13, 16, 19, 21, 23, 24, 26, 27, 30, 35). Combined with the ten manifest source records (MD1, 3, 5, 7, 11, 12, 22, 29, 32, 38), **21/38 matchdays have a Lega source record identified**. This is source identification, not download or extraction: no new match sheet has been parsed into the master CSV. Twenty matchdays still lack an identified Lega final-report source.

A further targeted search was made for final reports for MD14, 17, 18, 25, 28, 31, 33, 34, 36 and 37. The indexed Lega PDFs returned for MD18, MD25, MD28, MD33 and MD37 in this search were round preview/programme documents for other fixtures or pre-match schedules, not the final Hellas Verona reports. No candidate was promoted on that basis. No player rows or minutes were inferred from these search results.

The legacy PDF host access issue remains unresolved for the GitHub runner, and the new master 38-match CSV is not yet produced. Certification remains `NOT_CERTIFIED`; no KPE/KTE training and no Neon writes have occurred.


## Additional verified final report — 2026-12-21 (MD36)

The official Serie A final match report for **MD36, Hellas Verona 1–2 Torino (2024-05-12)** was located on Torino FC's official website:
https://www.torinofc.it/sites/default/files/tabellino/match-report/2023-24_A_UNICO_UNI_36_VERTOR.pdf

The document is explicitly labelled `MATCH REPORT`, `Giornata 36`, `SERIE A TIM 2023-2024`, and shows the final score (PDF extracted lines 32–40). It contains the Verona starting XI and bench (lines 41–154), substitution chronology (the event table), and an individual Verona player-statistics table with `MIN` values (lines 483–500 and following). The PDF was printed on 2024-05-12. This is a Lega Serie A report hosted by the participating club, not a secondary narrative recap; it is registered as `VERIFIED_FINAL_REPORT`.

The candidate registry now contains **11** additional identified final reports (MD13, 16, 19, 21, 23, 24, 26, 27, 30, 35, 36). Combined with the eight earlier manifest records (MD1, 3, 5, 11, 22, 29, 32, 38), **19/38 matchdays have a Lega final-report source identified**. Nineteen matchdays still lack an identified source. The candidate sources have not yet been downloaded by the GitHub runner or parsed into the 38-match master CSV.

The previous search for MD14, 17, 18, 25, 28, 31, 33, 34 and 37 did not identify a final Hellas Verona report; indexed previews and unrelated fixture documents remain excluded. No minutes were inferred. Certification remains `NOT_CERTIFIED`; no KPE/KTE training or Neon writes have occurred.


## Targeted search continuation — no further final reports promoted (2026-12-21)

A further search pass targeted the remaining unregistered Hellas Verona matchdays: MD14 Udinese–Verona, MD17 Verona–Cagliari, MD18 Verona–Salernitana, MD25 Verona–Juventus, MD28 Lecce–Verona, MD31 Verona–Genoa, MD33 Verona–Udinese, MD34 Lazio–Verona and MD37 Salernitana–Verona. Search variants included the exact fixture, score/date, matchday number, the `MATCH REPORT` label and likely official Lega PDF filename patterns. No additional 2023/24 final Lega match-report PDF was located in this pass. Results for current/future seasons, unrelated fixtures, historical matches from other seasons and preview/liveblog pages were excluded.

The official Hellas Verona schedule confirms the relevant matchday-to-fixture mapping, but a schedule is not evidence of player participation or minutes. Secondary sources found in this pass (including the club schedule, media liveblogs and historical match tables) were not promoted to the Lega final-report registry. In particular, matchday 17's secondary match summary lists a starting XI and substitutions, and MD18 media coverage includes a lineup and substitutions, but neither provides the required official Lega player MIN table. They cannot replace the final report under this dataset's source rules.

**Counts unchanged:** 11 additional candidate Lega final reports remain registered (MD13, 16, 19, 21, 23, 24, 26, 27, 30, 35, 36), plus the eight earlier manifest records (MD1, 3, 5, 11, 22, 29, 32, 38): 19/38 source records identified, 19/38 still without an identified Lega final report. The source records in the candidate registry are not downloaded or parsed match sheets. No new player rows or minutes were added. The master 38-match CSV is still not complete; certification remains `NOT_CERTIFIED`, with no KPE/KTE training and no Neon writes.


## Additional cross-club archive search — 2026-12-21

A further search pass targeted the exact 2023/24 fixtures on participating-club domains and Italian match-report archives. It produced useful secondary corroboration, but **no new Lega final PDF with the individual MIN table**:

- MD14 Udinese–Verona (2023-12-03): a matchday recap with lineups and substitutions was found, but it is a media article, not the Lega final report: https://www.lazionews.eu/tabellini/udinese-verona-serie-a-2023-2024/.
- MD15 Verona–Lazio (2023-12-09): Lazio's official club tabellino confirms the starting XIs, substitutions and unused substitutes, but contains no individual MIN table: https://www.sslazio.it/en/news/match-report/serie-a-tim-or-hellas-verona-lazio-le-formazioni-ufficiali.
- MD18 Verona–Salernitana (2023-12-30): a live match page provides lineup/substitution information, but is not a final Lega report: https://www.datasport.it/calcio/serie-a2023-2024/partita/18/verona_salernitana.html.
- MD25 Verona–Juventus (2024-02-17): Juventus's official club tabellino confirms the final score, both teams' lineups and substitutions, but does not provide the Lega player MIN statistics table: https://www.juventus.com/it/news/articoli/hellas-verona-juventus-il-tabellino.
- MD28 Lecce–Verona (2024-03-10), MD31 Verona–Genoa (2024-04-07), MD33 Verona–Udinese (2024-04-20), MD34 Lazio–Verona (2024-04-27) and MD37 Salernitana–Verona (2024-05-20): results found in this pass were press/liveblog/tabellino sources, not the required final Lega PDF. They may be used only as secondary cross-checks if a separate secondary-evidence ledger is created; they are not promoted to the Lega registry.

The legacy Lega match-centre URL pattern was also tested directly for the still-missing fixtures, but the web retrieval layer returned access errors. This is an access limitation, not proof that the reports do not exist. No URL was fabricated from a guessed PDF identifier.

**Registry unchanged:** 11 candidate Lega final reports (MD13, 16, 19, 21, 23, 24, 26, 27, 30, 35, 36) plus eight earlier manifest records (MD1, 3, 5, 11, 22, 29, 32, 38) = 19/38 matchdays with a Lega source record identified. The newly found club/media pages are secondary and do not change that count. No new appearance rows or minutes were added. The master 38-match CSV remains incomplete; certification remains NOT_CERTIFIED; no KPE/KTE training or Neon writes occurred.


## Separate secondary-evidence ledger — 2026-12-21

Created `data/training/2023-24/hellas_verona_2023_24/secondary_match_evidence_registry.csv` to preserve official club tabellini/match reports without misclassifying them as Lega final reports. Four sources are currently registered:

- MD15 Verona–Lazio: Hellas Verona official match report; starting XI, substitutions with entry times and unused substitutes.
- MD25 Verona–Juventus: Juventus official tabellino; final score, Verona starting XI, substitution entry times and unused substitutes.
- MD33 Verona–Udinese: Hellas Verona official match report; final score, lineups and match events.
- MD34 Lazio–Verona: Hellas Verona official match report; final score, lineups, substitutions and unused substitutes.

These sources are suitable for secondary appearance-status corroboration where their actual match-sheet detail is present. They do **not** provide the required Lega individual MIN table and therefore cannot supply certified exact minutes. The registry explicitly labels the sources as secondary and disallows treating missing minute values as zero.

A further web search reconfirmed the official Juventus MD25 tabellino, which lists the Verona XI and entry times for substitutions (e.g. Lazovic/Vinagre, Noslin/Swiderski, Dani Silva/Henry and Tchatchoua/Coppola), but does not list per-player played minutes. The indexed Lega MD22 PDF also contains a *pre-match recent-form page* listing earlier results for MD17 and MD18; it is not a post-match appearance report and was not used as player evidence.

**Counts remain distinct:** 19/38 matchdays have a Lega final-report source identified (8 earlier manifest records + 11 candidate-registry records). Four matchdays now also have separately registered official-club secondary sources (MD15, 25, 33, 34); this does not increase the Lega count and does not certify any match sheet. The master 38-match CSV remains incomplete. No KPE/KTE training, certification or Neon writes occurred.

## Extracted secondary player-appearance evidence

A separate file, `data/training/2023-24/hellas_verona_2023_24/secondary_player_appearance_evidence.csv`, now records player-level evidence extracted from the official club reports/tabellini for matchdays 15, 25, 33 and 34.

- 97 rows total: 44 starters, 20 substitutes who entered, and 33 unused substitutes.
- Substitution entry times are retained as published by the source.
- The `minutes` field is intentionally blank for every row: these secondary sources do not provide a verified official individual MIN table. Do not derive exact minutes from entry times.
- This is secondary appearance evidence only; it does not increase the count of identified Lega final reports.
- The evidence is not yet merged into the certified master dataset. No training, certification, or Neon writes were performed.

The registry `data/training/2023-24/hellas_verona_2023_24/secondary_match_evidence_registry.csv` now marks the four matchdays as `SECONDARY_EXTRACTED`.

## Pre-match documents explicitly excluded

The following Lega Serie A PDFs were found during the missing-matchday search but are **pre-match matchday programmes**, not final match reports. They are tracked separately in `data/training/2023-24/hellas_verona_2023_24/excluded_pre_match_report_candidates.csv` and must not be used as player-appearance or match-minute evidence:

- MD2 Hellas Verona–Roma: printed 2023-08-24, before the 2023-08-26 kickoff.
- MD6 Hellas Verona–Atalanta: created 2023-09-25, before the 2023-09-27 kickoff.

Their squad lists and season-to-date minutes describe the state before each match. They do not establish who started, entered, remained unused, or how many minutes each player played in the match under audit. The identified Lega final-report count at that point was 19/38; MD7 and MD12 have since been added, bringing it to 21/38.


## Seven-matchday consolidation and structural audit — 2026-12-21

Temporary reconstructed CSVs for MD1, MD3, MD5, MD11, MD22, MD29 and MD32 were removed because their player rows/minutes had not been freshly checked against the source documents in this GitHub pass. A structural-only audit is not evidence that the values are correct. Their manifest entries now carry `RECHECK_REQUIRED`; do not reuse those rows until they are re-extracted or compared line by line with the final reports.


## Verified GitHub extraction — MD7 and MD12 (2026-12-21)

Two final Lega reports were inspected and normalized into GitHub CSVs:

- MD7 Torino 0–0 Hellas Verona (2023-10-02): official Lega `MATCH REPORT` hosted by Torino FC. It includes Verona's XI, bench, substitution chronology and player `MIN` table. Source: `https://www.torinofc.it/sites/default/files/tabellino/match-report/2023-24_A_UNICO_UNI_7_TORVER.pdf`.
- MD12 Genoa 1–0 Hellas Verona (2023-11-10): official final Lega report. It includes Verona's XI, bench, substitution chronology and individual `MIN` table; the legend defines `MIN` as minutes played. Source: `https://img.legaseriea.it/vimages/654f4cd5/2023-24_A_UNICO_UNI_12_GENVER.pdf`.

Committed files: `HELLAS_VERONA_2023_24_MATCH07_OFFICIAL_PLAYER_APPEARANCES.csv` and `HELLAS_VERONA_2023_24_MATCH12_OFFICIAL_PLAYER_APPEARANCES.csv`. The combined file `HELLAS_VERONA_2023_24_2_MATCHDAYS_PLAYER_APPEARANCES.csv` contains 47 player rows. Structural audit: MD7 = 11 starters, 5 entrants, 8 unused substitutes; MD12 = 11 starters, 5 entrants, 7 unused substitutes; no duplicate player rows; all 16 appearances per match have a non-empty official minute value; unused substitutes have blank minutes. These two matchdays have source-backed player/minute extraction, but the full season is not certified.

## Secondary report leads — MD8 and MD10 (2026-12-21)

Added two official club tabellini to the secondary evidence registry:
- MD8 Frosinone 2–1 Hellas Verona: Frosinone official tabellino lists Verona's XI, substitutions with entry times and unused substitutes: `https://www.frosinonecalcio.com/frosinone-verona-2-1-il-tabellino/`.
- MD10 Juventus 1–0 Hellas Verona: Juventus official tabellino lists Verona's XI, substitutions with entry times and unused substitutes: `https://www.juventus.com/it/news/articoli/juventus-hellas-verona-il-tabellino`.

Neither source contains the required official individual Lega `MIN` table. They are secondary appearance-status corroboration only; do not derive exact minutes from substitution entry times.

## Current corrected counts and boundary

The main manifest now has ten matchdays with a source record (MD1, 3, 5, 7, 11, 12, 22, 29, 32, 38); only MD7 and MD12 currently have newly committed, freshly source-audited player/minute CSVs. The candidate registry has eleven additional final reports (MD13, 16, 19, 21, 23, 24, 26, 27, 30, 35, 36), giving 21/38 matchdays with an identified Lega source. Eight secondary sources are registered (MD8, 9, 10, 14, 15, 25, 33, 34); these do not increase the official-minute count. MD2 and MD6 remain excluded pre-match programmes. No complete 38-match master, certification, KPE/KTE training or Neon writes exist.


## Further official club evidence — MD9 and MD14 (2026-12-21)

Two more opponent-club sources were added to the secondary registry:

- MD9 Verona 1–3 Napoli (2023-10-21): SSC Napoli's official report confirms Verona's XI and substitutions with entry times. The page does not fully list Verona's unused bench, and has no individual MIN table: `https://sscnapoli.it/en/verona-napoli-1-3-gol-di-politano-e-doppietta-di-kvara-successo-azzurro-al-bentegodi/`.
- MD14 Udinese 3–3 Hellas Verona (2023-12-03): Udinese's official post-match report lists Verona's XI, substitutions and unused substitutes, but no individual MIN table: `https://www.udinese.it/news/squadra/udinese-hellas-verona-3-3`.

Both are secondary appearance corroboration only. They do not qualify as Lega final reports and cannot supply exact official minutes.
