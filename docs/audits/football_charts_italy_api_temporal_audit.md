# Football Charts — Italy Serie A API and temporal audit

**Audit date:** 2026-12-16  
**Competition:** Italy, Serie A (`italy1`)  
**Seasons in scope:** 2023-24, 2024-25, 2025-26  
**Purpose:** source/schema assessment only; no training, database writes, deployment, or production certification.

## Executive result

**Status: NOT CERTIFIED for KTE historical predictors.**

The public API documentation confirms that paid `/leagues/italy1/results/?season=...` responses can include per-match team statistics in a `stats` object. The documented fields include xG where supplied, shots, passes, possession, corners, offsides, fouls, cards and saves. The object can be `null` when the provider has no statistics.

The documented match response exposes kickoff fields, including `kickoff_utc`, but the response example and schema description do not establish a per-match or per-feature first-publication timestamp such as `published_at`, `first_seen_at`, `observed_at` or a versioned historical snapshot. The documentation describes a daily refresh around 06:00 UTC. That is not evidence that a given statistic existed at least three hours before its match kickoff.

Consequently, no field from this source is approved as a pre-match KTE predictor on the evidence currently available.

## Verified source facts

- League code: `italy1`.
- Results endpoint: `GET /leagues/{league}/results/`; season is supplied as a query parameter.
- Paid-plan results may contain `stats` per match. The documented categories are team-level xG where available, shots, passes, possession, corners, offsides, fouls, cards and saves.
- Missing statistics are represented as `null`; missing values must remain null in Kenny.
- The public xG coverage page lists Italy Serie A's first xG season as 2022-23 and 1,663 matches with both teams' xG across the displayed historical coverage. This is an aggregate across seasons, not a per-season completeness report for all three target seasons.
- The public 2025-26 Serie A xG table reports all 380 league matches counted. The table appears only for seasons meeting the provider's stated 80% data threshold; this aggregate table is not a substitute for match-by-match API export validation.
- The previously completed CSV audit remains separate: its public results/goal-timing CSV contained 1,140 Italy Serie A rows (380 per target season), but did not contain the detailed stats fields or a publication timestamp.

## Temporal certification test

KTE requires each candidate feature to be demonstrably available no later than:

`kickoff_utc - 3 hours`

The public API documentation does not supply the required per-feature historical availability evidence. A current response timestamp or a daily refresh schedule cannot reconstruct when an individual historical statistic first became available. A post-match value must not be backdated to pre-match time.

**Result:** T-3h evidence unavailable; temporal certification blocked for every detailed-stat field.

## Data-access and scope limits

- This audit reviewed public documentation and published coverage pages. It did not use a paid API key or retrieve paid historical match-statistics payloads.
- Per-match statistics and the older historical seasons require a paid plan according to the provider's published access table.
- Exact per-season match-level completeness for 2023-24 and 2024-25 remains unverified. The aggregate xG count must not be distributed across seasons by assumption.
- No odds-related fields are part of this audit or approved for Kenny.
- No H2H, friendlies, cup matches, player-level fields or inferred statistics are included.
- No Neon/database writes, training, deployment or production changes were performed.

## Evidence links

- API documentation and access limits: https://www.football-charts.com/developers
- OpenAPI 3 specification: https://api.football-charts.com/api/v1/openapi.json
- Match statistics description: https://www.football-charts.com/match-statistics
- xG coverage by league and season: https://www.football-charts.com/xg-data
- Serie A 2025-26 xG table: https://www.football-charts.com/leagues/italy/serie-a/xg-table/2025-2026

## Next evidence required before reconsideration

1. Obtain an authorized match-level export for each target season, with the exact match identifier, competition stage, UTC kickoff, and raw per-team statistics.
2. Obtain provider-side immutable logs or archived snapshots proving first availability of each field for each match.
3. Verify every candidate feature's first-available timestamp is at least three hours before kickoff.
4. Reconcile the match list to exactly the league fixtures, excluding friendlies and keeping cups separate.
5. Report field-level coverage and null rates independently for each season; do not infer missing values.

Until those checks pass, retain the source as **reference-only / not certified** for KTE training.
