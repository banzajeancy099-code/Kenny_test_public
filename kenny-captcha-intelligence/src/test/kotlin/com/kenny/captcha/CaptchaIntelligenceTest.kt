package com.kenny.captcha

/**
 * Dependency-free smoke tests. Run with a Kotlin test harness or adapt to JUnit.
 */
object CaptchaIntelligenceTest {
    @JvmStatic
    fun main(args: Array<String>) {
        val engine = CaptchaDecisionEngine()

        val cloudflareChallenge = engine.analyze(PageSnapshot(
            url = "https://example.com/cdn-cgi/challenge-platform/",
            visibleText = "Just a moment, checking your browser",
            html = "<form id='challenge-form'></form>"
        ))
        check(cloudflareChallenge.state == PageState.CAPTCHA_ACTIVE)
        check(!cloudflareChallenge.archiveAuthorized)

        val clearanceOnly = engine.analyze(PageSnapshot(
            url = "https://dashboard.api-football.com/",
            visibleText = "Welcome",
            cookieNames = setOf("cf_clearance"),
            stableForRequiredWindow = true
        ))
        check(clearanceOnly.state == PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED)
        check(!clearanceOnly.archiveAuthorized)

        val recaptcha = engine.analyze(PageSnapshot(
            url = "https://example.com/login",
            html = "<div class='g-recaptcha'></div>"
        ))
        check(recaptcha.state == PageState.CAPTCHA_ACTIVE)
        check(!recaptcha.archiveAuthorized)

        val login = engine.analyze(PageSnapshot(
            url = "https://dashboard.api-football.com/",
            hasLoginForm = true,
            stableForRequiredWindow = true
        ))
        check(login.state == PageState.LOGIN_REQUIRED)
        check(!login.archiveAuthorized)

        val authenticated = engine.analyze(PageSnapshot(
            url = "https://dashboard.api-football.com/",
            visibleText = "Account overview",
            stableForRequiredWindow = true,
            hasAuthenticatedAccountMarker = true
        ))
        check(authenticated.state == PageState.AUTHENTICATED_DASHBOARD)
        check(authenticated.archiveAuthorized)

        println("Kenny CAPTCHA Intelligence smoke tests: PASS")
    }
}
