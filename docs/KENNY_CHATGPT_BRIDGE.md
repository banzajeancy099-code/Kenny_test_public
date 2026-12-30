# Kenny Browser ↔ ChatGPT Bridge

## Status

Design and protocol foundation only. This commit does not connect ChatGPT to the phone, deploy a relay, or access a MEGA account. A live two-way connection requires an HTTPS relay and a ChatGPT connector/action explicitly configured to use it.

## Security boundary

- MEGA credentials, 2FA codes, recovery keys, browser cookies, and decrypted session material stay on the Android device.
- Kenny performs MEGA operations locally. The relay never receives MEGA credentials or cookies.
- ChatGPT sees only the minimum metadata or file bytes explicitly approved for a request.
- Pairing uses a short-lived, single-use code. The device establishes an outbound TLS connection; no public inbound port is opened on Android.
- Each pairing has a revocable device identity and narrowly scoped capabilities.
- Read-only operations (list/search/metadata) are separate from downloads and file export.
- Delete, overwrite, move, public-link creation, and sharing are denied by default and require a fresh, explicit on-device confirmation.
- Every request has an ID, expiry, capability check, audit record, and idempotency key.
- Reject unknown commands, expired requests, replayed IDs, oversized payloads, and paths escaping the selected MEGA folder.

## Proposed flow

1. The user signs into MEGA manually inside Kenny Browser.
2. In Kenny Browser, the user opens Pont ChatGPT and chooses Pair.
3. Kenny displays a one-time pairing code/QR. The user enters or scans it in the future Kenny connector; the code expires quickly and can be used once.
4. Kenny makes an outbound HTTPS connection to the configured relay and authenticates with a device-scoped token stored using Android Keystore-backed encryption.
5. ChatGPT submits a structured request to the relay, such as LIST_FOLDER or SEARCH_FILES.
6. Kenny validates the request, checks the granted capability and selected folder, then executes it locally through the MEGA integration.
7. Kenny returns only the approved result. File contents are transferred only after the user approves that specific export.
8. The user can pause, revoke, or unpair the device at any time.

## Initial command allowlist

- PING
- LIST_FOLDER
- SEARCH_FILES
- GET_FILE_METADATA
- REQUEST_DOWNLOAD (requires on-device approval before exporting bytes)

Not in the initial allowlist: delete, overwrite, move, rename, create public links, change account settings, or share externally.

## Transport contract (to implement with the relay)

All endpoints must use HTTPS and authenticated device sessions.

- POST /v1/pair/exchange — exchange a one-time pairing code for a device-scoped credential.
- POST /v1/device/heartbeat — device status and capability declaration.
- POST /v1/device/requests/claim — claim one pending, unexpired request.
- POST /v1/device/requests/{id}/result — return a bounded result.
- POST /v1/device/revoke — revoke the current device pairing.

The relay must not proxy MEGA traffic or receive MEGA session secrets. Request and response schemas, rate limits, retention, and authentication must be finalized before deploying a relay.

## Implementation milestones

1. Protocol and threat model — this document.
2. Android bridge controller — pairing screen, device state, permission prompts, request validation and audit log.
3. HTTPS relay — deployable service with short-lived pairing and device-scoped credentials.
4. ChatGPT connector — authenticated actions that submit requests to the relay.
5. MEGA adapter — execute only the allowlisted operations locally, with explicit export approval.
6. Security and end-to-end tests — revocation, replay, expiry, path traversal, oversized files, offline recovery, and confirmation gates.

## Current limitations

Until milestones 2–4 are implemented and deployed, ChatGPT cannot initiate actions in Kenny Browser. A branch or protocol document alone does not create a live connection.