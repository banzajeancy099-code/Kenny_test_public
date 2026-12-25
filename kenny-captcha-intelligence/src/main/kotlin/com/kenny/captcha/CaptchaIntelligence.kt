package com.kenny.captcha

/**
 * Standalone, read-only CAPTCHA classification core.
 * No WebView, Android, network, cookie-value, click, or challenge-solving dependency.
 */

enum class Provider { CLOUDFLARE, TURNSTILE, RECAPTCHA, HCAPTCHA, GENERIC, UNKNOWN }
enum class PageState {
    CAPTCHA_ACTIVE,
    VERIFICATION_SUSPECTED,
    VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED,
    LOGIN_REQUIRED,
    AUTHENTICATED_DASHBOARD,
    NORMAL_PAGE,
    INDETERMINATE
}

data class PageSnapshot(
    val url: String,
    val title: String = "",
    val visibleText: String = "",
    val html: String = "",
    /** Cookie NAMES only. Never pass cookie values or tokens. */
    val cookieNames: Set<String> = emptySet(),
    /** Optional OCR text produced by a host adapter such as ML Kit. */
    val ocrText: String = "",
    val visibleMarkers: Set<String> = emptySet(),
    val stableForRequiredWindow: Boolean = false,
    val hasLoginForm: Boolean = false,
    val hasAuthenticatedAccountMarker: Boolean = false
)

data class DetectionSignal(
    val provider: Provider,
    val confidence: Double,
    val evidence: List<String>,
    val activeChallenge: Boolean
)

data class DetectionResult(
    val state: PageState,
    val signals: List<DetectionSignal>,
    val confidence: Double,
    val reasons: List<String>,
    /** This is deliberately false for every state except a verified dashboard. */
    val archiveAuthorized: Boolean
)

private interface ProviderDetector {
    fun detect(page: PageSnapshot): DetectionSignal?
}

private object TextPatterns {
    val challengePhrases = listOf(
        Regex("just a moment|attention required|checking your browser|checking if the site connection is secure", RegexOption.IGNORE_CASE),
        Regex("verify(ing)? (that )?you are human|human verification|security verification|security check", RegexOption.IGNORE_CASE),
        Regex("complete (the )?(security )?check|one more step|additional verification|browser verification", RegexOption.IGNORE_CASE),
        Regex("vérification (de sécurité|humaine)|contrôle de sécurité|prouvez que vous êtes humain", RegexOption.IGNORE_CASE),
        Regex("verificación de seguridad|comprueba que eres humano|sicherheitsüberprüfung", RegexOption.IGNORE_CASE)
    )
    val genericCaptcha = Regex("captcha challenge|solve captcha|complete captcha|verify captcha|enter the characters|select all .* squares", RegexOption.IGNORE_CASE)
    fun hasChallengeText(text: String): Boolean = challengePhrases.any { it.containsMatchIn(text) } || genericCaptcha.containsMatchIn(text)
}

private object CloudflareDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val html = page.html.lowercase()
        val url = page.url.lowercase()
        val text = page.visibleText + " " + page.title
        val evidence = mutableListOf<String>()
        if (url.contains("/cdn-cgi/challenge-platform") || url.contains("/challenge/")) evidence += "cloudflare_challenge_url"
        if (listOf("cf-chl-", "challenges.cloudflare.com", "cf-browser-verification", "challenge-form").any(html::contains)) evidence += "cloudflare_challenge_markup"
        if (page.cookieNames.any { it.equals("cf_clearance", true) }) evidence += "cf_clearance_cookie_name_present"
        if (TextPatterns.challengePhrases.any { it.containsMatchIn(text) } && (html.contains("cloudflare") || url.contains("cloudflare"))) evidence += "cloudflare_challenge_language"
        if (evidence.isEmpty()) return null
        val active = evidence.any { it != "cf_clearance_cookie_name_present" }
        return DetectionSignal(Provider.CLOUDFLARE, if (active) 0.94 else 0.35, evidence, active)
    }
}

private object TurnstileDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val e = mutableListOf<String>()
        if (h.contains("challenges.cloudflare.com/turnstile") || h.contains("cf-turnstile") || page.visibleMarkers.any { it.contains("turnstile", true) }) e += "turnstile_widget_marker"
        if (e.isEmpty()) return null
        return DetectionSignal(Provider.TURNSTILE, 0.96, e, true)
    }
}

