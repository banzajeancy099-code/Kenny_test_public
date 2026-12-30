# Kenny Browser — GitHub Actions, Cloudflare, Steel and MEGA

## Decision

Kenny Browser is designed as an on-demand cloud system for bounded tasks, not as an always-on browser server:

- GitHub Actions provides temporary compute when a task is launched.
- Steel Browser / Chromium runs inside the task runner, subject to a compatibility test.
- Cloudflare is the authenticated control plane and human-intervention relay.
- MEGA is the permanent destination for archives, downloads, protected browser-profile backups and durable task artifacts.
- Android is the command, monitoring and human-CAPTCHA interface. It is not the execution engine or permanent file store.

The user's expected workload is intermittent and each normal task is expected to finish within one GitHub Actions job's time limit. The runner can therefore stop between tasks; a continuously running 24/7 browser host is not required for this operating model.

This is an architecture plan. It does not claim that workflows, Cloudflare services, Steel, MEGA, or Android remote interaction have been implemented or deployed.

## Components and responsibilities

1. GitHub Actions: starts an ephemeral Linux runner on demand; installs/starts the Steel browser runtime; runs one bounded task; uploads verified outputs; then terminates.
2. Steel Browser / Chromium: remote browser engine running only while the workflow is active. The first implementation milestone must prove that the chosen Steel self-hosted container can run correctly on a GitHub-hosted runner.
3. Kenny task agent: executes navigation, records checkpoints, detects CAPTCHA/manual-intervention requirements, and handles downloads.
4. Cloudflare Workers: authenticated API gateway, task admission, runner dispatch/status endpoints, intervention API, device authorization and audit events.
5. Durable Objects: coordinate each active task/session, serialize browser commands, hold live intervention coordination and optionally relay WebSocket traffic. They are not the permanent source of truth.
6. D1: durable task metadata, state transitions, checkpoint references, retry counts, timestamps and audit records. Never store plaintext cookies, browser profile contents, MEGA credentials or CAPTCHA page secrets.
7. Cloudflare Queues: dispatch/retry signals. D1 remains the durable source of truth because queue messages have finite retention.
8. MEGA adapter: server-side transfer of archives, downloads and encrypted/protected profile backups. Credentials stay in GitHub Actions secrets or another server-side secret store, never in the Android app, D1, Git or ChatGPT messages.
9. Android app: displays all CAPTCHA interventions across tasks, opens a selected remote browser view, sends explicit human input, shows task state and offers safe resume/retry controls.

## Task execution lifecycle

1. Android submits a task to the authenticated Cloudflare API. Android may go offline after Cloudflare has accepted it.
2. Cloudflare persists the task and requests a GitHub Actions workflow dispatch using a narrowly scoped credential held server-side.
3. The runner starts, claims the task using a short-lived one-time execution token, and restores the last valid protected profile backup from MEGA when needed.
4. The runner starts Steel/Chromium and performs the task using its own Internet connection.
5. The worker periodically saves durable checkpoints and uploads completed files directly to MEGA. It verifies remote object metadata and checksum where supported before deleting temporary copies.
6. On normal completion, it reports the final status and the runner exits.
7. Between tasks no runner remains active. A new task starts a new runner and restores only the data it needs.

A task is admitted only if it can fit within the configured workflow/job timeout and the available GitHub Actions quota and policy. The implementation must use a conservative internal deadline below the platform maximum, leaving time for upload, verification and cleanup. A hard runner termination must not be treated as a successful task.

## Human CAPTCHA workflow — Android is the intervention console

A CAPTCHA is not solved automatically by Kenny. It pauses the browser for the user to complete the site's challenge manually.

