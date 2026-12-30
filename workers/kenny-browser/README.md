# Kenny Browser Worker API

This Worker replaces the former Bzzoiro live-scores proxy. The Bzzoiro routes (/live, /scores/*, /odds/*), upstream URL, and BZZOIRO_API_KEY dependency are removed.

## Deployment prerequisites
- Create a Cloudflare D1 database and apply `migrations/0001_kenny_browser.sql` followed by `migrations/0002_execution_reports.sql`.
- Configure Worker secret `KENNY_RUNNER_REPORT_SECRET` (random, at least 32 characters) and variable `KENNY_OWNER_ID`. Configure GitHub Actions variable `KENNY_REPORT_API_URL` with the deployed Worker base URL and GitHub Actions secret `KENNY_RUNNER_REPORT_SECRET` with the same random value. Never put the secret in Git, D1, the Android app or logs.
- Bind it to the Worker as `DB`.
- Set `ALLOWED_ORIGINS` to exact trusted HTTPS origins (comma-separated). Do not use wildcard origins.
- Run the manual D1 provisioning workflow `.github/workflows/kenny-browser-d1-provision.yml`. It creates/reuses the D1 database, applies the idempotent schema, and stores the database ID as the GitHub Actions variable `KENNY_BROWSER_D1_DATABASE_ID`. It does not deploy or modify the production Worker.\n- Before deployment, configure Worker secrets `DEVICE_BOOTSTRAP_SECRET` (a long random one-time secret) and variable `KENNY_OWNER_ID` (the private owner identifier). Never put either value in Git.\n- After deployment, call `POST /v1/admin/bootstrap-device` once with header `X-Kenny-Bootstrap: <secret>` and JSON body `{\"deviceName\":\"Kenny Android\"}`. The API returns one short-lived 30-day Bearer token exactly once. Save it only in Android memory; it cannot be recovered from D1. The bootstrap gate closes after first successful issuance. Store only SHA-256 token hashes in D1; never put raw tokens in Git, D1, logs, or Android persistent storage.
- Give devices only the capabilities they need: `dashboard:read`, `tasks:read`, `interventions:read`, `archives:read`.

## Routes
- GET /health (public liveness only)
- POST /v1/admin/bootstrap-device (one-time enrollment; bootstrap secret required)\n- GET /v1/mobile/dashboard
- GET /v1/mobile/tasks?limit=50
- GET /v1/mobile/interventions?limit=50
- GET /v1/mobile/archives?limit=50
- GET /v1/mobile/reports?limit=50 (requires `archives:read`)
- POST /v1/runner/reports (runner secret required; metadata-only JSON, maximum 64 KiB)

All /v1 routes require a valid unexpired Bearer device token and the route-specific capability. Responses are no-store. Unknown routes return 404. Missing D1 binding returns 503.

## Deliberately not enabled yet
Task creation/dispatch, retry/cancel, CAPTCHA input/streaming, device-token renewal/revocation, and direct MEGA file transfer through this Worker are not implemented. The runner uploads archives and its JSON execution report directly to MEGA, then sends only report metadata to the authenticated report relay. The Android report-list route reuses the existing `archives:read` capability, so an already enrolled device does not need a new token. MEGA credentials and file bodies belong only in the trusted ephemeral runner; this Worker stores metadata only. Do not deploy until D1 is provisioned, the two Worker-side bootstrap settings are configured securely, and validation plus a staging smoke test pass. The D1 workflow intentionally does not deploy the Worker.
