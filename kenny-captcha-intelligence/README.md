# Kenny CAPTCHA Intelligence — integrated in Kenny Browser

The read-only decision core is shared with the Android app through the `:captcha-intelligence` Gradle project.

## Runtime inspection
- Cloudflare, Turnstile, Google reCAPTCHA and hCaptcha DOM/visibility signals.
- DOM text, page title, URL, HTML, cookie names only, and account/login markers.
- Screenshot capture of the visible WebView and on-device ML Kit OCR.
- Page stability tracking and navigation diagnostics (URL transitions, main-frame network failures, HTTP errors and redirect count).
- A single `CaptchaDecisionEngine` makes the final classification.

## Archive safety
- `cf_clearance` is diagnostic only; it never proves account authentication.
- A visible CAPTCHA, suspected challenge, login form, main-frame error, HTTP error or indeterminate page blocks archiving.
- Initial authorization requires a stable authenticated API-Football dashboard on the allowlisted host, an authenticated-account marker and no login form.
- Every page is inspected before its HTML/resources are collected.
- While assets are downloading, Kenny rechecks the visible page. A new challenge, login, error or ambiguous state suspends the worker and disconnects the active resource request.
- JavaScript archive flags are reset on navigation and before any blocked state. Kotlin is the authority that re-enables them.
- CAPTCHA handling remains manual. The engine does not click, solve, bypass or submit challenges.

## Build and validation
- Standalone engine: `gradle -p kenny-captcha-intelligence run`.
- Android app: `gradle -p kenny-browser :app:assembleDebug`.
- GitHub Actions runs both checks for changes in either project.

Synthetic regression tests verify provider attribution, false positives, clearance-only behavior, login precedence, and navigation/HTTP error blocking. A green CI build does not replace real-device validation on the supported Android device and real protected sites.