1. Steel detects a CAPTCHA or an explicit human-verification page.
2. The runner records PAUSED_FOR_CAPTCHA and publishes an intervention record to Cloudflare containing task ID, intervention ID, creation/expiry times, site origin, safe page title, screenshot reference and permitted interaction capabilities. Do not include cookies, authorization headers, passwords, full storage state or unrelated page data.
3. Cloudflare stores the intervention metadata and notifies the paired Android device. The app's CAPTCHA inbox lists every pending intervention, grouped by task and ordered by age/priority.
4. The user selects one intervention. Android fetches an authenticated, short-lived screenshot/live-view stream and displays the remote page. If live streaming is unavailable, use refreshed screenshots with a clear stale-frame indicator.
5. Android forwards deliberate user actions (tap/click coordinates, keyboard text, key presses, scroll and submit) to the intervention API. The active runner validates task ownership, intervention ID, sequence number, expiry, allowed action type and bounds, then applies the action to the matching browser page.
6. The runner refreshes the view and reports whether the challenge page has cleared. The user can continue interacting until the site accepts the challenge or the intervention expires.
7. Only after the challenge is visibly cleared does the runner move to RESUMING and continue the original task. The task is not marked complete until its normal work and MEGA verification finish.

The browser must remain alive while a human is actively solving a challenge. This consumes runner time and counts against the job deadline. The app must show a remaining intervention/task time indicator. If the runner reaches its safe deadline, it must attempt a checkpoint and report that the browser session is ending; it must not promise that a CAPTCHA challenge can be carried across a fresh runner. Some sites invalidate a challenge or authenticated session when the browser process ends.

### CAPTCHA inbox requirements

- Show all pending interventions from all tasks, not only the most recent one.
- Each row shows task ID, site/domain, detected time, state, and whether the browser is still live.
- Selecting a row opens only that task's authorized browser session.
- Show stale/offline/expired states explicitly; never display an old screenshot as live.
- Provide actions: Open/Continue, Refresh view, Cancel intervention, and Resume task when eligible.
- A global badge/count shows pending interventions.
- Push notification is a convenience; the inbox must also refresh from Cloudflare after app relaunch or reconnect.
- Multiple interventions must remain isolated. Input for one task must never reach another task's browser.
- User interaction is manual. Do not add CAPTCHA-solving services, automated challenge bypass, or stealth/evasion behavior.

## Remote interaction transport and security

- The runner makes outbound HTTPS requests to Cloudflare; do not expose GitHub runner ports, Steel's API or Chrome DevTools Protocol to the public Internet.
- Android communicates only with the authenticated Cloudflare API. It never connects directly to GitHub runner, Steel or CDP.
- Use short-lived, task-scoped tokens; rotate/revoke device credentials; bind each input to a task ID, intervention ID and monotonic sequence number.
- Screenshots and input events are sensitive. Use TLS, strict authorization, short retention and no public image URLs. Do not write screenshot contents, typed values, cookies or secrets into ordinary logs.
- Restrict remote input to the active CAPTCHA tab and the minimum required actions. Do not provide arbitrary shell, filesystem, or unrestricted DevTools commands through the phone API.
- Redact sensitive fields where practical. The user must be able to close/revoke an intervention.
- GitHub workflow permissions must be minimal. Never expose repository write tokens or MEGA credentials to page content or browser JavaScript.

## State model

QUEUED, DISPATCHING, RUNNER_STARTING, RESTORING_PROFILE, RUNNING, WAITING_NETWORK, PAUSED_FOR_CAPTCHA, WAITING_FOR_USER, RESUMING, UPLOADING_TO_MEGA, VERIFYING_MEGA, COMPLETED, RETRY_WAIT, INTERRUPTED, EXPIRED, CANCELLED, FAILED.

All transitions must be validated and persisted in D1. Each state change includes task ID, attempt number, timestamp and safe diagnostic code. Operations must be idempotent or protected by a durable checkpoint to avoid duplicate or corrupt archives.

## Browser profile and session persistence

GitHub-hosted runners are temporary. Their local filesystem and browser process must be assumed disposable after each job.

