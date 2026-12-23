# Genoa 2023/24 — minutes discrepancy review, lot 7 (final 8)

## Scope and source integrity

- Competition: Serie A 2023/24; Genoa.
- Baseline comparison: 858 player-match rows, 790 exact minute matches, 68 minute discrepancies.
- The six prior review lots account for 60 distinct player/date discrepancy keys. This lot contains the eight remaining keys after exact player/date exclusion against those six lot CSVs.
- Original values are preserved: `soccerdata_minutes_reconstructed` is an elapsed-clock reconstruction, not a credited-minutes authority; `bzzoiro_minutes` remains the provider value. Neither column is overwritten.
- The CSV retains the original event/player identifiers, participation, starter/substitution fields, both raw minute values, external evidence, working value (where appropriate), confidence and source URLs.

## Eight reviewed cases

| Match date | Player | SoccerData | Bzzoiro | External evidence / working value | Status |
|---|---|---:|---:|---|---|
| 2024-04-15 | Mattia Bani | 90 | 89 | FBref 90; working 90 | Provisional: one-minute convention |
| 2024-05-05 | Christos Papadopoulos | 3 | 8 | ZeroZero 3; FBref 4; working 3 | Provisional: provider conflict |
| 2024-05-05 | Giorgio Cittadini | 4 | 9 | FBref 5; entered 86'; working 5 | Provisional: external support |
| 2024-05-12 | David Ankeye | 2 | 8 | StatMuse and FBref 3; entered 88'; working 3 | Resolved by external agreement |
| 2024-05-12 | Emil Bohinen | 5 | 11 | FBref 6; entered 85'; working 6 | Provisional: external support |
| 2024-05-19 | David Ankeye | 0 | 1 | StatMuse and FBref 1; working 1 | Provisional: final-minute clock label |
| 2024-05-19 | Morten Frendrup | 91 | 89 | FBref 89; replaced at 90'/91'; working 89 | Provisional: clock convention |
| 2024-05-24 | Daniele Sommariva | 4 | 8 | Lega Serie A 8; StatMuse 5; ZeroZero/Datasport 4 | Unresolved: do not select one value |

## Lot result

- 8/8 remaining discrepancy rows reviewed.
- 1 externally resolved by agreement (Ankeye vs Sassuolo).
- 6 provisional working values; they are not certified truth.
- 1 unresolved multi-provider conflict (Sommariva).
- This completes the *selection/review of the final eight*, not the certification of all 68 minute disagreements.
- No data merge, KPE/KTE training, Neon write, or production certification is authorized or performed.

## Evidence links

- Official Lega Serie A Milan–Genoa match sheet: https://img.legaseriea.it/vimages/6638ae7b/2023-24_A_UNICO_UNI_35_MILGEN.pdf
- Official Lega Serie A Genoa–Bologna match sheet: https://img.legaseriea.it/vimages/6651a8ba/2023-24_A_UNICO_UNI_38_GENBOL.pdf
- FBref Mattia Bani: https://fbref.com/en/players/0821331c/matchlogs/2023-2024/c11/summary/Mattia-Bani-Match-Logs
- FBref Giorgio Cittadini: https://fbref.com/en/players/e4ba67f2/matchlogs/2023-2024/Giorgio-Cittadini-Match-Logs
- FBref Emil Bohinen: https://fbref.com/en/players/c83c203f/matchlogs/2023-2024/summary/Emil-Bohinen-Match-Logs
- FBref Morten Frendrup: https://fbref.com/en/players/f4d60499/matchlogs/2023-2024/summary/Morten-Frendrup-Match-Logs
- FBref David Ankeye: https://fbref.com/en/players/8c4b95af/David-Akpan-Ankeye
- ZeroZero Christos Papadopoulos: https://www.zerozero.pt/jogador/christos-papadopoulos/1188995?epoca_id=153
- StatMuse Genoa–Sassuolo: https://www.statmuse.com/fc/match/5-12-2024-gen-vs-sas-87012
- StatMuse Ankeye match logs: https://www.statmuse.com/fc/player/david-akpan-ankeye-41589/matches?seasonYear=2024
- StatMuse Genoa–Bologna: https://www.statmuse.com/fc/match/5-24-2024-gen-vs-bol-87029
- L'Équipe Roma–Genoa: https://www.lequipe.fr/Football/match-direct/championnat-d-italie/2023-2024/as-rome-genoa-live/596423
