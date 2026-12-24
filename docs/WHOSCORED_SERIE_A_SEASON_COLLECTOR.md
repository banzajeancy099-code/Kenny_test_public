# WhoScored Serie A season collector

This workflow uses the open-source `soccerdata` WhoScored adapter to discover
the selected Serie A season schedule and request raw event payloads.

## Authorization gate
The workflow requires an explicit operator confirmation that automated
collection and retention are authorized. The socceraction documentation warns
that scraping WhoScored violates its terms of service. Do not run without
permission from the data owner or another valid authorization. Do not bypass
CAPTCHAs, blocks, access controls, or rate limits. If blocked, stop.

## Scope
- One season per run: 2023/24, 2024/25, 2025/26, or 2026/27.
- Schedule and raw event payloads, when available.
- Recursive removal of H2H and odds/cote keys.
- Artifact output only: no Neon, database writes, training, or deployment.
- 2026/27 remains separate from historical seasons.

## Run
GitHub Actions -> WhoScored Serie A Season Collection (Permission-Gated).
Select one season. Set authorization to YES only if permission is confirmed.

## Limitations
Coverage depends on what WhoScored exposes and what the adapter can retrieve.
A successful run is not certification. Audit event counts, coordinates,
formation-change fields, timestamps, missing fixtures, and provenance before
using any output in Kenny. No proxy rotation or anti-block bypass is enabled.
