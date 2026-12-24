# WhoScored free Playwright pilot

This is a separate, low-volume adapter based on the MIT-licensed
[WhoScored_auto_scraper](https://github.com/marinoalfonso/WhoScored_auto_scraper)
project. It avoids Apify and requires no paid API token.

## Scope
- Exactly three explicitly supplied WhoScored match-page URLs.
- One match from each target season: 2023/24, 2024/25, 2025/26.
- Extracts embedded matchCentreData, event timestamps/coordinates, and any
  formation objects/formationPositions present in the page payload.
- Removes fields whose keys contain H2H/head-to-head/odds/cote.
- Saves sanitized JSON artifacts only. No PostgreSQL, Neon, training, or deployment.

## Run
Use Actions -> WhoScored Free Playwright Three-Match Pilot -> Run workflow.
Paste exactly three official WhoScored match URLs, one per line, in season order.
Do not paste tokens or credentials.

## Important limitations
The upstream project's calendar downloader only visits the currently visible
calendar week; it is not a historical three-season downloader. This adapter
therefore requires exact historical match URLs rather than pretending that a
current-calendar run covers the requested fixtures.

WhoScored/Opta data terms may restrict scraping and redistribution. This is a
small technical feasibility test, not permission for bulk extraction. Stop if
the site blocks access or its terms do not permit the intended use.
