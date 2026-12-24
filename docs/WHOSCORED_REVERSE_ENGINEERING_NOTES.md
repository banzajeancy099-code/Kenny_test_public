# WhoScored reverse-engineering notes (safe schema audit)

## Findings from the public soccerdata adapter

The current upstream `soccerdata.WhoScored.read_events(output_fmt="raw")` returns a mapping of match IDs to event arrays. It does **not** return the complete `matchCentreData` object. Consequently, the former Kenny collector discarded the `home` and `away` objects that may contain lineup and formation structures.

The adapter itself reads the JavaScript variable:

```python
reader.get(
    "https://www.whoscored.com/Matches/{match_id}/Live",
    filepath,
    var="require.config.params['args'].matchCentreData",
)
```

The revised Kenny collector uses that same reader method and stores the full returned JSON object per fixture. This is schema inspection of the same public page data path, not a CAPTCHA or access-control bypass.

## Expected data map to inspect (not yet certified as present)

| Area | Candidate fields / structure | Kenny use |
|---|---|---|
| Match events | `events[]` | Event timeline |
| Event time | `period`, `minute`, `second`, `expandedMinute` | Chronology |
| Event identity | `type`, `outcomeType`, `teamId`, `playerId` | Event classification |
| Action coordinates | `x`, `y`, `endX`, `endY` | Passes, shots, duels, transitions |
| Event qualifiers | `qualifiers[]`, `satisfiedEventsTypes` | Contextual tags |
| Team/player maps | `home`, `away`, `playerIdNameDictionary` | Identity resolution |
| Formations | `home.formations[]`, `away.formations[]` (if returned) | Formation intervals |
| Formation positions | `formationPositions` (if returned) | Tactical shape coordinates |

These are inspection targets, not assumptions. The collector counts actual formation entries and event types from the payload and preserves the raw sanitized object so the audit can establish what is truly available.

## CAPTCHA and access-block policy

The reader is instantiated in headless mode through a Kenny subclass that overrides the upstream download loop with a single-attempt implementation. It uses the same Selenium page navigation, page validation, and JavaScript variable extraction, but raises immediately when a CAPTCHA/access-block marker is detected. No CAPTCHA solving, proxy rotation, stealth configuration, alternate identity, or rate-limit evasion is allowed. A blocked run is not interpreted as a season with zero matches.

## Data integrity controls

- Recursively remove keys matching H2H/head-to-head and odds/cote before writing.
- No Neon/database writes, training, or deployment.
- Save per-match JSON and a report with fixture attempts, saved fixtures, event count, coordinate/time coverage, home/away formation counts, formations with positions, and event-type counts.
- Force fresh schedule and match-page requests; cached match payloads are not accepted as fresh captures.
- Workflow is restricted to a three-match pilot (`--limit 3`).
- A partial capture remains `partial`; it is not certified.
- Missing fields remain missing; never replace them with zero.

## Current status

The initial 2023/24 attempt was blocked by a WhoScored CAPTCHA and returned zero fixtures/events. The revised single-attempt collector and three-match workflow limit have been committed but have **not yet been run**. No WhoScored match data has therefore been certified by this change.
