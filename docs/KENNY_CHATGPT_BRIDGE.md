# Kenny Browser ↔ ChatGPT Bridge

## Status

Architecture plan only. This document describes the on-demand GitHub Actions design and Android human-intervention flow. It does not claim that workflows, Cloudflare, Steel, MEGA, or remote Android interaction have been implemented or deployed.

## Target architecture

- Android Kenny Browser is the command, monitoring and CAPTCHA-intervention client.
- Cloudflare Pages may host the web interface. Workers provide the authenticated control API; D1 stores durable task/intervention metadata; Queues dispatch work; Durable Objects coordinate active tasks and live interaction.
- GitHub Actions starts an ephemeral runner on demand for each bounded browser task.
- Steel Browser / Chromium runs inside the active runner, subject to a proof-of-concept compatibility test.
- A server-side MEGA adapter stores verified archives, downloads and optional protected browser-profile backups.
- The runner, not the phone, owns the Internet-dependent browsing and download execution.

The intended workload is intermittent. The browser does not need to remain running between tasks. Each task must fit within a conservative internal deadline below the applicable GitHub Actions job limit, leaving time for human CAPTCHA interaction, upload verification and cleanup.

## Execution flow

1. Android submits a task to Cloudflare.
2. Cloudflare persists the task and dispatches a GitHub Actions workflow.
3. The runner claims the task using a short-lived task-scoped token.
4. The runner restores an eligible encrypted browser-profile backup from MEGA, starts Steel/Chromium and executes the task.
5. Completed files are transferred directly from the runner to MEGA and verified.
6. The runner reports completion and exits. No always-on runner is expected between tasks.

The Android app may go offline after task acceptance. Cloudflare and the runner continue independently. Android retrieves the latest state and pending interventions when it reconnects.

## Android CAPTCHA inbox and human interaction

The Android app must provide a central CAPTCHA inbox containing all pending interventions across all active tasks.

Each intervention record should include:
- task ID and intervention ID;
- site origin/domain and safe page title;
- detection timestamp and expiry/deadline;
- state (waiting, active, expired, resolved, failed);
- whether the browser runner is still live;
- a short-lived authenticated screenshot/live-view reference.

Interaction sequence:

1. Steel detects a human-verification challenge and pauses the task.
2. The runner publishes the intervention metadata and a screenshot through Cloudflare. It does not publish cookies, passwords, authorization headers or browser storage.
3. Cloudflare persists the intervention and notifies the paired Android device.
4. The user opens the intervention from the inbox. Android displays a live view or refreshed screenshots with a visible stale-frame indicator.
5. The user manually taps, types, presses keys or scrolls. Android sends only those narrow input events to Cloudflare.
6. Cloudflare routes the events to the matching active runner. The runner checks the task/intervention IDs, expiry, sequence number and allowed action before applying the input to the correct browser tab.
7. The runner refreshes the view. Once the site challenge has cleared, it resumes the original task and reports the state change.

A screenshot alone is insufficient for interaction. A secure, task-scoped input relay is required. Android must never connect directly to the GitHub runner, Steel API or Chrome DevTools Protocol.

### Required Android controls

- Global pending-CAPTCHA count and notification.
- Inbox listing every pending challenge, including task/site/time/status.
- Open/Continue challenge.
- Refresh screenshot/live view.
- Cancel intervention.
- Resume task when the runner confirms the challenge is cleared.
- Clear expired/stale status and explicit indication when the runner is no longer live.

The app must isolate sessions: an input event for one intervention must never be sent to another task. Multiple challenges may be pending simultaneously.

## Resume and retry semantics

The Resume action has two distinct cases:

- Runner is alive and waiting for the user: continue the same browser process after the challenge is cleared.
- Runner has ended: request a new workflow attempt, restore the last valid profile/checkpoint from MEGA, and continue only if the site/session and task state can safely be recovered.

Do not imply that an active CAPTCHA can be transferred to a new runner. Many challenges are bound to the original browser session and may expire when that process ends. If the runner deadline is reached, it should save a safe checkpoint if possible, report INTERRUPTED/EXPIRED and offer a retry only where recovery is safe.

The app should show a remaining task/intervention time estimate while the runner is active. Human intervention consumes runner time.

## Security boundary

- MEGA credentials and encryption keys stay in server-side secret storage.
- Browser cookies, local storage and authenticated profiles stay in an encrypted backup and the runner's protected ephemeral workspace; never in D1, Git, workflow artifacts, ordinary logs, Android exports or ChatGPT messages.
- Cloudflare stores task/intervention metadata and short-lived access references, not plaintext browser credentials or MEGA secrets.
- Runner communication is outbound HTTPS. Do not expose runner ports, Steel API or CDP publicly.
- Android communicates only with the authenticated Cloudflare API.
- Use short-lived task-scoped tokens, revocable device credentials, sequence numbers, expiry checks, capability checks and audit events.
- Screenshots and user input are sensitive: TLS, strict authorization, short retention, no public URLs and log redaction are required.
- Do not expose arbitrary shell, filesystem or unrestricted DevTools commands through the Android bridge.
- Human CAPTCHA completion is manual. Do not add automated CAPTCHA-solving or challenge-bypass behavior.

## Task and intervention states

Task states:
QUEUED, DISPATCHING, RUNNER_STARTING, RESTORING_PROFILE, RUNNING, WAITING_NETWORK, PAUSED_FOR_CAPTCHA, WAITING_FOR_USER, RESUMING, UPLOADING_TO_MEGA, VERIFYING_MEGA, COMPLETED, RETRY_WAIT, INTERRUPTED, EXPIRED, CANCELLED, FAILED.

Intervention states:
PENDING, OPENED, USER_INTERACTING, CHALLENGE_CLEARED, EXPIRED, CANCELLED, FAILED.

All state transitions are persisted and validated by Cloudflare. Every event is associated with task ID, attempt number, intervention ID where relevant, timestamp and safe diagnostic code.

## MEGA handling

The runner transfers large files directly to MEGA; Cloudflare Workers must not proxy large file bodies. Verify remote metadata/checksum where supported before deleting temporary copies. Optional browser-profile backups must be encrypted, user-enabled, separated per site/profile and restored only to the matching task context.

No MEGA password, 2FA code, recovery key or token should be requested in ChatGPT.

## Implementation milestones

1. Architecture and security boundary — documented.
2. GitHub Actions proof of concept for Steel/Chromium startup, screenshot and measured runner resources.
3. Cloudflare task API, workflow dispatch/claim, status heartbeat and durable state transitions.
4. Android CAPTCHA inbox, notifications and intervention detail screen using mock data.
5. Secure screenshot refresh and narrow remote-input relay tested against a harmless page.
6. MEGA archive transfer and encrypted profile backup/restore.
7. End-to-end CAPTCHA pause/manual completion/resume, including runner deadline and retry behavior.
8. ChatGPT connector and scoped commands.
9. Security, quota, GitHub policy, offline and recovery tests.

## Hosting and policy limitation

GitHub-hosted runners are temporary job machines with Internet access during execution, not permanent servers. Public and private repositories have different runner specifications, included quotas and billing rules. Verify current plan, repository visibility, actual free disk/RAM, minutes quota and GitHub usage policies before depending on a specific capacity. Do not use Actions as a disguised general-purpose free hosting service.

No paid service may be activated without the user's explicit approval.
