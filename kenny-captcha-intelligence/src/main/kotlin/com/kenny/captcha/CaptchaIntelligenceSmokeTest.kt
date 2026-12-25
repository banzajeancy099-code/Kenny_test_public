package com.kenny.captcha

private fun expectState(name: String, expected: PageState, page: PageSnapshot) {
    val result = CaptchaDecisionEngine().analyze(page)
    check(result.state == expected) {
        "$name: expected $expected but got ${result.state}; reasons=${result.reasons}"
    }
    if (expected != PageState.AUTHENTICATED_DASHBOARD) {
        check(!result.archiveAuthorized) { "$name must never authorize archiving" }
    }
}

fun main() {
    // Real challenge indicators: visible challenge is active.
    expectState("Cloudflare challenge URL", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/cdn-cgi/challenge-platform/",
        visibleText = "Just a moment, checking your browser",
        html = "<form id='challenge-form'></form>"
    ))
    expectState("Visible Turnstile", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/login",
        html = "<div class='cf-turnstile'></div>",
        visibleMarkers = setOf("turnstile")
    ))
    expectState("Visible reCAPTCHA", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/login",
        html = "<div class='g-recaptcha'></div>",
        visibleMarkers = setOf("recaptcha")
    ))
    expectState("Visible hCaptcha", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/login",
        html = "<div class='h-captcha'></div>",
        visibleMarkers = setOf("hcaptcha")
    ))
    expectState("OCR challenge", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/",
        ocrText = "Please verify that you are human"
    ))

    // Hidden/embedded widgets are only suspicion, not proof of an active challenge.
    expectState("Invisible Turnstile markup", PageState.VERIFICATION_SUSPECTED, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Welcome",
        html = "<div class='cf-turnstile' style='display:none'></div>"
    ))
    expectState("Invisible reCAPTCHA markup", PageState.VERIFICATION_SUSPECTED, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Welcome",
        html = "<div class='g-recaptcha' style='display:none'></div>"
    ))
    expectState("Invisible hCaptcha markup", PageState.VERIFICATION_SUSPECTED, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Welcome",
        html = "<div class='h-captcha' style='display:none'></div>"
    ))

    // Cookie names are diagnostics only, never proof of authentication.
    expectState("cf_clearance only", PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Welcome",
        cookieNames = setOf("cf_clearance"),
        stableForRequiredWindow = true
    ))

    // Common false positives and authentication edge cases.
    expectState("Ordinary security-policy text", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/security",
        title = "Security and privacy",
        visibleText = "Read our security verification policy and account settings."
    ))
    expectState("Login form with hidden captcha widget", PageState.VERIFICATION_SUSPECTED, PageSnapshot(
        url = "https://example.com/login",
        visibleText = "Sign in",
        html = "<div class='g-recaptcha' style='display:none'></div>",
        hasLoginForm = true
    ))
    expectState("Login required", PageState.LOGIN_REQUIRED, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Sign in",
        hasLoginForm = true,
        stableForRequiredWindow = true
    ))
    expectState("Unstable dashboard", PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Account overview",
        hasAuthenticatedAccountMarker = true,
        stableForRequiredWindow = false
    ))
    expectState("Authenticated marker on wrong host", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Account overview",
        hasAuthenticatedAccountMarker = true,
        stableForRequiredWindow = true
    ))

    val authenticated = CaptchaDecisionEngine().analyze(PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Account overview",
        stableForRequiredWindow = true,
        hasAuthenticatedAccountMarker = true
    ))
    check(authenticated.state == PageState.AUTHENTICATED_DASHBOARD)
    check(authenticated.archiveAuthorized)

    expectState("Empty snapshot", PageState.INDETERMINATE, PageSnapshot(url = ""))
    println("Kenny CAPTCHA Intelligence expanded regression tests: PASS (15 scenarios)")
}
