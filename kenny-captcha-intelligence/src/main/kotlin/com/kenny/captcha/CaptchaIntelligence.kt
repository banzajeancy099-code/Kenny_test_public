package com.kenny.captcha

/** Standalone, read-only CAPTCHA classification core. */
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
    /** Cookie names only; never pass cookie values or tokens. */
    val cookieNames: Set<String> = emptySet(),
    /** Optional OCR text supplied by a host adapter. */
    val ocrText: String = "",
    /** Markers confirmed visible by the host adapter, not merely present in HTML. */
    val visibleMarkers: Set<String> = emptySet(),
    val stableForRequiredWindow: Boolean = false,
    val hasLoginForm: Boolean = false,
    val hasAuthenticatedAccountMarker: Boolean = false,
    val mainFrameLoadError: Boolean = false,
    val httpStatusCode: Int? = null,
    val redirectCount: Int = 0,
    val navigationChangeCount: Int = 0,
    val resourceLoadErrorCount: Int = 0,
    val resourceHttpErrorCount: Int = 0
)

data class DetectionSignal(
    val provider: Provider,
    val confidence: Double,
    val evidence: List<String>,
    val activeChallenge: Boolean,
    val suspectedChallenge: Boolean = false
)

data class DetectionResult(
    val state: PageState,
    val signals: List<DetectionSignal>,
    val confidence: Double,
    val reasons: List<String>,
    val archiveAuthorized: Boolean
)

private interface ProviderDetector {
    fun detect(page: PageSnapshot): DetectionSignal?
}

private object Patterns {
    val challengePhrases = listOf(
        Regex("attention required|checking if the site connection is secure", RegexOption.IGNORE_CASE),
        Regex("verify(ing)? (that )?you are human|human verification|security verification required|complete (the )?security verification", RegexOption.IGNORE_CASE),
        Regex("complete (the )?security check|complete (the )?verification step|verify your identity to continue|human check required", RegexOption.IGNORE_CASE),
        Regex("vérification (de sécurité|humaine)|contrôle de sécurité|prouvez que vous êtes humain", RegexOption.IGNORE_CASE),
        Regex("verificación de seguridad|comprueba que eres humano|sicherheitsüberprüfung", RegexOption.IGNORE_CASE)
    )
    val genericCaptcha = Regex("captcha challenge|solve captcha|complete captcha|verify captcha|enter the characters|select all .* squares", RegexOption.IGNORE_CASE)
    fun hasChallengeText(text: String): Boolean =
        challengePhrases.any { it.containsMatchIn(text) } || genericCaptcha.containsMatchIn(text)
    fun hasVisibleMarker(page: PageSnapshot, term: String): Boolean =
        page.visibleMarkers.any { it.contains(term, ignoreCase = true) }
}

private object CloudflareDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val html = page.html.lowercase()
        val url = page.url.lowercase()
        val text = page.visibleText + " " + page.title + " " + page.ocrText
        val evidence = mutableListOf<String>()
        val strongUrl = url.contains("/cdn-cgi/challenge-platform") || url.contains("/challenge/")
        val markup = listOf("cf-chl-", "challenges.cloudflare.com/cdn-cgi/challenge-platform", "cf-browser-verification", "challenge-form").any(html::contains)
        // "Just a moment" is common ordinary UI copy; accept it only with Cloudflare context.
        val cloudflareContext = listOf(
            "cf-chl-", "challenges.cloudflare.com/cdn-cgi/challenge-platform", "cf-browser-verification"
        ).any(html::contains) || url.contains("/cdn-cgi/challenge-platform") ||
            url.contains("/challenge/")
        val contextualCloudflarePhrase =
            Regex("just a moment|checking your browser", RegexOption.IGNORE_CASE).containsMatchIn(text) &&
                cloudflareContext
        val visible = (Patterns.hasChallengeText(text) || contextualCloudflarePhrase) && cloudflareContext
        if (strongUrl) evidence += "cloudflare_challenge_url"
        if (markup) evidence += "cloudflare_challenge_markup"
        if (visible) evidence += "cloudflare_challenge_language"
        if (page.cookieNames.any { it.equals("cf_clearance", true) }) evidence += "cf_clearance_cookie_name_present"
        if (evidence.isEmpty()) return null
        val active = strongUrl || visible || Patterns.hasVisibleMarker(page, "cloudflare challenge")
        val suspected = !active && markup
        return DetectionSignal(Provider.CLOUDFLARE, when {
            active -> 0.96
            suspected -> 0.62
            else -> 0.35
        }, evidence, active, suspected)
    }
}

private object TurnstileDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val markup = h.contains("challenges.cloudflare.com/turnstile") || h.contains("cf-turnstile")
        val visible = Patterns.hasVisibleMarker(page, "turnstile")
        if (!markup && !visible) return null
        return DetectionSignal(
            Provider.TURNSTILE,
            if (visible) 0.96 else 0.60,
            listOf(if (visible) "visible_turnstile_marker" else "turnstile_markup_only"),
            activeChallenge = visible,
            suspectedChallenge = !visible
        )
    }
}

private object GoogleCaptchaDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val markup = listOf("google.com/recaptcha", "g-recaptcha", "g-recaptcha-response", "recaptcha/api2").any(h::contains)
        val visible = Patterns.hasVisibleMarker(page, "recaptcha")
        if (!markup && !visible) return null
        return DetectionSignal(
            Provider.RECAPTCHA,
            if (visible) 0.96 else 0.60,
            listOf(if (visible) "visible_recaptcha_marker" else "recaptcha_markup_only"),
            activeChallenge = visible,
            suspectedChallenge = !visible
        )
    }
}

