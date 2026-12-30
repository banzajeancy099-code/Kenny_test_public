# MEGA archive transfer adapter

## Current implementation

- `scripts/mega/build-kenny-archive.sh` builds an archive from a strict allowlist of committed Kenny data.
- Supported profiles:
  - `all-curated`: the curated KTE 2023/24 ZIP plus Genoa 2023/24 KPE audit, chronology and selected verified research files.
  - `kte-2023-24`: only `kte_2023_24_curated_no_h2h_no_odds.zip`.
  - `kpe-genoa-2023-24`: the Genoa semantic audit, chronology and selected match/appearance research files.
- The builder writes a `MANIFEST.txt` with the profile, repository commit, UTC creation time, included paths and source SHA-256 checksums.
- `scripts/mega/upload-archive.sh` uploads the resulting ZIP to MEGA under `/Kenny-Archives/YYYY/MM/DD/<run-id>-<attempt>/`.
- The adapter downloads the uploaded object back to ephemeral runner storage and compares SHA-256 before reporting success.
- The script logs the remote path, checksum and size, but never prints credentials.
- The script logs out and removes its local verification copy on exit.
- `.github/workflows/kenny-mega-archive-transfer.yml` supports manual profile selection. A trusted push affecting the allowlisted archive inputs builds and transfers the default `all-curated` bundle.

## Security and operating boundaries

- Required GitHub Actions secrets: `MEGA_EMAIL` and `MEGA_PASSWORD`.
- Never pass MEGA credentials, recovery keys, passkeys, cookies or session files to the Android app, D1, Git, workflow artifacts or task/browser page content.
- Only the explicitly allowlisted Kenny data files are packaged. No arbitrary website downloads or user-supplied paths are accepted by the builder.
- The KTE source archive is the curated 2023/24 archive explicitly named `no_h2h_no_odds`.
- The KPE bundle contains audit/chronology and selected research files; it does not claim to contain the complete 858 player-match Bzzoiro v2 raw dataset.
- The workflow runner is ephemeral. This adapter does not create a permanent 24/7 service and does not persist a MEGA login session between jobs.
- The first version does not delete, overwrite, publicly share, or automatically retry remote objects.
- No MEGA session, password or archive is published as a GitHub Actions artifact.

## Reuse from a future Kenny task workflow

After a task has completed and closed its files, it may call the upload adapter with a trusted ZIP by setting `MEGA_ARCHIVE` to its absolute path and invoking:

```bash
bash scripts/mega/upload-archive.sh
```

A task may be marked archive-verified only when the script exits successfully and emits `MEGA_ARCHIVE_UPLOAD=verified`. Keep the emitted remote path and SHA-256 in safe task metadata. Do not proxy file bytes through the Cloudflare Worker.

## Not implemented yet

- Cloudflare task metadata synchronization and Android archive listing.
- Automatic archive dispatch from the task queue when a browser task finishes.
- Multi-file/batch transfer queue, resumable chunk transfer and durable retry scheduling.
- Persistent runner or background service. GitHub-hosted runners stop after each job.
