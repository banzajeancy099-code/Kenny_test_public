# Bzzoiro three-match historical endpoint probe

**Run:** [51668134354](https://github.com/banzajeancy099-code/Kenny_test_public/actions/runs/51668134354)  
**Artifact:** `bzzoiro-three-match-endpoint-probe` (10 files; expires 2027-01-07)  
**Branch:** `kte-training-engines-test`  
**Result:** 9/9 endpoint requests returned HTTP 200. Read-only: no Neon writes, no training, no H2H or odds requested.

## Match results

| Season | Match | /stats/ | /lineups/ | /incidents/ |
|---|---|---|---|---|
| 2023/24 | Empoli 0–1 Hellas Verona (312750) | 200 | 200 | 200 |
| 2024/25 | Genoa 2–2 Inter (307270) | 200 | 200 | 200 |
| 2025/26 | Genoa 0–0 Lecce (1071) | 200 | 200 | 200 |

### 1. Average positions and split-half statistics

All three `/stats/` responses contain:
- `average_positions.home` and `average_positions.away` as separate player lists.
- `stats.home` and `stats.away` full-match team metrics.
- `stats.first_half.home/away` and `stats.second_half.home/away` team metrics.

Average-position player counts:
- 2023/24: 16 home, 16 away.
- 2024/25: 15 home, 16 away.
- 2025/26: 16 home, 16 away.

**Important distinction:** the payload does not provide separate first-half and second-half average-position arrays. The half split applies to team statistics, not the average-position coordinates. Therefore we can compare team metrics by half, but cannot claim player average positions changed between halves from this endpoint response.

### 2. Additional lineup information

All three `/lineups/` responses are marked `lineup_status=confirmed`. Each side contains:
- exact starting formation;
- 11 starting players;
- substitutes list;
- player ID, name, position, jersey number and captain flag.

Confirmed starting formations:
- 2023/24: Empoli 4-2-3-1; Hellas Verona 3-4-2-1.
- 2024/25: Genoa 3-5-2; Inter 3-5-2.
- 2025/26: Genoa 4-2-3-1; Lecce 4-3-3.

This is materially richer than a bare formation label: it gives the confirmed XI, bench and player role/jersey/captain metadata. However, there are no separate half-time lineups or time-indexed formation snapshots in these payloads. It does not prove in-match formation changes.

### 3. Substitution reconstruction

The three `/incidents/` responses contain 19, 26 and 19 incidents respectively, including **10 + 9 + 10 = 29 substitutions**.

Each substitution includes:
- minute;
- `is_home` to identify the team side;
- player entering and player leaving;
- both player IDs.

The records in these samples have `period_second=null` and `added_time=null`. So the substitutions can be reconstructed at minute-level with player identity and home/away attribution, but not to the exact second or stoppage-time offset.

### 4. Historical formation_change

No historical `formation_change` incident was returned in the three `/incidents/` payloads. The lineup route supplies only the confirmed starting setup. These results therefore do **not** establish a historical REST source for tactical formation-change events.

## Conclusion for Kenny

| Capability | Finding |
|---|---|
| Team statistics split by half | **Available** in all 3 tested matches |
| Average positions split by half | **Not available** in the tested payloads |
| Confirmed XI, bench, starting formation and player roles | **Available** in all 3 |
| Minute-level substitutions with player IDs | **Available** in all 3 |
| Exact-second substitution timing | **Not present** in these samples |
| Historical `formation_change` events | **Not found** |

**Recommended data treatment:** preserve `stats.first_half` and `stats.second_half` as separate team-stat snapshots; preserve average positions as full-match-only data; store lineup formations as pre-match/starting formation; reconstruct substitutions from incidents with minute, side and player IDs; do not infer formation changes from substitutions or coach preferred formations.

The artifact contains the sanitized raw JSON responses for all nine endpoint calls plus the generated summary. It is a probe of three fixtures, not a league-wide coverage guarantee.
