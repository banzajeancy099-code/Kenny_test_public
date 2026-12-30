# Kenny Browser Worker API

This Worker replaces the former Bzzoiro live-scores proxy. The Bzzoiro routes (/live, /scores/*, /odds/*), upstream URL, and BZZOIRO_API_KEY dependency are removed.

## Deployment prerequisites
- Create a Cloudflare D1 database and apply `migrations/0001_kenny_browser.sql`.
- Bind it to the Worker as `DB`.
- Set `ALLOWED_ORIGINS` to exact trusted HTTPS origins (comma-separated). Do not use wildcard origins.
- Run the manual D1 provisioning workflow `.github/workflows/kenny-browser-d1-provision.yml`. It creates/reuses the D1 database and applies the idempotent schema. The database ID is recorded in the workflow summary. It does not deploy or modify the production Worker.\n- The isolated staging Worker is configured by `wrangler.toml` as `kenny-browser-api`, bound to the existing `kenny-browser-prod` D1 database. Its owner identifier is a non-secret Worker variable. Before running `.github/workflows/kenny-browser-staging-deploy.yml`, add a GitHub Actions repository secret named `KENNY_DEVICE_BOOTSTRAP_SECRET` (at least 40 random characters). The workflow deploys only `kenny-browser-api` and uploads that value as the Worker secret `DEVICE_BOOTSTRAP_SECRET`. Never put the raw value in Git, logs, or chat.\n- After deployment, call `POST /v1/admin/bootstrap-device` once with header `X-Kenny-Bootstrap: <secret>` and JSON body `{\"deviceName\":\"Kenny Android\"}`. The API returns one short-lived 30-day Bearer token exactly once. Save it only in Android memory; it cannot be recovered from D1. The bootstrap gate closes after first successful issuance. Store only SHA-256 token hashes in D1; never put raw tokens in Git, D1, logs, or Android persistent storage.
- Give devices only the capabilities they need: `dashboard:read`, `tasks:read`, `interventions:read`, `archives:read`.

## Routes
- GET /health (public liveness only)
- POST /v1/admin/bootstrap-device (one-time enrollment; bootstrap secret required)\n- GET /v1/mobile/dashboard
- GET /v1/mobile/tasks?limit=50
- GET /v1/mobile/interventions?limit=50
- GET /v1/mobile/archives?limit=50

All /v1 routes require a valid unexpired Bearer device token and the route-specific capability. Responses are no-store. Unknown routes return 404. Missing D1 binding returns 503.

## Deliberately not enabled yet
Task creation/dispatch, retry/cancel, CAPTCHA input/streaming, device-token renewal/revocation, and MEGA transfers are not implemented in this first API slice. MEGA credentials and file bodies belong only in the trusted ephemeral runner; this Worker stores metadata only. Do not deploy until D1 is provisioned, the two Worker-side bootstrap settings are configured securely, and validation plus a staging smoke test pass. The D1 workflow intentionally does not deploy the Worker.
