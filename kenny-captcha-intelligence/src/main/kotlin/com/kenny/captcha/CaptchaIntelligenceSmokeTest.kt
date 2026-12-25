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

private fun expectActiveProvider(name: String, provider: Provider, page: PageSnapshot) {
    val result = CaptchaDecisionEngine().analyze(page)
    check(result.state == PageState.CAPTCHA_ACTIVE) {
        "$name: expected CAPTCHA_ACTIVE but got ${result.state}; reasons=${result.reasons}"
    }
    check(result.signals.any { it.provider == provider && it.activeChallenge }) {
        "$name: missing active signal for $provider; signals=${result.signals}"
    }
    check(!result.archiveAuthorized) { "$name must never authorize archiving" }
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

    // Ordinary UI/status wording must not be mistaken for a CAPTCHA.
    expectState("Several ordinary status phrases", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/status",
        title = "Just a moment - account overview",
        visibleText = "Please wait while we load your account. Checking your status is in progress. " +
            "Read the security verification policy and your verification history. No action is required."
    ))
    expectState("Just a moment alone", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Just a moment"
    ))
    expectState("Checking browser wording without challenge evidence", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/help",
        visibleText = "Checking your browser settings is part of our troubleshooting guide."
    ))

    // The same ambiguous wording becomes a challenge only with Cloudflare-specific evidence.
    expectState("Cloudflare phrase with challenge markup", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/",
        title = "Just a moment...",
        visibleText = "Just a moment, checking your browser",
        html = "<html><body>cloudflare <div id='cf-chl-widget'></div></body></html>"
    ))

    // Common false positives and authentication edge cases.
    expectState("Ordinary security-policy text", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/security",
        title = "Security and privacy",
        visibleText = "Read our security verification policy and account settings."
    ))

    // Multi-phrase dashboard copy: common product/help wording is not a challenge by itself.
    expectState("Combined setup and help phrases", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/help",
        title = "One more step in your setup",
        visibleText = "Additional verification options are available in settings. " +
            "Our browser verification guide explains the security check performed by your device."
    ))
    expectState("Combined account status phrases", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/account",
        title = "Account verification history",
        visibleText = "One more step is to review your profile. Additional verification is optional. " +
            "The browser verification help page describes security checks."
    ))
    expectState("Dashboard with multiple ordinary phrases", PageState.AUTHENTICATED_DASHBOARD, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        title = "One more step - Dashboard",
        visibleText = "Additional verification settings. Browser verification documentation. " +
            "Security check history. Account overview and API usage.",
        stableForRequiredWindow = true,
        hasAuthenticatedAccountMarker = true
    ))
    expectState("Ordinary multi-phrase notice without account proof", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/notice",
        visibleText = "One more step: read our browser verification guide. " +
            "Additional verification settings and security check history are informational."
    ))
    expectState("Login form with hidden captcha widget", PageState.LOGIN_REQUIRED, PageSnapshot(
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

    val dashboardWithOrdinaryPhrases = CaptchaDecisionEngine().analyze(PageSnapshot(
        url = "https://dashboard.api-football.com/",
        title = "Just a moment - Dashboard",
        visibleText = "Please wait for the next refresh. Checking your account status. " +
            "Security verification policy. Verification history. Account overview.",
        stableForRequiredWindow = true,
        hasAuthenticatedAccountMarker = true
    ))
    check(dashboardWithOrdinaryPhrases.state == PageState.AUTHENTICATED_DASHBOARD) {
        "Ordinary dashboard wording caused a false positive: ${dashboardWithOrdinaryPhrases.reasons}"
    }
    check(dashboardWithOrdinaryPhrases.archiveAuthorized)


    // Explicit provider attribution: a positive state alone is not enough.
    expectActiveProvider("Cloudflare provider attribution", Provider.CLOUDFLARE, PageSnapshot(
        url = "https://example.com/cdn-cgi/challenge-platform/",
        visibleText = "Just a moment",
        html = "<div id='cf-chl-widget'>Checking your browser</div>"
    ))
    expectActiveProvider("Turnstile provider attribution", Provider.TURNSTILE, PageSnapshot(
        url = "https://example.com/",
        html = "<div class='cf-turnstile'></div>",
        visibleMarkers = setOf("turnstile")
    ))
    expectActiveProvider("reCAPTCHA provider attribution", Provider.RECAPTCHA, PageSnapshot(
        url = "https://example.com/",
        html = "<div class='g-recaptcha'></div>",
        visibleMarkers = setOf("recaptcha")
    ))
    expectActiveProvider("hCaptcha provider attribution", Provider.HCAPTCHA, PageSnapshot(
        url = "https://example.com/",
        html = "<div class='h-captcha'></div>",
        visibleMarkers = setOf("hcaptcha")
    ))

    // False-positive guards: account verification and Cloudflare-branded help copy
    // are not active challenges without challenge-specific evidence.
    expectState("Email verification marker is not CAPTCHA", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/account",
        title = "Email verification",
        visibleText = "Your email verification is complete. Manage your account security settings.",
        visibleMarkers = setOf("email verification")
    ))
    expectState("OCR email verification instructions", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/help",
        ocrText = "Enter the six digit email verification code sent to your inbox."
    ))
    expectState("Cloudflare help copy without challenge markers", PageState.NORMAL_PAGE, PageSnapshot(
        url = "https://example.com/help",
        title = "Checking your browser settings",
        visibleText = "Cloudflare helps protect this site. Read our browser verification guide.",
        html = "<footer>Cloudflare security services</footer>"
    ))
    expectState("Generic human challenge remains detectable", PageState.CAPTCHA_ACTIVE, PageSnapshot(
        url = "https://example.com/",
        visibleText = "Select all the squares containing bicycles to continue."
    ))

    expectState("Main-frame network error blocks authorization", PageState.INDETERMINATE, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Account overview",
        stableForRequiredWindow = true,
        hasAuthenticatedAccountMarker = true,
        mainFrameLoadError = true
    ))
    expectState("HTTP error blocks authorization", PageState.INDETERMINATE, PageSnapshot(
        url = "https://dashboard.api-football.com/",
        visibleText = "Account overview",
        stableForRequiredWindow = true,
        hasAuthenticatedAccountMarker = true,
        httpStatusCode = 503,
        redirectCount = 2
    ))
    expectState("Empty snapshot", PageState.INDETERMINATE, PageSnapshot(url = ""))
    println("Kenny CAPTCHA Intelligence provider and false-positive regression suite: PASS")
}
