# MEGA archive transfer adapter

## Current implementation

- `scripts/mega/upload-archive.sh` uploads one ZIP from the current runner to MEGA.
- Remote paths are organized by UTC date and GitHub run ID under `/Kenny-Archives/YYYY/MM/DD/<run-id>-<attempt>/`.
- The adapter downloads the uploaded object back to ephemeral runner storage and compares SHA-256 before reporting success.
- The script logs the remote path, checksum and size, but never prints credentials.
- The script logs out and removes its local verification copy on exit.
- `.github/workflows/kenny-mega-archive-transfer.yml` performs a harmless end-to-end ZIP round-trip test.

## Security and operating boundaries

- Required GitHub Actions secrets: `MEGA_EMAIL` and `MEGA_PASSWORD`.
- Never pass MEGA credentials, recovery keys, passkeys, cookies or session files to the Android app, D1, Git, workflow artifacts or task/browser page content.
- Only use trusted Kenny-generated ZIPs as `MEGA_ARCHIVE`. Do not upload arbitrary website downloads without the user's authorization and normal malware/content checks.
- The workflow runner is ephemeral. This adapter does not create a permanent 24/7 service and does not persist a MEGA login session between jobs.
- The first version does not delete, overwrite, publicly share, or automatically retry remote objects.
- The current test workflow creates a harmless ZIP inside the runner; it does not read private archives from the repository.

## Reuse from a future Kenny task workflow

After a task has completed and closed any files being archived, set `MEGA_ARCHIVE` to the absolute path of its ZIP and invoke:

```bash
bash scripts/mega/upload-archive.sh
```

A task may be marked archive-verified only when the script exits successfully and emits `MEGA_ARCHIVE_UPLOAD=verified`. Keep the emitted remote path and SHA-256 in the task's safe metadata. Do not proxy file bytes through the Cloudflare Worker.

## Not implemented yet

- Cloudflare task metadata synchronization and Android archive listing.
- Multi-file/batch transfer queue, resumable chunk transfer and durable retry scheduling.
- Persistent runner or background service. GitHub-hosted runners stop after each job.
