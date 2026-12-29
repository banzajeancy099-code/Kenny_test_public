package com.kenny.webexplorer

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.Manifest
import android.content.Context
import android.content.ComponentName
import android.provider.Settings
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.Build
import android.util.Log
import android.os.Environment
import android.content.ContentValues
import android.provider.MediaStore
import android.webkit.*
import android.widget.*
import android.view.ViewGroup
import android.view.View
import android.widget.FrameLayout
import org.json.JSONObject
import org.json.JSONArray
import java.io.*
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.Future
import java.util.concurrent.Executors
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

class MainActivity : Activity() {
    companion object {
        const val EXTRA_START_URL = "com.kenny.webexplorer.START_URL"
        const val EXTRA_USER_APPROVED = "com.kenny.webexplorer.USER_APPROVED"
        const val EXTRA_CAPTURE_MODE = "com.kenny.webexplorer.CAPTURE_MODE"
        const val EXTRA_MANUAL_CHECK = "com.kenny.webexplorer.MANUAL_CHECK"
        private const val NOTIFICATION_CHANNEL = "kenny_explorer_status"
        private const val NOTIFICATION_ID = 7301
    }
    private lateinit var web: WebView
    private lateinit var webContainer: FrameLayout
    private lateinit var explorerWebViewClient: WebViewClient
    private lateinit var explorerWebChromeClient: WebChromeClient
    private val previousTabs = ArrayDeque<WebView>()
    private lateinit var status: TextView
    private lateinit var urlInput: EditText
    private lateinit var resumeButton: Button
    private var currentUrl = ""
    private val mainHandler = Handler(Looper.getMainLooper())
    private var waitingForHuman = false
    private var dashboardReady = false
    private var dashboardStableChecks = 0
    private var captureOnlyCurrentPage = false
    private var challengeDetected = false
    private var clearVerificationChecks = 0
    private var verificationAttempts = 0
    private val maxVerificationAttempts = 1200
    private var pageCheckToken = 0
    private var mainFrameHttpStatus: Int? = null
    private var capturedCount = 0
    private val attempted = linkedSetOf<String>()
    private val visited = linkedSetOf<String>()
    private val queue = ArrayDeque<String>()
    private val files = java.util.Collections.synchronizedMap(linkedMapOf<String, ByteArray>())
    private val assetPaths = java.util.Collections.synchronizedMap(linkedMapOf<String, String>())
    private val downloads = CopyOnWriteArrayList<Future<*>>()
    private val executor = Executors.newFixedThreadPool(3)
    private var running = false
    private var pageLimit = 500
    private var originHost = ""
    private var archivePromptShown = false
    private var activationDialog: android.app.AlertDialog? = null
    private val captureControlsReceiver = object : android.content.BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) { showCaptureControls() }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(16,16,16,16) }
        urlInput = EditText(this).apply { hint = "https://exemple.com"; setSingleLine(true) }
        val start = Button(this).apply { text = "Démarrer l'exploration"; setOnClickListener { begin() } }
        val stop = Button(this).apply { text = "Arrêter et enregistrer le ZIP"; setOnClickListener { stopAndAskArchiveName() } }
        resumeButton = Button(this).apply { text = "Vérifier à nouveau"; isEnabled = false; visibility = View.GONE; setOnClickListener { if (waitingForHuman) { clearVerificationChecks = 0; verificationAttempts = 0; status.text = "Nouvelle vérification de l’accès…"; pollHumanVerification() } } }
        status = TextView(this).apply { text = "Prêt — archivez uniquement les sites que vous êtes autorisé à explorer." }
        web = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            settings.allowFileAccess = false
            // Garder les cookies de première et de troisième partie dans le même WebView.
            // Certains contrôles Cloudflare/Turnstile s'appuient sur des ressources intégrées.
            CookieManager.getInstance().setAcceptCookie(true)
            CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)
            explorerWebViewClient = object : WebViewClient() {
                override fun onPageStarted(view: WebView?, url: String?, favicon: android.graphics.Bitmap?) {
                    if (url != null) {
                        currentUrl = url
                        mainFrameHttpStatus = null
                        dashboardStableChecks = 0
                        pageCheckToken++
                        Log.i("KennyNav", "PAGE_START url=$url token=$pageCheckToken running=$running waiting=$waitingForHuman")
                    }
                }

                override fun onPageFinished(view: WebView?, url: String?) {
                    if (!running || view == null || url == null) return
                    currentUrl = url
                    // Persister les cookies du WebView après chaque navigation terminée.
                    CookieManager.getInstance().flush()
                    val token = pageCheckToken
                    // onPageFinished ne garantit pas que le DOM visible est à jour.
                    view.postVisualStateCallback(token.toLong(), object : WebView.VisualStateCallback() {
                        override fun onComplete(requestId: Long) {
                            mainHandler.postDelayed({
                                if (running && token == pageCheckToken && currentUrl == url) {
                                    checkPageBeforeCapture(url, token)
                                }
                            }, 900)
                        }
                    })
                }

                override fun onReceivedHttpError(
                    view: WebView?,
                    request: WebResourceRequest?,
                    errorResponse: WebResourceResponse?
                ) {
                    // Les erreurs d'images/iframes ne doivent pas bloquer la page.
                    if (request?.isForMainFrame == true && errorResponse != null) {
                        mainFrameHttpStatus = errorResponse.statusCode
                    }
                }

                override fun onReceivedError(
                    view: WebView?,
                    request: WebResourceRequest?,
                    error: WebResourceError?
                ) {
                    if (request?.isForMainFrame == true && error != null) {
                        mainFrameHttpStatus = -error.errorCode
                    }
                }
            }
            settings.javaScriptCanOpenWindowsAutomatically = true
            settings.setSupportMultipleWindows(true)
        }
        web.webViewClient = explorerWebViewClient
        explorerWebChromeClient = object : WebChromeClient() {
            override fun onCreateWindow(view: WebView?, isDialog: Boolean, isUserGesture: Boolean, resultMsg: android.os.Message?): Boolean {
                if (resultMsg == null || !isUserGesture) return false
                val popup = WebView(this@MainActivity)
                popup.settings.javaScriptEnabled = true
                popup.settings.domStorageEnabled = true
                popup.settings.loadsImagesAutomatically = true
                popup.settings.javaScriptCanOpenWindowsAutomatically = true
                popup.settings.setSupportMultipleWindows(true)
                popup.settings.allowFileAccess = false
                CookieManager.getInstance().setAcceptCookie(true)
                CookieManager.getInstance().setAcceptThirdPartyCookies(popup, true)
                popup.webViewClient = explorerWebViewClient
                popup.webChromeClient = explorerWebChromeClient
                web.visibility = View.GONE
                previousTabs.addLast(web)
                webContainer.addView(popup, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
                web = popup
                val transport = resultMsg.obj as WebView.WebViewTransport
                transport.webView = popup
                resultMsg.sendToTarget()
                status.text = "Nouvel onglet demandé par le site."
                return true
            }

            override fun onCloseWindow(window: WebView?) {
                if (window != null) closePopupTab(window)
            }
        }
        web.webChromeClient = explorerWebChromeClient
        webContainer = FrameLayout(this)
        webContainer.addView(web, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.addView(urlInput); root.addView(start); root.addView(stop); root.addView(resumeButton); root.addView(status)
        root.addView(webContainer, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        setContentView(root)
        val controlsFilter = android.content.IntentFilter(ExplorerAccessibilityService.ACTION_CAPTURE_CONTROLS)
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(captureControlsReceiver, controlsFilter, Context.RECEIVER_NOT_EXPORTED)
        else {
            @Suppress("DEPRECATION")
            registerReceiver(captureControlsReceiver, controlsFilter)
        }
        createNotificationChannel()
        checkAccessibilityActivation()
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7302)
        }
        handleIncomingIntent(intent)
    }

    private fun closePopupTab(target: WebView) {
        if (target === web) {
            webContainer.removeView(target)
            target.stopLoading()
            target.destroy()
            if (previousTabs.isNotEmpty()) {
                web = previousTabs.removeLast()
                web.visibility = View.VISIBLE
                status.text = "Retour à l'onglet précédent."
            }
        } else {
            webContainer.removeView(target)
            target.stopLoading()
            target.destroy()
            previousTabs.remove(target)
        }
    }

    override fun onBackPressed() {
        if (::web.isInitialized && web.canGoBack()) {
            web.goBack()
        } else if (previousTabs.isNotEmpty()) {
            closePopupTab(web)
        } else {
            super.onBackPressed()
        }
    }

    override fun onNewIntent(incoming: Intent) {
        super.onNewIntent(incoming)
        handleIncomingIntent(incoming)
    }

    private fun handleIncomingIntent(incoming: Intent) {
        val manualCheck = incoming.getBooleanExtra(EXTRA_MANUAL_CHECK, false)
        val sharedUrl = incoming.getStringExtra(EXTRA_START_URL)
        if (manualCheck) {
            if (!sharedUrl.isNullOrBlank()) {
                urlInput.setText(sharedUrl)
                if (::web.isInitialized && web.url != sharedUrl && waitingForHuman) web.loadUrl(sharedUrl)
            }
            status.text = "Vérification manuelle requise. Termine le contrôle sur cette page ; Kenny reprendra automatiquement après validation."
            return
        }
        val approved = incoming.getBooleanExtra(EXTRA_USER_APPROVED, false)
        if (approved && !sharedUrl.isNullOrBlank()) {
            captureOnlyCurrentPage = incoming.getStringExtra(EXTRA_CAPTURE_MODE) == "page"
            pageLimit = if (captureOnlyCurrentPage) 1 else 500
            urlInput.setText(sharedUrl)
            status.text = "URL reçue. Kenny archive les pages accessibles et attend uniquement si une vérification humaine est nécessaire."
            mainHandler.postDelayed({ if (!isFinishing) begin() }, 350)
        }
    }

    override fun onResume() {
        super.onResume()
        checkAccessibilityActivation()
    }

    private fun checkAccessibilityActivation() {
        val enabledServices = Settings.Secure.getString(
            contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ).orEmpty()
        val expected = ComponentName(this, ExplorerAccessibilityService::class.java)
        val enabled = enabledServices.split(':').any { entry ->
            ComponentName.unflattenFromString(entry) == expected
        }
        if (enabled) {
            activationDialog?.dismiss()
            activationDialog = null
            return
        }
        if (isFinishing || activationDialog?.isShowing == true) return
        activationDialog = android.app.AlertDialog.Builder(this)
            .setTitle("Activer le bouton flottant Kenny")
            .setMessage("Le bouton bleu Kenny est désactivé. Appuie sur « Activer », puis sélectionne Kenny Web Explorer dans les services d'accessibilité Android et autorise-le. Reviens ensuite dans Kenny : le bouton apparaîtra.")
            .setPositiveButton("Activer") { _, _ ->
                runCatching { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
                    .onFailure { Toast.makeText(this, "Impossible d’ouvrir les paramètres Android.", Toast.LENGTH_LONG).show() }
            }
            .setNegativeButton("Plus tard", null)
            .create()
        activationDialog?.show()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(NOTIFICATION_CHANNEL, "Kenny Web Explorer", NotificationManager.IMPORTANCE_DEFAULT)
            channel.description = "Progression de collecte et alertes CAPTCHA"
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun showStatusNotification(title: String, message: String, ongoing: Boolean = false) {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val builder = if (Build.VERSION.SDK_INT >= 26) {
            Notification.Builder(this, NOTIFICATION_CHANNEL)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        val openIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(EXTRA_MANUAL_CHECK, true)
            putExtra(EXTRA_START_URL, currentUrl)
        }
        val pendingFlags = if (Build.VERSION.SDK_INT >= 23) android.app.PendingIntent.FLAG_UPDATE_CURRENT or android.app.PendingIntent.FLAG_IMMUTABLE else android.app.PendingIntent.FLAG_UPDATE_CURRENT
        val openApp = android.app.PendingIntent.getActivity(this, NOTIFICATION_ID, openIntent, pendingFlags)
        val notification = builder.setSmallIcon(android.R.drawable.stat_sys_download)
            .setContentIntent(openApp)
            .setContentTitle(title)
            .setContentText(message)
            .setStyle(Notification.BigTextStyle().bigText(message))
            .setOngoing(ongoing)
            .setAutoCancel(!ongoing)
            .build()
        (getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).notify(NOTIFICATION_ID, notification)
    }

    private fun clearStatusNotification() {
        (getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).cancel(NOTIFICATION_ID)
    }


    private fun showCaptureControls() {
        if (!running && !waitingForHuman && !dashboardReady) {
            Toast.makeText(this, "Aucune collecte active.", Toast.LENGTH_SHORT).show()
            ExplorerAccessibilityService.updateFloatingProgress(0, 0)
            return
        }
        val message = if (waitingForHuman) {
            "Kenny attend la validation manuelle du site et sa redirection vers le Dashboard. Pages enregistrées : $capturedCount."
        } else "Pages enregistrées : $capturedCount. Kenny explore le site."
        val choices = if (waitingForHuman) arrayOf("Laisser Kenny attendre", "Arrêter et enregistrer le ZIP", "Annuler la collecte")
            else arrayOf("Voir la progression", "Arrêter et enregistrer le ZIP", "Annuler la collecte")
        android.app.AlertDialog.Builder(this).setTitle("Commandes Kenny").setMessage(message)
            .setItems(choices) { _, which ->
                when (which) {
                    0 -> Toast.makeText(this, if (waitingForHuman) "Kenny continue d’attendre le Dashboard." else "Collecte toujours active.", Toast.LENGTH_SHORT).show()
                    1 -> stopAndAskArchiveName()
                    2 -> cancelCapture()
                }
            }.setNegativeButton("Fermer", null).show()
    }

    private fun cancelCapture() {
        running = false
        waitingForHuman = false
        challengeDetected = false
        dashboardReady = false
        archivePromptShown = false
        queue.clear()
        mainHandler.removeCallbacksAndMessages(null)
        ExplorerAccessibilityService.updateFloatingProgress(0, 0)
        clearStatusNotification()
        status.text = "Collecte annulée. Aucun ZIP créé."
    }

    private fun stopAndAskArchiveName() {
        running = false
        waitingForHuman = false
        challengeDetected = false
        mainHandler.removeCallbacksAndMessages(null)
        askArchiveName()
    }

    private fun askArchiveName() {
        if (archivePromptShown || isFinishing) return
        archivePromptShown = true
        val count = synchronized(files) { files.size }
        if (count == 0) {
            archivePromptShown = false
            ExplorerAccessibilityService.updateFloatingProgress(0, 0)
            status.text = "Aucune page n’a été enregistrée : aucun ZIP à créer."
            return
        }
        val nameInput = EditText(this).apply { setSingleLine(true); setText("kenny_archive"); selectAll(); hint = "Nom du fichier" }
        android.app.AlertDialog.Builder(this).setTitle("Nommer l’archive ZIP")
            .setMessage("$capturedCount page(s) enregistrée(s). Choisis le nom du fichier.")
            .setView(nameInput)
            .setPositiveButton("Enregistrer") { _, _ ->
                val safe = nameInput.text.toString().trim().replace(Regex("[^A-Za-z0-9._-]"), "_").trim('.', '_').take(70)
                if (safe.isBlank()) {
                    archivePromptShown = false
                    Toast.makeText(this, "Nom de fichier invalide.", Toast.LENGTH_SHORT).show()
                    askArchiveName()
                } else exportZip(if (safe.endsWith(".zip", true)) safe else "$safe.zip")
            }
            .setNegativeButton("Annuler") { _, _ ->
                archivePromptShown = false
                ExplorerAccessibilityService.updateFloatingProgress(0, 0)
                status.text = "Archive non enregistrée. Les données capturées restent en mémoire tant que Kenny reste ouvert."
            }.show()
    }

    private fun begin() {
        archivePromptShown = false
        val raw = urlInput.text.toString().trim()
        val parsed = runCatching { URL(if (raw.startsWith("https://")) raw else "https://$raw") }.getOrNull()
        if (parsed == null || parsed.protocol != "https") { status.text = "Adresse HTTPS invalide."; return }
        attempted.clear(); visited.clear(); queue.clear(); files.clear(); assetPaths.clear(); downloads.clear()
        capturedCount = 0
        dashboardReady = false
        dashboardStableChecks = 0
        pageLimit = if (captureOnlyCurrentPage) 1 else 500
        ExplorerAccessibilityService.updateFloatingProgress(0, pageLimit)
        mainFrameHttpStatus = null
        waitingForHuman = false
        challengeDetected = false
        clearVerificationChecks = 0
        originHost = parsed.host.lowercase()
        queue.add(normalizePageUrl(parsed.toString())); running = true
        status.text = "Exploration lancée. Kenny archive les pages accessibles ; une vérification humaine ne sera demandée que si le site bloque réellement l’accès."
        loadNext()
    }

    private fun loadNext() {
        if (!running || waitingForHuman || challengeDetected) {
            Log.w("KennyNav", "NAVIGATION_BLOCKED running=$running waiting=$waitingForHuman challenge=$challengeDetected url=$currentUrl")
            return
        }
        if (queue.isEmpty() || capturedCount >= pageLimit) {
            running = false
            ExplorerAccessibilityService.updateFloatingProgress(capturedCount, pageLimit)
            status.text = "Exploration terminée : ${capturedCount} pages enregistrées."
            askArchiveName(); return
        }
        val next = queue.removeFirst()
        val normalizedNext = normalizePageUrl(next)
        if (normalizedNext in attempted || normalizedNext in visited) { loadNext(); return }
        attempted.add(normalizedNext)
        currentUrl = next
        Log.i("KennyNav", "OPEN_LINK url=$next queueRemaining=${queue.size}")
        mainFrameHttpStatus = null
        web.loadUrl(next)
    }

    // Détection prudente : un widget Turnstile, son iframe, son champ caché
    // ou le script JS Detections ne prouvent PAS qu'un challenge bloque encore.
    private fun pageInspectionScript(): String = """(function(){
      const title=(document.title||'').trim().toLowerCase();
      const body=(document.body?document.body.innerText:'').trim();
      const lower=body.toLowerCase();
      const visible=(el)=>{
        if(!el) return false;
        const st=getComputedStyle(el), r=el.getBoundingClientRect();
        return st.display!=='none' && st.visibility!=='hidden' &&
          Number(st.opacity||1)>0 && r.width>0 && r.height>0;
      };
      const blockingSelectors=[
        '#challenge-form','#cf-challenge-running','.cf-browser-verification',
        '#challenge-stage','#cf-wrapper','#challenge-spinner',
        'form[action*="challenge"]',
        '[id*="captcha" i]','[class*="captcha" i]',
        '.cf-turnstile','[data-sitekey]',
        'iframe[src*="challenges.cloudflare.com"]',
        'iframe[title*="challenge" i]','iframe[title*="captcha" i]'
      ];
      const visibleBlocker=blockingSelectors.some(sel=>
        [...document.querySelectorAll(sel)].some(visible));
      const challengeTitle=/^(just a moment|attention required|security verification|checking your browser)(\s|$)/i.test(title);
      const challengeLead=/^(checking your browser|verify you are human|performing security verification|complete the security check|one more step)/i.test(lower);
      const challengePath=/\/cdn-cgi\/challenge-platform\//i.test(location.pathname);
      const blocked=visibleBlocker || challengeTitle || challengeLead || challengePath;
      const dashboardHost=/(^|[.-])(dashboard|dash)([.-]|$)/i.test(location.hostname) && !/(login|signin|sign-in|auth|register)/i.test(location.pathname);
      const dashboardUrl=dashboardHost || /(^|\/)(dashboard|dash|panel|console)(\/|$)/i.test(location.pathname) || (/(^|\/)account(\/|$)/i.test(location.pathname) && !/(login|signin|sign-in|auth|register)/i.test(location.pathname));
      const dashboardText=/\b(dashboard|tableau de bord|account overview|mon compte|my account)\b/i.test(title+' '+body);
      const signedInControl=[...document.querySelectorAll('a,button,[role="button"]')].some(el=>/log out|logout|sign out|déconnexion/i.test((el.innerText||el.getAttribute('aria-label')||'').trim()));
      const dashboard=dashboardUrl || (dashboardText && signedInControl);
      const text=body;
      return JSON.stringify({
        blocked, visibleBlocker, challengeTitle, challengeLead, challengePath, dashboard,
        ready:document.readyState==='complete',
        length:text.trim().length,
        url:location.href, title:document.title, text,
        html:'<!doctype html>'+document.documentElement.outerHTML,
        links:[...document.querySelectorAll('a[href]')].map(a=>a.href),
        images:[...document.images].map(i=>i.currentSrc||i.src).filter(Boolean)
      });
    })();"""

    private fun isAllowedPageUrl(value: String): Boolean {
        return runCatching {
            val u = URL(value)
            val host = u.host.lowercase()
            val rootHost = originHost.removePrefix("www.")
            u.protocol.equals("https", true) &&
                (host == rootHost || host.endsWith(".$rootHost"))
        }.getOrDefault(false)
    }

    private fun normalizePageUrl(value: String): String {
        return runCatching {
            val uri = java.net.URI(value)
            val rawPath = uri.path.orEmpty()
            val path = if (rawPath.length > 1) rawPath.trimEnd('/') else rawPath
            java.net.URI(uri.scheme, uri.userInfo, uri.host, uri.port, path, uri.query, null).toASCIIString()
        }.getOrDefault(value)
    }

    private fun capture(url: String) {
        if (!running || waitingForHuman || challengeDetected) {
            Log.w("KennyNav", "CAPTURE_BLOCKED url=$url running=$running waiting=$waitingForHuman challenge=$challengeDetected")
            return
        }
        web.evaluateJavascript(pageInspectionScript()) { encoded ->
            try {
                if (!running || waitingForHuman || challengeDetected) {
                    Log.w("KennyNav", "CAPTURE_CALLBACK_IGNORED url=$url running=$running waiting=$waitingForHuman challenge=$challengeDetected")
                    return@evaluateJavascript
                }
                val payload = org.json.JSONTokener(encoded).nextValue() as? String ?: ""
                val data = JSONObject(payload)
                val actualUrl = data.optString("url", url).ifBlank { url }
                val mainStatus = mainFrameHttpStatus
                Log.i("KennyNav", "PAGE_INSPECTION url=$actualUrl blocked=${data.optBoolean("blocked", true)} ready=${data.optBoolean("ready", false)} length=${data.optInt("length")} http=$mainStatus")
                if (!isAllowedPageUrl(actualUrl) ||
                    data.optBoolean("blocked", true) ||
                    !data.optBoolean("ready", false) ||
                    data.optInt("length") <= 30 ||
                    (mainStatus != null && mainStatus < 0)) {
                    pauseForHumanVerification(actualUrl)
                    return@evaluateJavascript
                }
                if (mainStatus != null && mainStatus >= 400) {
                    pauseForHumanVerification(actualUrl)
                    return@evaluateJavascript
                }
                val normalizedActualUrl = normalizePageUrl(actualUrl)
                if (normalizedActualUrl in visited) {
                    waitingForHuman = false
                    runOnUiThread { resumeButton.isEnabled = false }
                    loadNext()
                    return@evaluateJavascript
                }
                visited.add(normalizedActualUrl)
                capturedCount++
                ExplorerAccessibilityService.updateFloatingProgress(capturedCount, pageLimit)
                val n = capturedCount.toString().padStart(4, '0')
                val title = data.optString("title")
                val text = data.optString("text")
                files["pages/$n.txt"] = text.toByteArray(Charsets.UTF_8)
                files["pages/$n.html"] = data.optString("html").toByteArray(Charsets.UTF_8)
                files["pages/$n.json"] = JSONObject().put("url", actualUrl).put("title", title).toString(2).toByteArray()
                val links = data.optJSONArray("links") ?: JSONArray()
                for (i in 0 until links.length()) {
                    val candidate = links.optString(i)
                    val normalizedCandidate = normalizePageUrl(candidate)
                    if (isAllowedPageUrl(candidate) &&
                        normalizedCandidate !in attempted && normalizedCandidate !in visited &&
                        queue.none { normalizePageUrl(it) == normalizedCandidate }) queue.add(normalizedCandidate)
                }
                val images = data.optJSONArray("images") ?: JSONArray()
                for (i in 0 until minOf(images.length(), 20)) {
                    val imageUrl = images.optString(i)
                    if (imageUrl.startsWith("https://")) downloads.add(executor.submit { fetchImage(imageUrl, n, i) })
                }
                currentUrl = actualUrl
                waitingForHuman = false
                challengeDetected = false
                runOnUiThread { resumeButton.isEnabled = false }
                status.text = "Archivage en cours. Le compteur détaillé reste dans le bouton flottant."
                loadNext()
            } catch (e: Exception) {
                pauseForHumanVerification(web.url ?: currentUrl)
            }
        }
    }

    private fun pauseForHumanVerification(url: String) {
        currentUrl = url
        running = false
        dashboardReady = false
        dashboardStableChecks = 0
        waitingForHuman = true
        challengeDetected = true
        clearVerificationChecks = 0
        verificationAttempts = 0
        Log.w("KennyNav", "HUMAN_CHECK_REQUIRED url=$url")
        val clearancePresent = runCatching {
            CookieManager.getInstance().getCookie(url).orEmpty()
                .split(";").any { it.trim().substringBefore("=") == "cf_clearance" }
        }.getOrDefault(false)
        val cookieDiagnostic = if (clearancePresent) {
            "Cookie cf_clearance détecté pour ce site."
        } else {
            "Cookie cf_clearance absent pour ce site (ou non utilisé par ce site)."
        }
        runOnUiThread {
            resumeButton.isEnabled = false
            status.text = "Intervention nécessaire : ouvre Kenny Browser et résous manuellement le contrôle affiché par le site. Kenny reprendra automatiquement l’archivage après validation. $cookieDiagnostic Les pages déjà enregistrées sont conservées."
            showStatusNotification("Kenny : intervention nécessaire", "Ouvre Kenny Browser pour résoudre le contrôle manuel. L’archivage reprendra ensuite.", false)
            mainHandler.postDelayed({ if (waitingForHuman && !isFinishing) pollHumanVerification() }, 2500)
        }
        // Aucun clic, reload ou contournement du défi. Le contrôle est résolu par l’utilisateur.
        // Kenny vérifie ensuite passivement l’état de la page et attend le Dashboard.
    }

    private fun checkPageBeforeCapture(url: String, token: Int) {
        if (!running || isFinishing || token != pageCheckToken) return
        web.evaluateJavascript(pageInspectionScript()) { value ->
            if (!running || token != pageCheckToken) return@evaluateJavascript
            val json = parseCheckResult(value)
            val observed = json.optString("url", url)
            if (!isAllowedPageUrl(observed) ||
                json.optBoolean("blocked", true) ||
                (mainFrameHttpStatus != null && mainFrameHttpStatus!! < 0)) {
                pauseForHumanVerification(observed)
            } else if (mainFrameHttpStatus != null && mainFrameHttpStatus!! >= 400) {
                pauseForHumanVerification(observed)
            } else if (json.optBoolean("ready", false) && json.optInt("length") > 30) {
                dashboardStableChecks++
                if (dashboardStableChecks >= 2) {
                    dashboardStableChecks = 0
                    if (!dashboardReady) {
                        dashboardReady = true
                        status.text = "Dashboard détecté et stable. Kenny peut maintenant commencer l'exploration."
                    }
                    clearVerificationChecks = 0
                    capture(observed)
                } else {
                    mainHandler.postDelayed({ checkPageBeforeCapture(url, token) }, 1800)
                }
            } else if (json.optBoolean("ready", false) && json.optInt("length") > 30) {
                dashboardStableChecks = 0
                dashboardReady = true
                status.text = "Page accessible. Archivage en cours…"
                mainHandler.postDelayed({ checkPageBeforeCapture(url, token) }, 2500)
            } else {
                clearVerificationChecks = 0
                mainHandler.postDelayed({ checkPageBeforeCapture(url, token) }, 1800)
            }
        }
    }

    private fun parseCheckResult(value: String?): JSONObject {
        return runCatching {
            val decoded = org.json.JSONTokener(value ?: "null").nextValue() as? String ?: "{}"
            JSONObject(decoded)
        }.getOrDefault(JSONObject())
    }

    // Après résolution humaine, attendre plusieurs états propres et un rendu stable.
    private fun pollHumanVerification() {
        if (!waitingForHuman || isFinishing) return
        if (verificationAttempts >= maxVerificationAttempts) {
            runOnUiThread {
                resumeButton.isEnabled = true
                resumeButton.visibility = View.VISIBLE
                status.text = "Toujours en attente de la vérification du site. Termine le contrôle dans Kenny ; l’archivage reprendra automatiquement."
                showStatusNotification("Vérification non concluante", "La collecte reste en pause.", false)
            }
            Log.w("KennyNav", "VERIFY_LIMIT_REACHED url=$currentUrl")
            return
        }
        mainHandler.postDelayed({
            if (!waitingForHuman || isFinishing) return@postDelayed
            web.evaluateJavascript(pageInspectionScript()) { value ->
                if (!waitingForHuman || isFinishing) return@evaluateJavascript
                val json = parseCheckResult(value)
                val observedUrl = json.optString("url")
                val statusCode = mainFrameHttpStatus
                verificationAttempts++
                Log.i("KennyNav", "MANUAL_RECHECK attempt=$verificationAttempts url=$observedUrl blocked=${json.optBoolean("blocked", true)} ready=${json.optBoolean("ready", false)} length=${json.optInt("length")} http=$statusCode")
                val clean = isAllowedPageUrl(observedUrl) &&
                    !json.optBoolean("blocked", true) &&
                    json.optBoolean("ready", false) &&
                    json.optInt("length") > 30 &&
                    (statusCode == null || statusCode in 200..399)
                if (!clean) {
                    clearVerificationChecks = 0
                    pollHumanVerification()
                } else {
                    currentUrl = observedUrl
                    clearVerificationChecks++
                    if (clearVerificationChecks >= 4) {
                        waitingForHuman = false
                        challengeDetected = false
                        clearVerificationChecks = 0
                        running = true
                        resumeButton.isEnabled = false
                        resumeButton.visibility = View.GONE
                        dashboardReady = true
                        status.text = "Accès confirmé après vérification. Reprise automatique de l’archivage…"
                        Log.i("KennyNav", "ACCESS_CONFIRMED_AFTER_USER_ACTION url=$observedUrl")
                        clearStatusNotification()
                        capture(observedUrl)
                    } else {
                        pollHumanVerification()
                    }
                }
            }
        }, 2500)
    }

    private fun fetchImage(address: String, page: String, index: Int) {
        try {
            val conn = URL(address).openConnection() as HttpURLConnection
            conn.connectTimeout = 7000; conn.readTimeout = 9000
            conn.instanceFollowRedirects = true
            // Les images sont une récupération facultative hors WebView :
            // elles ne participent jamais à la décision CAPTCHA/accès.
            conn.setRequestProperty("User-Agent", "KennyWebExplorer/0.1")
            if (conn.responseCode == 200 && (conn.contentLengthLong in 0..8_000_000 || conn.contentLengthLong == -1L)) {
                val bytes = conn.inputStream.use { input ->
                    val buffer = ByteArrayOutputStream()
                    val chunk = ByteArray(8192)
                    var total = 0
                    while (total <= 8_000_000) {
                        val count = input.read(chunk, 0, minOf(chunk.size, 8_000_001 - total))
                        if (count < 0) break
                        buffer.write(chunk, 0, count); total += count
                    }
                    buffer.toByteArray()
                }
                if (bytes.size <= 8_000_000) {
                    val ext = when (conn.contentType?.substringBefore(';')?.lowercase()) {
                        "image/png" -> "png"; "image/webp" -> "webp"; "image/gif" -> "gif"; "image/jpeg" -> "jpg"; else -> null
                    }
                    if (ext != null) {
                        val localPath = "images/${page}_${index}.$ext"
                        files[localPath] = bytes
                        assetPaths[address] = localPath
                    }
                }
            }
            conn.disconnect()
        } catch (_: Exception) { }
    }

    private fun exportZip(fileName: String) {
        Thread {
            var downloadUri: android.net.Uri? = null
            try {
                downloads.forEach { runCatching { it.get() } }
                val snapshot = synchronized(files) { files.toMap() }
                val assetsSnapshot = synchronized(assetPaths) { assetPaths.toMap() }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val values = ContentValues().apply {
                        put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                        put(MediaStore.MediaColumns.MIME_TYPE, "application/zip")
                        put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
                        put(MediaStore.MediaColumns.IS_PENDING, 1)
                    }
                    downloadUri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                        ?: throw IOException("Impossible de créer le fichier dans Téléchargements")
                    contentResolver.openOutputStream(downloadUri!!)?.use { raw ->
                        ZipOutputStream(BufferedOutputStream(raw)).use { zip -> writeZipContents(zip, snapshot, assetsSnapshot) }
                    } ?: throw IOException("Impossible d'écrire le ZIP")
                    val published = ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }
                    contentResolver.update(downloadUri!!, published, null, null)
                    runOnUiThread { status.text = "ZIP enregistré dans Téléchargements/$fileName • ${snapshot.size} fichiers"; ExplorerAccessibilityService.updateFloatingProgress(0, 0); archivePromptShown = false; clearStatusNotification() }
                } else {
                    val out = File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), fileName)
                    out.parentFile?.mkdirs()
                    FileOutputStream(out).use { raw ->
                        ZipOutputStream(BufferedOutputStream(raw)).use { zip -> writeZipContents(zip, snapshot, assetsSnapshot) }
                    }
                    runOnUiThread { status.text = "ZIP créé : ${out.absolutePath} • ${snapshot.size} fichiers"; ExplorerAccessibilityService.updateFloatingProgress(0, 0) }
                }
            } catch (e: Exception) {
                if (downloadUri != null) runCatching { contentResolver.delete(downloadUri!!, null, null) }
                runOnUiThread { status.text = "Erreur ZIP : ${e.message}" }
            }
        }.start()
    }

    private fun writeZipContents(zip: ZipOutputStream, snapshot: Map<String, ByteArray>, assets: Map<String, String>) {
        val prepared = snapshot.toMutableMap()
        val pageTargets = linkedMapOf<String, Pair<String, String>>()
        snapshot.forEach { (name, bytes) ->
            if (name.endsWith(".json")) {
                runCatching {
                    val metadata = JSONObject(String(bytes, Charsets.UTF_8))
                    val url = metadata.optString("url")
                    val htmlPath = name.removeSuffix(".json") + ".html"
                    if (url.isNotBlank() && snapshot.containsKey(htmlPath)) {
                        pageTargets[url] = htmlPath.substringAfterLast("/") to metadata.optString("title", url)
                    }
                }
            }
        }
        snapshot.filterKeys { it.endsWith(".html") }.forEach { (name, bytes) ->
            var html = String(bytes, Charsets.UTF_8)
            pageTargets.forEach { (url, target) -> html = html.replace(url, target.first) }
            assets.forEach { (url, localPath) -> html = html.replace(url, "../" + localPath) }
            prepared[name] = html.toByteArray(Charsets.UTF_8)
        }
        val index = StringBuilder("<!doctype html><html lang=\"fr\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Archive Kenny</title><body><h1>Archive Kenny</h1><ul>")
        pageTargets.values.forEach { target ->
            val safeTitle = target.second.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;")
            index.append("<li><a href=\"pages/").append(target.first).append("\">").append(safeTitle).append("</a></li>")
        }
        index.append("</ul></body></html>")
        prepared["index.html"] = index.toString().toByteArray(Charsets.UTF_8)
        val readme = "Kenny Web Explorer\\nPages HTML, texte, JSON et images récupérées.\\nLes liens entre pages archivées sont convertis en liens locaux.\\nPérimètre : hôte HTTPS initial uniquement.\\n".toByteArray()
        prepared["README.txt"] = readme
        prepared.forEach { (name, bytes) ->
            zip.putNextEntry(ZipEntry(name)); zip.write(bytes); zip.closeEntry()
        }
    }

    override fun onDestroy() {
        waitingForHuman = false
        mainHandler.removeCallbacksAndMessages(null)
        runCatching { unregisterReceiver(captureControlsReceiver) }
        executor.shutdownNow()
        web.stopLoading()
        web.destroy()
        previousTabs.toList().forEach { runCatching { it.stopLoading(); it.destroy() } }
        previousTabs.clear()
        super.onDestroy()
    }
}
