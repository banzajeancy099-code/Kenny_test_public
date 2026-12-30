# Kenny Browser Worker API

This Worker replaces the former Bzzoiro live-scores proxy. The Bzzoiro routes (/live, /scores/*, /odds/*), upstream URL, and BZZOIRO_API_KEY dependency are removed.

## Deployment prerequisites
- Create a Cloudflare D1 database and apply `migrations/0001_kenny_browser.sql`.
- Bind it to the Worker as `DB`.
- Set `ALLOWED_ORIGINS` to exact trusted HTTPS origins (comma-separated). Do not use wildcard origins.
- Provision short-lived device tokens through a separate trusted authorization process. Store only SHA-256 token hashes in `device_tokens`; never put raw tokens in Git, D1, logs, or Android persistent storage.
- Give devices only the capabilities they need: `dashboard:read`, `tasks:read`, `interventions:read`, `archives:read`.

## Routes
- GET /health (public liveness only)
- GET /v1/mobile/dashboard
- GET /v1/mobile/tasks?limit=50
- GET /v1/mobile/interventions?limit=50
- GET /v1/mobile/archives?limit=50

All /v1 routes require a valid unexpired Bearer device token and the route-specific capability. Responses are no-store. Unknown routes return 404. Missing D1 binding returns 503.

## Deliberately not enabled yet
Task creation/dispatch, retry/cancel, CAPTCHA input/streaming, device-token issuance, and MEGA transfers are not implemented in this first API slice. MEGA credentials and file bodies belong only in the trusted ephemeral runner; this Worker stores metadata only. Do not deploy until D1 is provisioned, token issuance is implemented securely, and tests pass.