- Store a protected, encrypted browser-profile backup in MEGA only if the user explicitly enables session persistence for that site/account.
- Restore the profile to the runner's local ephemeral disk before launching Chromium. Never run Chromium directly against a cloud-sync folder.
- After a successful task or safe checkpoint, stop Chromium cleanly, encrypt and upload the profile backup, and verify the remote object before deleting the local temporary copy.
- Do not upload a profile while Chromium is actively mutating it; use a clean shutdown or a supported consistent snapshot mechanism.
- Keep profile backups separate per user/site/profile. Apply least privilege, retention limits and a user-controlled delete/reset flow.
- Do not put cookies, passwords, local storage, session exports or profile archives in D1, workflow artifacts, Git, ordinary logs, Android exports or ChatGPT messages.
- A website may expire/revoke a login independently. Profile restoration cannot guarantee perpetual authentication.
- If a job is forcibly terminated, the last completed profile backup/checkpoint is the recovery point; changes since then may be lost.

## MEGA file flow

- Large file bodies must not be proxied through Cloudflare Workers.
- The runner transfers files directly to MEGA using a server-side adapter and secret credentials.
- Verify remote size and checksum where supported before deleting local temporary files.
- Keep task metadata and MEGA object references in D1, not the file contents.
- Do not enable destructive MEGA actions (delete, overwrite, public sharing) by default.

## GitHub Actions limits and repository visibility

- GitHub-hosted runners are temporary job machines, not persistent servers. They provide Internet access during job execution and are suitable for on-demand browser jobs, not continuous 24/7 browser processes.
- Each job has a platform-enforced maximum duration. Configure a shorter Kenny deadline so there is time to handle CAPTCHA, upload to MEGA, verify outputs and clean up. If a task cannot finish within the configured window, checkpoint and schedule a later attempt where safe.
- Public repositories and private repositories have different included runner specifications, quotas and billing rules. Verify the current GitHub plan, repository visibility, runner image, available disk/RAM, minutes quota and applicable acceptable-use rules before relying on a capacity figure.
- A public repository may expose workflow definitions and logs. Never place credentials, cookies, profile data, user downloads or private URLs in the repository. Use GitHub Actions secrets and environment protections; use minimal workflow permissions.
- GitHub Actions must be used for repository-related automation in accordance with GitHub's terms and usage policies, not as a disguised general-purpose free hosting service.
- The first validation must measure actual free disk after runner image setup and Docker image pulls. Steel's documented self-hosting baseline (4 GB RAM and 10 GB free disk) is a target to verify against the actual runner, not an assumption that every runner image has that much free disk.

## Initial implementation and validation sequence

1. Add the workflow-dispatch and runner-claim protocol with no production secrets.
2. Build a minimal GitHub Actions proof of concept that starts the selected Steel version, opens a test page, captures a screenshot and exits. Record actual runner RAM, free disk, startup time and compatibility.
3. Add Cloudflare task records, authenticated runner heartbeat/polling and idempotent state transitions.
4. Add the Android CAPTCHA inbox and notification UI backed by mock intervention records.
5. Add the secure screenshot refresh and narrow remote-input channel; test click, text, keyboard and scroll against a harmless local test page before using real sites.
6. Add MEGA archive upload, encrypted profile backup/restore and remote-object verification.
7. Test a real human CAPTCHA pause/resume end-to-end, including app background/closed notification behavior, stale screenshots, expired interventions, runner deadline and interrupted uploads.
8. Deploy only after security, quota, GitHub policy and recovery tests pass.

## Explicit non-goals

- No paid plan, VPS purchase, or cloud upgrade without the user's approval.
- No claim of a permanently running Steel server.
- No direct public exposure of Steel's API or CDP.
- No automatic CAPTCHA solving or challenge bypass.
- No permanent archive storage on Android or the runner.
- No promise that a CAPTCHA can survive runner termination or a website session expiry.
