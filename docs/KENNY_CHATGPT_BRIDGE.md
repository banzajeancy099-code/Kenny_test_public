# Kenny Browser ↔ ChatGPT Bridge

## Status

Architecture plan only. The previous local-only MEGA flow is superseded by the cloud-first design in [KENNY_CLOUDFLARE_STEEL_MEGA_ARCHITECTURE.md](KENNY_CLOUDFLARE_STEEL_MEGA_ARCHITECTURE.md). This document does not claim that Cloudflare, Steel, MEGA, or a remote worker has been deployed or connected.

## Target architecture

- Android Kenny Browser is a remote-control and monitoring client.
- Cloudflare Pages hosts the interface; Workers provide the authenticated control API; D1 stores task metadata; Queues dispatch asynchronous work; Durable Objects coordinate active sessions and live status.
- A self-hosted Steel Browser instance runs Chromium and executes navigation remotely.
- A server-side MEGA adapter uploads verified archives and downloaded files directly to MEGA.
- The remote worker, not the phone, owns Internet-dependent browsing and download execution.

The remote Steel host must have persistent disk for its browser profile and task scratch space. The browser profile is sensitive and must never be stored in Git, D1, logs, Android exports, or ChatGPT messages.

## Security boundary

- MEGA credentials and encryption keys stay in server-side secret storage.
- Browser cookies, local storage and authenticated profiles stay in the protected persistent volume used by Steel.
- Cloudflare stores task metadata and status, not plaintext browser credentials or MEGA secrets.
- Steel's self-hosted API and Chrome DevTools Protocol ports have no authentication by default. They must not be exposed directly to the public Internet; keep them on a private network behind authenticated TLS.
- Pairing uses a short-lived, single-use code. Device credentials are revocable and narrowly scoped.
- Every request has an ID, expiry, capability check, audit record, and idempotency key.
- Reject unknown commands, expired requests, replayed IDs, oversized payloads, and paths escaping the selected MEGA folder.
- Delete, overwrite, move, public-link creation, and external sharing are denied by default and require fresh explicit approval.

## Proposed command flow

1. The user pairs Kenny Browser with the Cloudflare control plane using a short-lived one-time code.
2. Android sends a structured request to the authenticated Cloudflare API.
3. Cloudflare persists the task and dispatches it to the remote worker.
4. The worker uses Steel to navigate and collect the requested content.
5. The worker uploads the result directly to MEGA and verifies it before removing its temporary copy.
6. The worker reports bounded status and metadata through Cloudflare. ChatGPT sees only the information authorized by the user.
7. The user can pause, revoke, or unpair the device at any time.

## Offline and recovery behavior

- If the phone loses Internet, accepted remote tasks continue independently.
- If the worker loses Internet, tasks enter WAITING_NETWORK and resume when its network returns.
- If the worker restarts, it reloads durable task checkpoints and restores the Steel browser profile from its persistent volume.
- A site's own logout, session expiry, or revocation may still require the user to sign in again; persistence does not guarantee perpetual authentication.
- A CAPTCHA requiring human interaction moves the task to PAUSED_FOR_CAPTCHA, retains the session and notifies the user. Work resumes after the user completes the challenge.

## Task states

QUEUED, RUNNING, WAITING_NETWORK, PAUSED_FOR_CAPTCHA, UPLOADING_TO_MEGA, VERIFYING_MEGA, COMPLETED, RETRY_WAIT, FAILED.

## MEGA handling

The server-side MEGA adapter is the only component that holds MEGA credentials. Large files should not be proxied through Cloudflare Workers. The remote worker transfers files directly to MEGA, verifies remote metadata/checksum where supported, then deletes its temporary copy. No MEGA password, 2FA code, recovery key, or token should be requested in ChatGPT.

## Implementation milestones

1. Architecture and security boundary — documented.
2. Cloudflare control-plane schema and API.
3. Steel worker adapter and persistent local Docker development setup.
4. MEGA server-side adapter and upload verification.
5. Android remote-control integration.
6. ChatGPT connector and scoped commands.
7. Security, recovery, offline, and end-to-end tests.
8. Deployment to a verified persistent host.

## Hosting limitation

Cloudflare Free can host parts of the control plane within its quotas, but it cannot host a continuously running Steel Docker browser. Steel's official self-hosting guide specifies Docker 20.10+, at least 4 GB RAM and 10 GB free disk. Render's free Docker service sleeps after 15 minutes idle, may restart at any time, and lacks persistent disks and background workers on the free tier. It is therefore not an appropriate always-on Steel host.

No free always-on host has yet been verified. Do not deploy or claim 24/7 service until the host's persistent storage, RAM, uptime/sleep policy, bandwidth, account eligibility, and terms are checked. No paid service may be activated without the user's explicit approval.
