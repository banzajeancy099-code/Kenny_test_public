# Serie A schedule evidence register (2023-24 to 2025-26)

This register indexes documentary sources discovered for the 1,140 archived Serie A fixtures. It is a source index, not a certified match-level schedule dataset.

## Required distinctions
- `initial_scheduled_date` / `initial_kickoff_time`: first detailed official programming that identifies the individual fixture.
- Subsequent official rescheduling is optional supplementary history; missing change notices do not block certification.
- `actual_played_date` / `actual_kickoff_time`: what actually happened; never substitute this for the first schedule.

## Evidence rules
1. A publication-window calendar or generic matchday slot is not proof of a fixture-specific date/time.
2. Official Lega Serie A bulletins are primary evidence. A club-hosted copy of a Lega bulletin remains a copy of primary evidence; record the hosting location.
3. Club articles and contemporaneous media can corroborate an announcement, but do not silently upgrade them to a Lega primary source.
4. Every fixture must be matched by season, round, home and away. If exact first-programming evidence is missing, leave the initial date/time empty and mark unresolved.
5. The required certification fields are only (a) first fixture-specific official programming date/time and (b) actual observed kickoff time. Missing subsequent amendments do not block certification; retain them only when found.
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

### Revised certification rule (2026-12-24)
- A fixture is certifiable when both required facts are independently evidenced: first fixture-specific official scheduled date/time and actual observed kickoff time.
- A missing record of later rescheduling is not a failure and must not block certification.
- The first-programming fields must never be overwritten by a later schedule version.
- The archive's grouped kickoff time is a lead only, not by itself independent proof of the actual whistle. Prefer official club/league live match-centre commentary or another timestamped match record that explicitly records the start; preserve delay notes where available.

### Next batch preparation — 2023-24 rounds 20-34 (150 fixtures)
- CU 125 (2023-12-22) is verified as primary official first-programming evidence for rounds 20-27 (80 fixtures): https://img.legaseriea.it/vimages/6585a109/125%20-%20anticipi%20e%20posticipi%20Serie%20A%20TIM%2023-24%20%20%2820%5E-27%5E%29.pdf
- CU 174 (2024-02-23) is indexed for rounds 28-30 (30 fixtures): https://img.legaseriea.it/vimages/65d8e8cd/174%20-%20anticipi%20e%20posticipi%20Serie%20A%20TIM%2023-24%20%20(28%5E-30%5E).pdf
- CU 194 (2024-03-20) is verified for rounds 31-33 (30 fixtures): https://img.legaseriea.it/vimages/65fade57/194%20-%20anticipi%20e%20posticipi%20Serie%20A%20TIM%2023-24%20%20%2831%5E-33%5E%29.pdf
- CU 215 (2024-04-20) is verified for round 34 (10 fixtures): https://img.legaseriea.it/vimages/6623aca9/215%20-%20anticipi%20e%20posticipi%20Serie%20A%20TIM%2023-24%20%2834%5Eg%29.pdf
- Scope is exactly 150 fixtures. CU 215 first lists Inter-Torino for 27/04/2024 15:00; the later CU 220 change to 28/04/2024 12:30 is supplementary and does not replace first programming.
- Match-level extraction and actual-whistle evidence for these 150 fixtures are still pending; this source discovery alone is not a certified batch.
- No training, Neon write, or deployment is authorized.


### Batch 2 — 2023-24 rounds 20-34 (150 fixtures; extraction in progress)
- CU 125 (22/12/2023) was extracted directly from the official Lega PDF for rounds 20-27: 80/80 fixture rows, saved in `serie_a_schedule_validation/2023-24_rounds_20_27_first_official_programming.csv`.
- CU 194 (20/03/2024) was used as primary official evidence for rounds 31-33: 30/30 fixture rows, saved in `serie_a_schedule_validation/2023-24_rounds_28_34_first_official_programming.csv` (within the combined 70-row file).
- Rounds 28-30 (30 rows) have now been checked directly against the official Lega Serie A CU 174 PDF (published 23/02/2024); all 30 fixture-specific dates and times match the official bulletin. The official PDF extraction exposes all three rounds and their individual date/time/fixture entries.
- Round 34 (10 rows) is currently transcribed from contemporaneous complete schedule coverage; CU 215 is indexed as the first official bulletin and Inter-Torino is preserved at its first listed slot, 27/04/2024 15:00, before CU 220's later change. These 10 rows are not yet primary-document cross-checked.
- Combined fixture coverage: 150/150 first-programming rows entered. Primary-official match-level extraction directly checked: 140/150 (80 via CU 125, 30 via CU 174, 30 via CU 194). Secondary transcriptions still pending first-programming bulletin cross-check: 10/150 (round 34 / CU 215).
- Actual observed kickoff: 33/150 independently verified from Sky Sport live-commentary wall-clock entries explicitly labelled `calcio d'inizio!`; actual timestamps are recorded separately from the first scheduled slot. The remaining 117/150 actual-kickoff fields remain blank / NOT_YET_VERIFIED. Sky live timeline evidence is minute-resolution; it records the event time, not seconds. The latest pass added eight fixtures: Genoa-Lazio (18:32), Empoli-Napoli (17:58), Inter-Cagliari (20:47), Inter-Torino (12:32), Lazio-Verona (20:45), Atalanta-Empoli (18:00), Fiorentina-Sassuolo (20:46), and Genoa-Cagliari (20:45). Previously added evidence includes eight fixtures from rounds 20-27, two from rounds 31 and 33, and Bologna-Udinese (15:01) in round 34. Match-season/round alignment was checked before recording them.
- Missing subsequent date/time amendments do not block certification. The two required certification facts remain first detailed official programming and independently evidenced actual kickoff.
