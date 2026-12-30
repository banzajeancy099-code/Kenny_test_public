# Kenny Browser — Cloud-first architecture with Steel and MEGA

## Decision

Kenny Browser is being designed as a cloud-first system:
- Cloudflare hosts the public control plane and application interface.
- Steel Browser (open source, self-hosted) is the browser execution engine.
- MEGA is the permanent destination for page archives and downloaded files.
- Android is a remote-control and monitoring client, not the worker or permanent file store.

This document is an architecture plan. It does not claim that a cloud host has been provisioned, Steel has been deployed, MEGA has been connected, or 24/7 operation has been achieved.

## Components

1. Cloudflare Pages: static Kenny web/control interface.
2. Cloudflare Workers: authenticated API gateway; validates device identity, capabilities, request expiry, idempotency and audit events.
3. Durable Objects: per-job/per-session coordination, locks, live status and WebSocket coordination where appropriate.
4. D1: durable task metadata, checkpoints, source URLs, retry counts, archive metadata and audit records. Never store plaintext cookies or MEGA credentials here.
5. Queues: asynchronous dispatch and retry signals. D1 remains the durable source of truth because queue messages have finite retention.
6. Steel Browser: self-hosted Chromium browser API, controlled by Playwright/Puppeteer. Its data directory must be mounted on persistent storage. Use Steel's `persist: true` session option only with a persistent volume.
7. Kenny worker/adapter: orchestrates Steel, downloads, validates content, uploads to MEGA, and reports task checkpoints.
8. MEGA adapter: authenticates server-side and transfers final archives/files directly to MEGA. Secrets are held in the host's secret store, never in the Android app, D1, logs, or ChatGPT messages.

## Network and file flow

- Android sends a command to the Cloudflare API. Android may go offline after the task is accepted.
- Cloudflare persists the task and dispatches it to the remote worker.
- The worker navigates with Steel and downloads source material using the worker's own Internet connection.
- The worker streams or uploads the result directly to MEGA using the MEGA integration. Cloudflare Workers must not proxy large file bodies.
- The worker verifies the remote MEGA object (metadata/size and checksum where available) before deleting its temporary local copy.
- If the worker loses Internet, tasks become WAITING_NETWORK and resume with bounded retries when connectivity returns.
- If the worker host stops, durable task checkpoints remain in D1; after restart the worker reconciles active tasks and resumes safely.

## Persistent browser sessions

Steel Browser supports a persistent Chrome user-data directory through `persist: true` / `userDataDir`. The directory is inside the container by default and is lost when the container is removed unless a persistent volume is mounted.

Requirements:
- Mount the Steel browser data directory to a durable volume.
- Encrypt volume/backups at rest where the host supports it; restrict OS and container access.
- Do not copy cookies, local storage, passwords or session exports to D1, logs, Git, Android, or ChatGPT.
- Provide explicit user-controlled sign-in and session reset/revocation.
- Back up the profile securely; test restore after a container restart before claiming session continuity.
- A site may expire or revoke a login independently; persistence cannot guarantee that every website session remains valid forever.

## Security requirements

Steel Browser's self-hosted API does not provide authentication by default. Never expose its API or Chrome DevTools Protocol port directly to the public Internet. Bind it to a private network or localhost and put an authenticated TLS gateway in front of it. Use a strong service credential, rotate it, restrict origins and egress where practical, and log metadata without secrets.

CAPTCHA handling is a human-in-the-loop pause: mark the task PAUSED_FOR_CAPTCHA, retain the session, notify Android, and resume only after the user completes the challenge. Steel Browser self-hosted does not include Steel Cloud's managed CAPTCHA-solving service.

MEGA credentials and encryption keys must be kept in server-side secrets. No destructive MEGA operations (delete, overwrite, public sharing) are enabled by default.

## Task state model

- QUEUED
- RUNNING
- WAITING_NETWORK
- PAUSED_FOR_CAPTCHA
- UPLOADING_TO_MEGA
- VERIFYING_MEGA
- COMPLETED
- RETRY_WAIT
- FAILED

Every step must be idempotent or have a durable checkpoint so a restart does not create duplicate or corrupt archives.

## Free-hosting reality check

Steel's official self-hosting guide requires Docker 20.10+, at least 4 GB RAM and 10 GB free disk. The free Render web service can run Docker but spins down after 15 minutes idle, can restart at any time, and does not include persistent disks or background workers on the free tier. Therefore it is not suitable for a reliable always-on Steel host with persistent browser profiles.

Cloudflare Free can host the control plane within its quotas, but it cannot run the Steel Docker container or provide an always-on Chromium process. We must not claim that a free 24/7 Steel host is secured until a provider is found and its actual RAM, disk persistence, sleep policy, bandwidth, account eligibility and terms are verified.

A local computer can be used for development, but it is not an independent 24/7 cloud worker unless it remains powered and connected.

## Initial implementation sequence

1. Keep the existing Android app operational; do not remove local features yet.
2. Add Cloudflare control-plane scaffolding and schemas, with no production secrets.
3. Add a Steel adapter behind an interface so the browser engine can be replaced without changing task/session data.
4. Add the MEGA adapter behind an interface; do not request MEGA credentials in GitHub or chat.
5. Add a local Docker Compose development profile for Steel and the worker, with persistent volumes and localhost-only ports.
6. Add integration tests for authentication, session persistence, task restart, interrupted downloads, MEGA verification, CAPTCHA pause/resume and secret redaction.
7. Deploy only after a genuinely persistent host is available and the security checks pass.

## Explicit non-goals

- No paid plan, VPS purchase, or cloud upgrade without the user's approval.
- No promise of 24/7 execution on an unverified free hosting tier.
- No permanent archive storage on Android or the Steel host.
- No direct public exposure of Steel's unauthenticated API/CDP ports.
