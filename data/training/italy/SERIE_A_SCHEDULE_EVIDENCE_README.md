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

## Match-level audit progress (updated 2026-12-24)

### Batch 1 — 2023-24 rounds 5-19
- Match rows audited against Lega Serie A Communicato Ufficiale n. 34, published 2023-09-06: 150.
- Fixture-specific first detailed date/time now found for all 150 matches: 146 from CU 34 (2023-09-06) and the four CU 34 postponed/TBD fixtures from CU 113 (2023-12-06).
- CU 113 explicitly partially rectifies CU 34 and supplies the complete round-19 schedule. It changes the date/time of six fixtures already listed in CU 34 and supplies the first detailed date/time for the other four.
- Match-level first-programming file: `serie_a_schedule_validation/2023-24_rounds_05_19_first_official_programming.csv` (150/150 rows now have fixture-specific first detailed date/time evidence).
- CU 113 (2023-12-06) partially rectifies CU 34 for round 19. It changes six previously programmed slots and provides first detailed date/time for the four fixtures that CU 34 had left postponed/TBD.
- The partial event log now contains 10 round-19 CU 113 records plus one separate Inter-Torino round-34 amendment from CU 220 (2024-04-23): `serie_a_schedule_validation/2023-24_official_schedule_change_events_partial.csv`.
- CU 71 (2023-10-09) is indexed as a competition-window amendment for rounds 19 and 21, not as a match-level date/time record.

### Certification limits
- This batch now has primary official first detailed date/time evidence for all 150 fixtures; it does not establish that every subsequent change across rounds 5-19 has been captured.
- For round 19, CU 113 is the last schedule version currently evidenced in this batch. Last official schedule before kickoff has not yet been reconstructed for all rounds 5-19.
- Actual observed kickoff has not been independently proven for this batch.
- No training, Neon write, or deployment is authorized.
