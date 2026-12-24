# Serie A three-match official report cross-check

Date checked: 2026-12-24
Branch: `kte-training-engines-test`

## Purpose

Cross-check the three selected pilot fixtures against official Lega Serie A match reports. These reports are a separate reference source; they are **not WhoScored pages** and must not be passed to the WhoScored Playwright adapter.

No database writes, Neon writes, training, or deployment were performed.

## Results

| Season | Fixture | Official report | Average positions by half | Team barycentre by half |
|---|---|---|---|---|
| 2023/24 | Empoli 0-1 Hellas Verona, 19 Aug 2023 | [Official PDF](https://img.legaseriea.it/vimages/64e34981/2023-24_A_UNICO_UNI_1_EMPVER.pdf) | Present: page 10, own-possession view; page 11, opponent-possession view | Present: page 12, 1st and 2nd half |
| 2024/25 | Genoa 2-2 Inter, 17 Aug 2024 | [Official PDF](https://img.legaseriea.it/vimages/66f588b5/2024-25_A_UNICO_UNI_1_GENINT.pdf) | Present: page 9, 1T and 2T | Present: page 10, 1st and 2nd half |
| 2025/26 | Genoa 0-0 Lecce, 23 Aug 2025 | [Official PDF](https://img.legaseriea.it/vimages/68aa125d/2025-26_A_UNICO_UNI_1_GENLEC_ENG.pdf) and [official match page](https://www.legaseriea.it/serie-a/match/56290f4838d04f378d67df40b24a11db/genoa-vs-lecce) | Not found in the available 4-page English match-report extract | Not found in that extract |

### Confirmed details

- Empoli–Verona: the PDF contains separate 1T and 2T average-position diagrams. It also contains separate first-half and second-half team barycentre, average length and average width.
- Genoa–Inter: the PDF contains separate 1T and 2T average-position diagrams and separate first-half/second-half team barycentre, average length and average width.
- Genoa–Lecce: the available English report extract confirms the starting formations (4-2-3-1 for both teams), benches, match events and substitutions, but the inspected extract does not contain average-position or barycentre pages. This is **not proof that no longer or alternate-language report exists**.

## Interpretation and Kenny data policy

1. Average positions are observed positional summaries for a period, not an explicit tactical formation-change event.
2. Team barycentre/length/width are team-level shape indicators; they are not player action coordinates.
3. A formation label from the starting lineup must remain distinct from an in-match formation transition.
4. Do not infer a formation change merely because average player positions move between halves.
5. Store these PDFs as external validation/reference evidence with source URL, fixture identity, season, page number and extraction timestamp. Do not merge them into Bzzoiro raw payloads.
6. Do not certify full player-level coordinate coverage from these visual report pages. Their diagrams may require image/PDF extraction and a separate coordinate calibration/quality audit.
7. Keep the existing exclusions: no H2H, no odds, no friendlies, no Neon writes, no training.

## Next verification step

Find the complete official Genoa–Lecce match report (or official report pages in another language) and inspect whether it contains the same average-position and barycentre sections. Until then, mark 2025/26 as `NOT_FOUND_IN_INSPECTED_REPORT`, not `UNAVAILABLE_FROM_LEGA_SERIE_A`.

## Source pages inspected

- 2023/24 PDF: pages 2–3 (lineups/events), 10–12 (average positions and barycentre).
- 2024/25 PDF: pages 2–3 (lineups/events), 9–10 (average positions and barycentre).
- 2025/26 English PDF extract: pages 1–4 (lineups/events and team statistics); no average-position section found in this extract.
