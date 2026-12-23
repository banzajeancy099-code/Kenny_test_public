# Serie A schedule evidence register (2023-24 to 2025-26)

This register indexes documentary sources discovered for the 1,140 archived Serie A fixtures. It is a source index, not a certified match-level schedule dataset.

## Required distinctions
- `initial_scheduled_date` / `initial_kickoff_time`: first detailed official programming that identifies the individual fixture.
- Each subsequent official rescheduling must be retained as a separate version/event.
- `actual_played_date` / `actual_kickoff_time`: what actually happened; never substitute this for the first schedule.

## Evidence rules
1. A publication-window calendar or generic matchday slot is not proof of a fixture-specific date/time.
2. Official Lega Serie A bulletins are primary evidence. A club-hosted copy of a Lega bulletin remains a copy of primary evidence; record the hosting location.
3. Club articles and contemporaneous media can corroborate an announcement, but do not silently upgrade them to a Lega primary source.
4. Every fixture must be matched by season, round, home and away. If exact first-programming evidence is missing, leave the initial date/time empty and mark unresolved.
5. Preserve all amendments as separate events; do not overwrite the initial value.
6. All times must be normalized to Europe/Rome while preserving the printed source time.
7. Sources are included only where a usable URL was verified. A source that covers only a publication window or one club's fixtures is explicitly labelled as such and must not be expanded to the full matchday.

## Current status
- Archive kickoff-time file: 1,140 fixtures (380 per season), carrying forward repeated times within same-date archive groups.
- Official-first-programming certification: NOT CERTIFIED.
- No training, database write, or model deployment is authorized by this register.
- The CSV records source coverage and known scope only; it does not claim all rounds or all 1,140 first schedules are proven.

## Files
- `serie_a_schedule_evidence_sources_2023-2026.csv`: source inventory and coverage notes.
- `serie_a_archive_kickoff_times_2023-2026.csv`: archive-listed kickoff extraction; distinct from first official programming.
