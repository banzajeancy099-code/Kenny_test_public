# Kenny Android dashboard API contract (v1)

Status: Android client contract implemented. A first read-only Kenny Browser Worker API slice now exists under `workers/kenny-browser/`; it is not deployed. D1 provisioning and secure device-token issuance remain prerequisites.

## Authentication

- Android calls the Worker over HTTPS only.
- Every request sends `Authorization: Bearer <short-lived-device-token>`.
- The token is held in app memory only and is not written to SharedPreferences, logs, Git or analytics.
- The Worker must validate the token, device grant, expiry and revocation state before returning data.
- Do not issue a permanent MEGA credential or GitHub token to Android.

## Dashboard summary

`GET /v1/mobile/dashboard`

Success response:

```json
{
  "ok": true,
  "data": {
    "archiveCount": 0,
    "runningCount": 0,
    "queuedCount": 0,
    "failedCount": 0,
    "pendingCaptchaCount": 0
  }
}
```

All five fields are required, integer-valued and non-negative. A missing or invalid field is an API contract error; the Android client must not silently convert missing data into zero.

Error responses should use a non-sensitive JSON body such as:

```json
{ "ok": false, "error": "device_authorization_required" }
```

Recommended HTTP statuses:
- `401`: missing, expired or invalid device token.
- `403`: authenticated device lacks the required capability or has been revoked.
- `404`: endpoint not deployed.
- `429`: rate limit; Android should back off.
- `5xx`: temporary service failure.

## Android client behavior

- The base URL may be saved locally; the bearer token must not be saved.
- On app restart, the user must re-authorize until the device authorization flow is implemented.
- Redirects are not followed, preventing bearer-token forwarding to another origin.
- The app displays unknown counts as an em dash until a valid response is received.
- No task mutation, CAPTCHA input or MEGA file transfer is exposed by this read-only endpoint.

## Next server milestones

1. Implement this summary endpoint in Cloudflare Workers.
2. Add D1-backed task and intervention list endpoints with cursor pagination.
3. Add device authorization, short-lived token issuance, revocation and audit.
4. Only then enable task retry/cancel and CAPTCHA interaction endpoints with explicit per-task capabilities.
