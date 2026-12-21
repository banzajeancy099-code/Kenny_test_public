# OpenPlay source status — 2026-12-21

## Decision: BLOCKED / DO NOT INGEST

The OpenPlay Python package installs, but its configured data repository
(`nlbair/openplay`, release tag `data-v0.1.0`) is not publicly accessible.
The package therefore cannot retrieve `checksums.json` or the Parquet tables.

This is not a Kenny, GitHub Actions, or Bzzoiro problem. The package maintainer
confirmed in the public `openplay-py` issue tracker on 2026-11-23 that the
data repository was temporarily made private because of a dispute with a
third-party provider, and that they were working to restore public access.

Evidence:
- https://github.com/nlbair/openplay-py/issues/2
- https://github.com/nlbair/openplay-py/issues/2#issuecomment-7109543650
- https://github.com/nlbair/openplay-py/blob/main/src/openplay/_data.py

## Kenny policy

- Keep OpenPlay in `BLOCKED` / `UNVERIFIED` status.
- Do not attempt to bypass the private repository or obtain mirrors from
  unofficial sources.
- Do not ingest OpenPlay data into KPE or KTE.
- Do not certify OpenPlay or use it as a substitute for Bzzoiro.
- Do not write to Neon and do not start training.
- Re-test only after the maintainer restores access and clarifies the
  redistribution/licensing status of the underlying data.

## Scope of a future retest

If access is restored, first verify the release assets and SHA-256 checksums.
Then use:
- `player_match_stats("ita", "2324")` for players who appeared;
- `lineups("ita", "2324")` for all matchday squad members, including
  substitutes and unused substitutes.

Compare the Genoa subset against Bzzoiro using match identity and player
identity, and preserve each provider's minute convention. OpenPlay documents
"expanded minutes" that include stoppage time, so exact numeric equality must
not be assumed.

Current state: `COMPARISON_NOT_RUN`; zero OpenPlay rows imported; no training;
no database writes.
