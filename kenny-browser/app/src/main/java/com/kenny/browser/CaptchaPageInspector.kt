package com.kenny.browser

import android.graphics.Bitmap
import android.graphics.Canvas
import android.webkit.CookieManager
import android.webkit.WebView
import com.kenny.captcha.CaptchaDecisionEngine
import com.kenny.captcha.DetectionResult
import com.kenny.captcha.PageSnapshot
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import org.json.JSONArray
import org.json.JSONObject
import org.json.JSONTokener

/**
 * Read-only bridge between Android WebView and the isolated CAPTCHA decision core.
 * It inspects DOM/text/cookie names, captures the rendered WebView for OCR, and
 * tracks page stability. Cookie values are never passed to the decision engine.
 */
internal class CaptchaPageInspector {
    data class Inspection(
        val result: DetectionResult,
        val url: String,
        val title: String,
        val html: String,
        val links: JSONArray,
        val ready: Boolean,
        val stableForRequiredWindow: Boolean
    )

    private val engine = CaptchaDecisionEngine()
    private val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
    private var lastFingerprint = ""
    private var stableSince = 0L

    fun inspect(
        web: WebView,
        mainFrameLoadError: Boolean,
        httpStatusCode: Int?,
        redirectCount: Int,
        navigationChangeCount: Int,
        resourceLoadErrorCount: Int,
        resourceHttpErrorCount: Int,
        callback: (Inspection) -> Unit
    ) {
        val script = """(function(){
          const visible=e=>{if(!e)return false;const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&Number(s.opacity||1)>0&&r.width>2&&r.height>2};
          const selectors=[
            ['cloudflare challenge','#challenge-form,#cf-challenge-running,.cf-browser-verification,#challenge-stage,#cf-wrapper,iframe[src*="challenges.cloudflare.com/cdn-cgi/challenge-platform"]'],
            ['turnstile','.cf-turnstile,iframe[src*="challenges.cloudflare.com/turnstile"]'],
            ['recaptcha','.g-recaptcha,iframe[src*="recaptcha"],[name="g-recaptcha-response"]'],
            ['hcaptcha','.h-captcha,iframe[src*="hcaptcha"],[name="h-captcha-response"]'],
            ['captcha','[id*="captcha" i],[class*="captcha" i],[data-sitekey]']
          ];
          const markers=[];
          selectors.forEach(([name,selector])=>{if([...document.querySelectorAll(selector)].some(visible))markers.push(name)});
          const body=document.body?document.body.innerText:'';
          const title=(document.title||'').trim();
          const text=(title+' '+body).replace(/\s+/g,' ').trim();
          const passwordField=[...document.querySelectorAll('input[type="password"]')].some(visible);
          const loginForm=[...document.forms].some(f=>visible(f)&&(/login|signin|auth/i.test((f.action||'')+' '+(f.id||'')+' '+(f.className||''))||!!f.querySelector('input[type="password"]')));
          const loginControl=[...document.querySelectorAll('a,button,[role="button"]')].some(e=>visible(e)&&/^(sign in|log in|login|se connecter|connexion)$/i.test((e.innerText||e.getAttribute('aria-label')||'').trim()));
          const login=passwordField||loginForm||(loginControl&&!/\b(log out|logout|sign out|déconnexion)\b/i.test(text));
          const logout=[...document.querySelectorAll('a,button,[role="button"]')].some(e=>visible(e)&&/log out|logout|sign out|déconnexion/i.test((e.innerText||e.getAttribute('aria-label')||'')));
          const accountMarker=logout||[...document.querySelectorAll('[data-user-id],[data-account-id],[aria-label*="account menu" i]')].some(visible);
          const links=[...document.querySelectorAll('a[href]')].map(a=>a.href).filter(Boolean);
          return JSON.stringify({url:location.href,title:title,text:text,html:'<!doctype html>'+document.documentElement.outerHTML,
            links:links,visibleMarkers:markers,login:login,accountMarker:accountMarker,
            ready:document.readyState==='complete'});
        })()"""
        web.evaluateJavascript(script) { value ->
            val raw = runCatching { JSONTokener(value ?: "null").nextValue() as? String ?: "{}" }.getOrDefault("{}")
            val data = runCatching { JSONObject(raw) }.getOrDefault(JSONObject())
            val url = data.optString("url", web.url.orEmpty())
            val title = data.optString("title", "")
            val text = data.optString("text", "")
            val html = data.optString("html", "")
            val markersJson = data.optJSONArray("visibleMarkers") ?: JSONArray()
            val markers = (0 until markersJson.length()).map { markersJson.optString(it) }.toSet()
            val cookieNames = CookieManager.getInstance().getCookie(url).orEmpty()
                .split(';').mapNotNull { it.trim().substringBefore('=').takeIf(String::isNotBlank) }.toSet()
            val fingerprint = listOf(url, title, text.length, markers.sorted().joinToString(","), data.optBoolean("login"), data.optBoolean("accountMarker")).joinToString("|")
            val now = System.currentTimeMillis()
            if (fingerprint != lastFingerprint) {
                lastFingerprint = fingerprint
                stableSince = now
            }
            val stable = stableSince > 0L && now - stableSince >= 1500L
            val width = web.width.coerceAtLeast(1)
            val height = web.height.coerceAtLeast(1)
            val bitmap = runCatching { Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888).also { web.draw(Canvas(it)) } }.getOrNull()
            val finish: (String) -> Unit = { ocr ->
                val snapshot = PageSnapshot(
                    url = url,
                    title = title,
                    visibleText = text,
                    html = html,
                    cookieNames = cookieNames,
                    ocrText = ocr,
                    visibleMarkers = markers,
                    stableForRequiredWindow = stable,
                    hasLoginForm = data.optBoolean("login", false),
                    hasAuthenticatedAccountMarker = data.optBoolean("accountMarker", false),
                    mainFrameLoadError = mainFrameLoadError,
                    httpStatusCode = httpStatusCode,
                    redirectCount = redirectCount,
                    navigationChangeCount = navigationChangeCount,
                    resourceLoadErrorCount = resourceLoadErrorCount,
                    resourceHttpErrorCount = resourceHttpErrorCount
                )
                callback(Inspection(
                    engine.analyze(snapshot), url, title, html,
                    data.optJSONArray("links") ?: JSONArray(), data.optBoolean("ready", false), stable
                ))
            }
            if (bitmap == null) {
                finish("")
            } else {
                recognizer.process(InputImage.fromBitmap(bitmap, 0))
                    .addOnSuccessListener { result ->
                        val ocr = result.text
                        bitmap.recycle()
                        finish(ocr)
                    }
                    .addOnFailureListener {
                        bitmap.recycle()
                        finish("")
                    }
            }
        }
    }

    fun resetStability() {
        lastFingerprint = ""
        stableSince = 0L
    }

    fun close() {
        recognizer.close()
    }
}
