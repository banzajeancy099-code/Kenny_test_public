# Bzzoiro player-metric semantics — Genoa 2023/24

Status: `PARTIALLY_RESOLVED_OFFICIAL_DOCS_AND_RAW_SCHEMA; PROVIDER_EVENT_RULES_PENDING`

This note records what can be established from the archived Bzzoiro v2 payloads and Bzzoiro's published football documentation. It is not a claim that every provider event-attribution rule has been disclosed. It does not authorize model training, Neon writes, deployment, or merging.

## Authoritative provider references

- Football API overview: https://sports.bzzoiro.com/docs/football/
- Events and per-match player statistics: https://sports.bzzoiro.com/docs/football/events/
- Teams, players and transfers: https://sports.bzzoiro.com/docs/football/teams-players/
- BSD Rating: https://sports.bzzoiro.com/docs/football/bsd-rating/

The provider documents the per-match source as `GET /api/v2/events/{event_id}/player-stats/` and the player match log as `GET /api/v2/players/{player_id}/stats/`. It states that the per-match endpoint has one row per matchday-squad player, including unused substitutes; unused substitutes have zero minutes and null rating. The published BSD Rating is null below 10 minutes.

## Resolved source mapping and handling

| KPE canonical field | Exact Bzzoiro raw field | KPE handling |
|---|---|---|
| `rating` | `rating` | Preserve provider rating unchanged. Do not overwrite with BSD Rating. |
| `bsd_rating` | `bsd_rating` | Preserve as a separate 3–10 provider positional rating. |
| BSD rating components | `bsd_rating_breakdown.{baseline,passing,attacking,duels,defending,goalkeeping,possession,discipline,team}` | Flatten only for audit/benchmarking; never recompute or mix with the raw rating. |
| `xg` | `expected_goals` | Player-level expected goals. Preserve decimals and nulls. |
| `xa` | `expected_assists` | Player-level expected assists. Preserve decimals and nulls. |
| `xgot` | `expected_goals_on_target` | Separate metric; do not substitute for xG. |
| `passes_total` | `total_pass` | Source pass count. |
| `passes_completed` | `accurate_pass` | Source accurate-pass count; must not exceed total passes. |
| `tackles` | `total_tackle` | Preserve source total-tackle counter. |
| `tackles_won` | `won_tackle` | Preserve separately; must not exceed total tackles. |
| `duels_won/lost` | `duel_won` / `duel_lost` | Preserve ground/general duel counters separately. |
| `aerial_duels_won/lost` | `aerial_won` / `aerial_lost` | Preserve aerial duel counters separately. |
| `interceptions` | `interception` | Direct source copy. |
| `blocked_scoring_attempt` | `blocked_scoring_attempt` | Keep separate. |
| `outfielder_blocks` | `outfielder_block` | Keep separate; do not add to blocked scoring attempts. |
| `ball_recoveries` | `ball_recovery` | Direct source copy. |
| `possession_lost` | `possession_lost` | Keep separate from dispossessions. |
| `dispossessed` | `dispossessed` | Keep separate from total possession losses. |
| `errors_lead_to_goal` | `error_lead_to_a_goal` | Direct source copy. |
| `errors_lead_to_shot` | `error_lead_to_a_shot` | Separate from errors leading to goals. |

The provider's BSD Rating documentation says its rating uses separate positional models (goalkeeper, defender, midfielder, forward), is calibrated to the familiar 0–10 scale and exposes a category breakdown. The published categories place passes/key passes/assists/xA under passing; goals/shots/xG under attacking; ground/aerial duels under duels; tackles/interceptions/clearances/blocks/recoveries/errors under defending; possession lost under possession. This explains the provider's *rating taxonomy*, not the undisclosed event-level attribution rules or weights.

## xG source separation

Three concepts must not be collapsed:

1. Player-stat `expected_goals` — retained as `xg`.
2. Shotmap `xg` — summed only within its own shotmap provenance and split by `xg_estimated` into measured/estimated buckets.
3. `expected_goals_on_target` / shotmap `xgot` — retained as a separate on-target metric.

No equality check or replacement is allowed between player-stat xG and shotmap xG. They are separate source products and can differ.

## Nulls, zeros and denominator rules

- In this 858-row archive, the listed count fields are present as explicit integer values, including explicit zeros. Those zeros are valid source observations for these fields.
- The archive has genuine nulls for rating, BSD rating, xG, xA and xGOT. Keep them null; never impute zero.
- An unused substitute (0 minutes) is a squad record, not a performance. Keep it in the quality archive and exclude it from KPE performance scoring.
- BSD Rating is documented as null below 10 minutes. Do not interpret this as a failed collection.
- Season aggregates must carry a per-metric observed-match denominator. Never average a metric across matches where that metric was not reported.
- Derived `duels_total = duel_won + duel_lost` and `aerial_duels_total = aerial_won + aerial_lost` must be explicitly labelled derived and created only when both operands are numeric.

## KPE modeling safeguards

- Keep `rating` and `bsd_rating` as external benchmark/target columns, not predictors in a model that is meant to independently evaluate player performance. Otherwise the evaluation can become circular.
- Keep the BSD breakdown as audit/benchmark data, not as raw performance evidence: it is itself calculated from many of the same statistics.
- Never combine blocks, dispossessions and possession losses into one counter.
- Do not infer dribbles from `total_contest` or `won_contest`; no direct player-level dribbles field was found in this capture.
- Do not infer tactical roles from broad lineup codes G/D/M/F.
- Keep decimal precision; no rounding or integer coercion for rating/xG/xA.
- No odds, H2H, friendlies, future information, or post-match-derived features may enter the KPE training matrix.

## What remains unproven

The public documentation does not publish the complete event-attribution glossary or formulas for the raw counters (for example exactly what counts as a tackle attempt, a duel, a recovery, a possession loss, a blocked scoring attempt, or an error). It also does not disclose the raw `rating` provider's full formula, nor the xG/xA model version and calibration for this historical season. Those points require written provider confirmation or a sufficiently detailed official data dictionary. Field names, plausible values and the BSD Rating category descriptions are not substitutes for that evidence.

Therefore the structural and internal-consistency audit can pass, but the dataset remains quarantined from training until the remaining provider definitions and historical model provenance are documented and reviewed.