private object HCaptchaDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val h = page.html.lowercase()
        val markup = listOf("hcaptcha.com", "h-captcha", "h-captcha-response").any(h::contains)
        val visible = Patterns.hasVisibleMarker(page, "hcaptcha")
        if (!markup && !visible) return null
        return DetectionSignal(
            Provider.HCAPTCHA,
            if (visible) 0.96 else 0.60,
            listOf(if (visible) "visible_hcaptcha_marker" else "hcaptcha_markup_only"),
            activeChallenge = visible,
            suspectedChallenge = !visible
        )
    }
}

private object VisualTextDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val ocr = page.ocrText
        if (ocr.isBlank()) return null
        val evidence = mutableListOf<String>()
        if (Patterns.hasChallengeText(ocr)) evidence += "ocr_challenge_phrase"
        if (Regex("I am human|I'm not a robot|je ne suis pas un robot|I'm human", RegexOption.IGNORE_CASE).containsMatchIn(ocr)) {
            evidence += "ocr_human_checkbox_label"
        }
        if (evidence.isEmpty()) return null
        return DetectionSignal(Provider.GENERIC, 0.82, evidence, activeChallenge = true)
    }
}

private object UniversalSignalDetector : ProviderDetector {
    override fun detect(page: PageSnapshot): DetectionSignal? {
        val text = page.visibleText + " " + page.title
        val html = page.html.lowercase()
        val evidence = mutableListOf<String>()
        val visiblePhrase = Patterns.hasChallengeText(text)
        // Avoid treating generic account/email verification UI as a CAPTCHA.
        // Only explicit challenge-family markers can activate the universal detector.
        val visibleMarker = listOf(
            "captcha", "challenge", "turnstile", "recaptcha", "hcaptcha",
            "human verification", "human check"
        ).any { Patterns.hasVisibleMarker(page, it) }
        val markupOnly = html.contains("captcha") && (html.contains("sitekey") || html.contains("challenge"))
        if (visiblePhrase) evidence += "generic_challenge_phrase"
        if (visibleMarker) evidence += "generic_visible_dom_marker"
        if (markupOnly) evidence += "generic_captcha_markup"
        if (evidence.isEmpty()) return null
        val active = visiblePhrase || visibleMarker
        return DetectionSignal(
            Provider.GENERIC,
            if (active) 0.80 else 0.58,
            evidence,
            activeChallenge = active,
            suspectedChallenge = !active
        )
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
        val active = signals.any { it.activeChallenge }
        val suspected = signals.any { it.suspectedChallenge }
        val host = hostOf(page.url)
        val allowedHost = host != null && allowedDashboardHosts.any { host == it || host.endsWith(".$it") }
        val login = page.hasLoginForm
        val dashboardProof = allowedHost && page.hasAuthenticatedAccountMarker &&
            !login && page.stableForRequiredWindow

        // Ambiguity always blocks archiving. Passive widget markup is not labelled an active challenge.
        val state = when {
            active -> PageState.CAPTCHA_ACTIVE
            login -> PageState.LOGIN_REQUIRED
            suspected -> PageState.VERIFICATION_SUSPECTED
            page.mainFrameLoadError -> PageState.INDETERMINATE
            (page.httpStatusCode != null && page.httpStatusCode >= 400) -> PageState.INDETERMINATE
            dashboardProof -> PageState.AUTHENTICATED_DASHBOARD
            signals.any { it.provider == Provider.CLOUDFLARE && it.evidence.contains("cf_clearance_cookie_name_present") } ->
                PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED
            allowedHost && (page.stableForRequiredWindow || page.hasAuthenticatedAccountMarker) ->
                PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED
            page.url.isBlank() -> PageState.INDETERMINATE
            (page.visibleText.isNotBlank() || page.ocrText.isNotBlank()) -> PageState.NORMAL_PAGE
            else -> PageState.INDETERMINATE
        }

        val confidence = when (state) {
            PageState.CAPTCHA_ACTIVE -> signals.filter { it.activeChallenge }.maxOf { it.confidence }
            PageState.VERIFICATION_SUSPECTED -> signals.filter { it.suspectedChallenge }.maxOf { it.confidence }
            PageState.AUTHENTICATED_DASHBOARD -> 0.90
            PageState.LOGIN_REQUIRED -> 0.90
            PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED -> 0.70
            PageState.NORMAL_PAGE -> 0.65
            PageState.INDETERMINATE -> 0.20
        }
        val reasons = buildList {
            signals.forEach { addAll(it.evidence) }
            if (login) add("login_form_present")
            if (page.mainFrameLoadError) add("main_frame_load_error")
            page.httpStatusCode?.takeIf { it >= 400 }?.let { add("main_frame_http_error_" + it) }
            if (page.navigationChangeCount > 0) add("navigation_changes_" + page.navigationChangeCount)
            if (page.redirectCount > 0) add("navigation_redirects_" + page.redirectCount)
            if (page.resourceLoadErrorCount > 0) add("resource_load_errors_" + page.resourceLoadErrorCount)
            if (page.resourceHttpErrorCount > 0) add("resource_http_errors_" + page.resourceHttpErrorCount)
            if (dashboardProof) add("stable_authenticated_dashboard_proof")
            if (!allowedHost) add("host_not_in_dashboard_allowlist")
            if (signals.isEmpty()) add("no_captcha_signal_found")
        }
        return DetectionResult(
            state, signals, confidence, reasons.distinct(),
            archiveAuthorized = state == PageState.AUTHENTICATED_DASHBOARD
        )
    }

    private fun hostOf(url: String): String? = try {
        java.net.URI(url).host?.lowercase()
    } catch (_: Exception) { null }
}