private object GoogleCaptchaDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val e = mutableListOf<String>()
        if (listOf("google.com/recaptcha", "g-recaptcha", "g-recaptcha-response", "recaptcha/api2").any(h::contains) ||
            page.visibleMarkers.any { it.contains("recaptcha", true) }) e += "recaptcha_widget_marker"
        if (e.isEmpty()) return null
        return DetectionSignal(Provider.RECAPTCHA, 0.96, e, true)
    }
}

private object HCaptchaDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val e = mutableListOf<String>()
        if (listOf("hcaptcha.com", "h-captcha", "h-captcha-response").any(h::contains) ||
            page.visibleMarkers.any { it.contains("hcaptcha", true) }) e += "hcaptcha_widget_marker"
        if (e.isEmpty()) return null
        return DetectionSignal(Provider.HCAPTCHA, 0.96, e, true)
    }
}

private object VisualTextDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val ocr = page.ocrText
        if (ocr.isBlank()) return null
        val e = mutableListOf<String>()
        if (TextPatterns.hasChallengeText(ocr)) e += "ocr_challenge_phrase"
        if (Regex("I am human|I'm not a robot|je ne suis pas un robot|I'm human", RegexOption.IGNORE_CASE).containsMatchIn(ocr)) e += "ocr_human_checkbox_label"
        if (e.isEmpty()) return null
        return DetectionSignal(Provider.GENERIC, 0.78, e, true)
    }
}

private object UniversalSignalDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val text = page.visibleText + " " + page.title
        val html = page.html.lowercase()
        val e = mutableListOf<String>()
        if (TextPatterns.hasChallengeText(text)) e += "generic_challenge_phrase"
        if (listOf("captcha", "verification", "challenge").any { term -> page.visibleMarkers.any { it.contains(term, true) } }) e += "generic_dom_marker"
        if (html.contains("captcha") && (html.contains("sitekey") || html.contains("challenge"))) e += "generic_captcha_markup"
        if (e.isEmpty()) return null
        return DetectionSignal(Provider.GENERIC, 0.72, e, true)
    }
}

class CaptchaDecisionEngine(
    private val allowedDashboardHosts: Set<String> = setOf("dashboard.api-football.com")
) {
    private val detectors = listOf(
        CloudflareDetector, TurnstileDetector, GoogleCaptchaDetector,
        HCaptchaDetector, VisualTextDetector, UniversalSignalDetector
    )

    fun analyze(page: PageSnapshot): DetectionResult {
        val signals = detectors.mapNotNull { it.detect(page) }
        val active = signals.filter { it.activeChallenge }
        val urlHost = hostOf(page.url)
        val isAllowedHost = urlHost != null && allowedDashboardHosts.any { urlHost == it || urlHost.endsWith(".$it") }
        val hasLogin = page.hasLoginForm
        val dashboardProof = isAllowedHost &&
            page.hasAuthenticatedAccountMarker &&
            !hasLogin &&
            page.stableForRequiredWindow

        val state = when {
            active.isNotEmpty() -> PageState.CAPTCHA_ACTIVE
            hasLogin -> PageState.LOGIN_REQUIRED
            dashboardProof -> PageState.AUTHENTICATED_DASHBOARD
            signals.any { it.provider == Provider.CLOUDFLARE && it.evidence.contains("cf_clearance_cookie_name_present") } ->
                PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED
            isAllowedHost && page.stableForRequiredWindow ->
                PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED
            page.url.isBlank() -> PageState.INDETERMINATE
            page.visibleText.isNotBlank() -> PageState.NORMAL_PAGE
            else -> PageState.INDETERMINATE
        }

        val confidence = when (state) {
            PageState.CAPTCHA_ACTIVE -> active.maxOf { it.confidence }
            PageState.VERIFICATION_SUSPECTED -> 0.60
            PageState.AUTHENTICATED_DASHBOARD -> 0.90
            PageState.LOGIN_REQUIRED -> 0.90
            PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED -> 0.70
            PageState.NORMAL_PAGE -> 0.65
            PageState.INDETERMINATE -> 0.20
        }
        val reasons = buildList {
            signals.forEach { addAll(it.evidence) }
            if (hasLogin) add("login_form_present")
            if (dashboardProof) add("stable_authenticated_dashboard_proof")
            if (!isAllowedHost) add("host_not_in_dashboard_allowlist")
            if (signals.isEmpty()) add("no_captcha_signal_found")
        }
        return DetectionResult(
            state = state,
            signals = signals,
            confidence = confidence,
            reasons = reasons.distinct(),
            archiveAuthorized = state == PageState.AUTHENTICATED_DASHBOARD
        )
    }

    private fun hostOf(url: String): String? = try {
        java.net.URI(url).host?.lowercase()
    } catch (_: Exception) { null }
}
