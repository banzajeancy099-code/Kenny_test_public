package com.kenny.browser

import android.app.Activity
import android.app.AlertDialog
import android.os.Bundle
import android.graphics.Bitmap
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.webkit.*
import android.widget.*
import android.content.Intent
import android.net.Uri
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.BroadcastReceiver
import android.content.IntentFilter
import android.graphics.Color
import android.os.Handler
import android.os.Looper
import android.os.Environment
import android.content.ContentValues
import android.provider.MediaStore
import java.io.BufferedOutputStream
import java.io.File
import java.io.FileOutputStream
import android.util.Base64
import java.security.MessageDigest
import java.net.URL
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.json.JSONObject
import org.json.JSONArray
import org.json.JSONTokener
import android.view.Gravity
import android.widget.FrameLayout

class BrowserActivity : Activity() {
    private lateinit var web: WebView
    // Isolated off-screen renderer: collection never navigates the visible tab.
    private var captureWebView: WebView? = null
    private lateinit var address: EditText
    private lateinit var progress: ProgressBar
    private lateinit var title: TextView
    private lateinit var back: Button
    private lateinit var forward: Button
    private lateinit var tabs: Button
    private lateinit var webContainer: FrameLayout
    private lateinit var quickActions: LinearLayout
    private val webViews = mutableListOf<WebView>()
    private val tabTitles = mutableMapOf<WebView, String>()
    private val history = mutableListOf<String>()
    private val captureHandler = Handler(Looper.getMainLooper())
    private var captureActive = false
    private var capturePageOnly = false
    private var captureDashboardReady = false
    private var captureWaitingForHuman = false
    private var captureWaitStartedAt = 0L
    private val captureWaitTimeoutMs = 24 * 60 * 60 * 1000L
    private var captureToken = 0
    private var capturePageLimit = 2000
    private var captureSearchQuery = ""
    private var captureSearchResults = linkedSetOf<String>()
    private var captureExportSelection: Set<String>? = null
    private val capturePageLinks = linkedMapOf<String, Set<String>>()
    private var captureFoundCount = 0
    private val captureSkippedReasons = linkedMapOf<String, Int>()
    private val captureInaccessiblePages = linkedSetOf<String>()
    private var captureOriginHost = ""
    private var captureStartUrl = ""
    private var captureScopeMode = CaptureScopeIntelligence.TARGETED
    private val captchaInspector = CaptchaPageInspector()
    private var captureMainFrameLoadError = false
    private var captureHttpStatusCode: Int? = null
    private var captureRedirectCount = 0
    private var captureNavigationChangeCount = 0
    private var captureResourceLoadErrorCount = 0
    private var captureResourceHttpErrorCount = 0
    private var lastObservedNavigationUrl = ""
    @Volatile private var captureDownloadsSuspended = true
    @Volatile private var captureDownloadThread: Thread? = null
    @Volatile private var captureAssetConnection: java.net.HttpURLConnection? = null
    private val captureQueue = ArrayDeque<String>()
    private val captureVisited = linkedSetOf<String>()
    private val capturePages = linkedMapOf<String, Pair<String, String>>()
    private val captureAssets = linkedMapOf<String, Triple<String, String, ByteArray>>()
    private val captureReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                KennyFloatingService.ACTION_CAPTURE_CONTROLS -> showCaptureControls()
                KennyFloatingService.ACTION_CAPTURE_REQUEST -> {
                    val requestedUrl = intent.getStringExtra("url").orEmpty()
                    if (requestedUrl.isNotBlank()) showCaptureChoice(requestedUrl)
                }
            }
        }
    }
    private var homeUrl = "https://www.google.com"
    private var desktop = false
    private var accessibilityPrompt: AlertDialog? = null
    private val manualVerificationChannel = "kenny_manual_verification"
    private val manualVerificationNotificationId = 7412
    private val extraManualVerification = "com.kenny.browser.MANUAL_VERIFICATION"
    private val extraManualVerificationUrl = "com.kenny.browser.MANUAL_VERIFICATION_URL"

    override fun onResume() {
        super.onResume()
        checkFloatingServiceEnabled()
    }

    private fun checkFloatingServiceEnabled() {
        val expected = android.content.ComponentName(this, KennyFloatingService::class.java)
        val enabled = android.provider.Settings.Secure.getString(
            contentResolver, android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ).orEmpty().split(':').any { entry ->
            android.content.ComponentName.unflattenFromString(entry) == expected
        }
        if (enabled) {
            accessibilityPrompt?.dismiss()
            accessibilityPrompt = null
            return
        }
        if (isFinishing || accessibilityPrompt?.isShowing == true) return
        accessibilityPrompt = AlertDialog.Builder(this)
            .setTitle("Activer le bouton flottant Kenny")
            .setMessage("Pour afficher le bouton bleu Kenny et ses commandes d’archivage, appuie sur « Activer », sélectionne Kenny Browser dans les services d’accessibilité Android et autorise-le. Reviens ensuite ici : Kenny vérifiera automatiquement l’activation.")
            .setPositiveButton("Activer") { _, _ ->
                runCatching { startActivity(Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
                    .onFailure { Toast.makeText(this, "Impossible d’ouvrir les paramètres d’accessibilité Android.", Toast.LENGTH_LONG).show() }
            }
            .setNegativeButton("Plus tard", null)
            .create()
        accessibilityPrompt?.show()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        createManualVerificationChannel()
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 7413)
        }
        buildBrowser()
        val filter = IntentFilter().apply {
            addAction(KennyFloatingService.ACTION_CAPTURE_REQUEST)
            addAction(KennyFloatingService.ACTION_CAPTURE_CONTROLS)
        }
        if (android.os.Build.VERSION.SDK_INT >= 33) {
            registerReceiver(captureReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
        } else {
            @Suppress("DEPRECATION")
            registerReceiver(captureReceiver, filter)
        }
        val initialUrl = savedInstanceState?.getString("url") ?: homeUrl
        createTab(initialUrl)
        handleFloatingLaunchIntent(intent)
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        if (intent == null) return
        setIntent(intent)
        handleFloatingLaunchIntent(intent)
    }

    private fun handleFloatingLaunchIntent(intent: Intent?) {
        if (intent?.getBooleanExtra(extraManualVerification, false) == true) {
            val requestedUrl = intent.getStringExtra(extraManualVerificationUrl).orEmpty()
            intent.removeExtra(extraManualVerification)
            if (requestedUrl.isNotBlank() && ::web.isInitialized) {
                switchToTab(web)
                web.loadUrl(requestedUrl)
                address.setText(requestedUrl)
            }
            Toast.makeText(this, "Résous le contrôle directement dans Kenny Browser. L’archivage reprendra après validation.", Toast.LENGTH_LONG).show()
            return
        }
        if (intent?.getBooleanExtra(KennyFloatingService.EXTRA_FLOATING_TAP, false) != true) return
        intent.removeExtra(KennyFloatingService.EXTRA_FLOATING_TAP)
        window.decorView.postDelayed({
            if (isFinishing || !::web.isInitialized) return@postDelayed
            if (captureActive || capturePages.isNotEmpty()) {
                showCaptureControls()
            } else {
                val current = web.url.orEmpty()
                if (current.isBlank()) {
                    Toast.makeText(this, "Ouvre d'abord une page dans Kenny Browser pour l'archiver.", Toast.LENGTH_LONG).show()
                } else {
                    showCaptureChoice(current)
                }
            }
        }, 350)
    }

    private fun buildBrowser() {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundResource(com.kenny.browser.R.drawable.kenny_neural_background) }
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(8,8,8,6); setBackgroundColor(Color.rgb(13,5,31)) }
        address = EditText(this).apply {
            hint = "Rechercher ou saisir une adresse"; setSingleLine(true)
            textSize = 15f; setSelectAllOnFocus(true); setTextColor(Color.WHITE); setHintTextColor(Color.rgb(190,155,235)); setPadding(14,10,14,10)
            imeOptions = EditorInfo.IME_ACTION_GO
            setBackgroundResource(com.kenny.browser.R.drawable.kenny_search_field)
            setOnEditorActionListener { _, action, event ->
                if (action == EditorInfo.IME_ACTION_GO || event?.keyCode == KeyEvent.KEYCODE_ENTER) { navigate(text.toString()); true } else false
            }
        }
        val go = Button(this).apply { text = "OK"; setOnClickListener { navigate(address.text.toString()) } }
        top.addView(address, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)); top.addView(go)
        val tools = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setBackgroundColor(Color.rgb(19,7,43)); setPadding(4,2,4,2) }
        back = iconButton("‹") { if (web.canGoBack()) web.goBack() }
        forward = iconButton("›") { if (web.canGoForward()) web.goForward() }
        val refresh = iconButton("↻") { web.reload() }
        val home = iconButton("⌂") { web.loadUrl(homeUrl) }
        tabs = Button(this).apply { text = "Onglets 0"; setOnClickListener { showTabs() } }
        val newTab = Button(this).apply { text = "+"; setOnClickListener { createTab(homeUrl) } }
        val menu = Button(this).apply { text = "⋮"; setOnClickListener { showMenu(it) } }
        listOf(back,forward,refresh,home,newTab,tabs,menu).forEach { tools.addView(it) }
        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max=100; visibility=View.GONE }
        title = TextView(this).apply { text="Kenny Browser • Violet Neural"; textSize=12f; setPadding(10,5,10,5); setTextColor(Color.rgb(224,194,255)); setBackgroundColor(Color.rgb(13,5,31)) }
        webContainer = FrameLayout(this)
        root.addView(top); root.addView(tools); root.addView(progress,LinearLayout.LayoutParams(-1,4)); root.addView(title); root.addView(webContainer,LinearLayout.LayoutParams(-1,0,1f))
        quickActions = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER; setPadding(4,4,4,4); setBackgroundColor(Color.rgb(15,4,34)); visibility = View.GONE }
        val quickItems = listOf("Explorer", "Télécharger", "Recherche", "Archives")
        quickItems.forEachIndexed { index, label ->
            val actionButton = Button(this).apply {
                text = label
                textSize = 10f
                isAllCaps = false
                setTextColor(Color.WHITE)
                setBackgroundResource(com.kenny.browser.R.drawable.kenny_purple_button)
                setOnClickListener {
                    when (index) {
                        0 -> if (web.url.isNullOrBlank()) Toast.makeText(this@BrowserActivity, "Ouvre un site d'abord.", Toast.LENGTH_SHORT).show() else showCaptureChoice(web.url!!)
                        1 -> if (web.url.isNullOrBlank()) Toast.makeText(this@BrowserActivity, "Ouvre un site d'abord.", Toast.LENGTH_SHORT).show() else startCapture(false)
                        2 -> if (web.url.isNullOrBlank()) Toast.makeText(this@BrowserActivity, "Ouvre un site d'abord.", Toast.LENGTH_SHORT).show() else promptQuickSearch()
                        3 -> startActivity(Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS))
                    }
                }
            }
            quickActions.addView(actionButton, LinearLayout.LayoutParams(0, 48, 1f).apply { setMargins(2,0,2,0) })
        }
        root.addView(quickActions, LinearLayout.LayoutParams(-1, 58))
        address.setOnFocusChangeListener { _, focused ->
            if (focused) {
                quickActions.visibility = View.VISIBLE
                quickActions.translationY = -72f
                quickActions.animate().translationY(0f).setDuration(280).start()
            }
        }
        setContentView(root)
        CookieManager.getInstance().setAcceptCookie(true)
    }

    private fun createTab(url: String? = null): WebView {
        val newWeb = WebView(this)
        newWeb.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true; databaseEnabled = true
            loadsImagesAutomatically = true; javaScriptCanOpenWindowsAutomatically = true
            setSupportMultipleWindows(true); builtInZoomControls = true; displayZoomControls = false
            mediaPlaybackRequiresUserGesture = true
            allowFileAccess = false; allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            userAgentString = WebSettings.getDefaultUserAgent(this@BrowserActivity)
        }
        CookieManager.getInstance().setAcceptThirdPartyCookies(newWeb, true)
        newWeb.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(view: WebView?, newProgress: Int) {
                if (view === web) {
                    progress.progress=newProgress
                    progress.visibility=if(newProgress<100) View.VISIBLE else View.GONE
                    back.isEnabled=web.canGoBack(); forward.isEnabled=web.canGoForward()
                }
            }
            override fun onReceivedTitle(view: WebView?, pageTitle: String?) {
                if (view != null) {
                    tabTitles[view] = pageTitle?.takeIf { it.isNotBlank() } ?: "Nouvel onglet"
                    if (view === web) title.text = tabTitles[view]
                    updateTabButton()
                }
            }
            override fun onCreateWindow(view: WebView?, isDialog: Boolean, isUserGesture: Boolean, resultMsg: android.os.Message?): Boolean {
                if (resultMsg == null) return false
                val popupTab = createTab(null)
                val transport = resultMsg.obj as WebView.WebViewTransport
                transport.webView = popupTab
                resultMsg.sendToTarget()
                Toast.makeText(this@BrowserActivity, "Nouvel onglet ouvert", Toast.LENGTH_SHORT).show()
                return true
            }
            override fun onCloseWindow(window: WebView?) {
                if (window != null) closeTab(window)
            }
            override fun onPermissionRequest(request: PermissionRequest?) {
                // Caméra et microphone restent refusés par défaut.
                request?.deny()
            }
        }
        newWeb.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                if (view === web && request?.isRedirect == true && captureActive) captureRedirectCount++
                val uri=request?.url ?: return false
                if (uri.scheme=="http" || uri.scheme=="https") return false
                return try { startActivity(Intent(Intent.ACTION_VIEW,uri)); true } catch (_: Exception) { true }
            }
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                if (view === web) {
                    if (::quickActions.isInitialized) quickActions.visibility = View.GONE
                    if (!url.isNullOrBlank()) {
                        address.setText(url)
                    }
                    progress.visibility=View.VISIBLE
                }
            }
            override fun onPageFinished(view: WebView?, url: String?) {
                if (!url.isNullOrBlank()) {
                    tabTitles[view!!] = view.title?.takeIf { it.isNotBlank() } ?: url
                    if (history.lastOrNull()!=url) history.add(url)
                    if (view === web) address.setText(url)
                }
                CookieManager.getInstance().flush()
                if (view === web) {
                    back.isEnabled=web.canGoBack(); forward.isEnabled=web.canGoForward()
                }
                updateTabButton()
                if (view === web && captureActive && !url.isNullOrBlank()) inspectCapturePage(url)
            }
            override fun onReceivedError(view: WebView?, request: WebResourceRequest?, error: WebResourceError?) {
                if (view === web && request?.isForMainFrame == true) {
                    Toast.makeText(this@BrowserActivity, "Erreur réseau : ${error?.description}", Toast.LENGTH_LONG).show()
                }
            }
            override fun onReceivedHttpError(view: WebView?, request: WebResourceRequest?, response: WebResourceResponse?) {
                if (view === web && request?.isForMainFrame == true && (response?.statusCode ?: 200) >= 400) {
                    title.text = "HTTP ${response?.statusCode} • ${response?.reasonPhrase}"
                }
            }
        }
        webViews.add(newWeb)
        tabTitles[newWeb] = "Nouvel onglet"
        webContainer.addView(newWeb, FrameLayout.LayoutParams(-1,-1))
        switchToTab(newWeb)
        updateTabButton()
        if (url != null) newWeb.loadUrl(url)
        return newWeb
    }

    private fun createCaptureWebView(): WebView {
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().flush()
        val crawler = WebView(this)
        crawler.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            loadsImagesAutomatically = true
            javaScriptCanOpenWindowsAutomatically = false
            setSupportMultipleWindows(false)
            allowFileAccess = false
            allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            userAgentString = web.settings.userAgentString
        }
        CookieManager.getInstance().setAcceptThirdPartyCookies(crawler, true)
        crawler.alpha = 0f
        crawler.translationX = -100000f
        crawler.importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        webContainer.addView(crawler, FrameLayout.LayoutParams(-1, -1))
        crawler.webChromeClient = WebChromeClient()
        crawler.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val uri = request?.url ?: return false
                return uri.scheme != "http" && uri.scheme != "https"
            }
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                if (view !== captureWebView || !captureActive) return
                if (!url.isNullOrBlank()) {
                    if (lastObservedNavigationUrl.isNotBlank() && lastObservedNavigationUrl != url) captureNavigationChangeCount++
                    lastObservedNavigationUrl = url
                }
                captureMainFrameLoadError = false
                captureHttpStatusCode = null
                captureResourceLoadErrorCount = 0
                captureResourceHttpErrorCount = 0
                captureDownloadsSuspended = true
                captureDownloadThread?.interrupt()
                captureAssetConnection?.disconnect()
                captchaInspector.resetStability()
                view?.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveSessionVerified=false;window.__kennyArchiveAssetsReady=false;", null)
            }
            override fun onPageFinished(view: WebView?, url: String?) {
                if (view === captureWebView && captureActive && !url.isNullOrBlank()) {
                    CookieManager.getInstance().flush()
                    inspectCapturePage(url)
                }
            }
            override fun onReceivedError(view: WebView?, request: WebResourceRequest?, error: WebResourceError?) {
                if (view !== captureWebView || !captureActive) return
                if (request?.isForMainFrame == true) {
                    captureMainFrameLoadError = true
                    captureInaccessiblePages.add(normalizeCaptureUrl(view?.url ?: request.url.toString()))
                    captureHandler.post { inspectCapturePage(view?.url ?: request.url.toString()) }
                } else captureResourceLoadErrorCount++
            }
            override fun onReceivedHttpError(view: WebView?, request: WebResourceRequest?, response: WebResourceResponse?) {
                if (view !== captureWebView || !captureActive || (response?.statusCode ?: 200) < 400) return
                if (request?.isForMainFrame == true) {
                    captureHttpStatusCode = response?.statusCode
                    captureInaccessiblePages.add(normalizeCaptureUrl(view?.url ?: request.url.toString()))
                    captureHandler.post { inspectCapturePage(view?.url ?: request.url.toString()) }
                } else captureResourceHttpErrorCount++
            }
        }
        captureWebView = crawler
        return crawler
    }

    private fun destroyCaptureWebView() {
        val crawler = captureWebView ?: return
        captureWebView = null
        runCatching { webContainer.removeView(crawler) }
        runCatching { crawler.stopLoading() }
        runCatching { crawler.destroy() }
    }

    private fun switchToTab(target: WebView) {
        if (!webViews.contains(target)) return
        webViews.forEach { it.visibility = if (it === target) View.VISIBLE else View.GONE }
        web = target
        address.setText(target.url ?: "")
        title.text = tabTitles[target] ?: "Kenny Browser"
        back.isEnabled = target.canGoBack()
        forward.isEnabled = target.canGoForward()
        progress.visibility = View.GONE
        updateTabButton()
    }

    private fun closeTab(target: WebView) {
        if (!webViews.contains(target)) return
        val wasActive = target === web
        webViews.remove(target)
        tabTitles.remove(target)
        webContainer.removeView(target)
        target.stopLoading()
        target.destroy()
        if (webViews.isEmpty()) {
            createTab(homeUrl)
        } else if (wasActive) {
            switchToTab(webViews.last())
        }
        updateTabButton()
    }

    private fun updateTabButton() { tabs.text = "Onglets ${webViews.size}" }

    private fun showTabs() {
        if (webViews.isEmpty()) return
        val labels = webViews.mapIndexed { index, item ->
            "${index + 1}. ${tabTitles[item] ?: item.url ?: "Nouvel onglet"}"
        }.toTypedArray()
        AlertDialog.Builder(this).setTitle("Onglets ouverts")
            .setItems(labels) { _, index -> if (index in webViews.indices) switchToTab(webViews[index]) }
            .setPositiveButton("Nouvel onglet") { _, _ -> createTab(homeUrl) }
            .setNeutralButton("Fermer l'onglet actuel") { _, _ -> if (::web.isInitialized) closeTab(web) }
            .setNegativeButton("Fermer", null).show()
    }

    private fun showCaptureChoice(requestedUrl: String) {
        if (captureActive) {
            Toast.makeText(this, "Une collecte est déjà en cours.", Toast.LENGTH_SHORT).show()
            return
        }
        val current = web.url.orEmpty()
        if (current.isBlank() || !sameSite(requestedUrl, current)) {
            Toast.makeText(this, "La page active a changé. Réessaie depuis l'onglet voulu.", Toast.LENGTH_LONG).show()
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Choisir le périmètre d’exploration")
            .setItems(arrayOf(
                "Page actuelle uniquement",
                "Ciblée — ressource et sous-pages pertinentes",
                "Étendue — section ou projet",
                "Complète — tout le contenu du même hôte (max. 2 000)",
                "Recherche rapide dans le périmètre ciblé"
            )) { _, which ->
                when (which) {
                    0 -> startCapture(true)
                    1 -> startCapture(false, scopeMode = CaptureScopeIntelligence.TARGETED)
                    2 -> startCapture(false, scopeMode = CaptureScopeIntelligence.EXTENDED)
                    3 -> startCapture(false, scopeMode = CaptureScopeIntelligence.COMPLETE)
                    4 -> promptQuickSearch()
                }
            }
            .setNegativeButton("Annuler", null)
            .show()
    }

    private fun promptQuickSearch() {
        if (captureActive) {
            Toast.makeText(this, "Termine ou annule d'abord la collecte en cours.", Toast.LENGTH_LONG).show()
            return
        }
        val query = EditText(this).apply {
            hint = "Mot ou expression à rechercher"
            setSingleLine(true)
            imeOptions = EditorInfo.IME_ACTION_SEARCH
        }
        AlertDialog.Builder(this)
            .setTitle("Recherche rapide dans le site")
            .setMessage("Kenny visitera les pages accessibles du même site, jusqu'à 2 000 pages, puis affichera les pages contenant ta recherche.")
            .setView(query)
            .setPositiveButton("Rechercher") { _, _ ->
                val value = query.text.toString().trim()
                if (value.isBlank()) Toast.makeText(this, "Entre un mot ou une expression.", Toast.LENGTH_SHORT).show()
                else startCapture(false, value)
            }
            .setNegativeButton("Annuler", null)
            .show()
    }

    private fun createManualVerificationChannel() {
        if (android.os.Build.VERSION.SDK_INT >= 26) {
            val channel = android.app.NotificationChannel(manualVerificationChannel, "Vérification manuelle Kenny", android.app.NotificationManager.IMPORTANCE_HIGH)
            channel.description = "Alerte lorsqu’une page nécessite une intervention manuelle dans Kenny Browser."
            getSystemService(android.app.NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun notifyManualVerification(url: String, message: String) {
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) return
        val launch = Intent(this, BrowserActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(extraManualVerification, true)
            putExtra(extraManualVerificationUrl, url)
        }
        val flags = if (android.os.Build.VERSION.SDK_INT >= 23) android.app.PendingIntent.FLAG_UPDATE_CURRENT or android.app.PendingIntent.FLAG_IMMUTABLE else android.app.PendingIntent.FLAG_UPDATE_CURRENT
        val pending = android.app.PendingIntent.getActivity(this, manualVerificationNotificationId, launch, flags)
        val builder = if (android.os.Build.VERSION.SDK_INT >= 26) android.app.Notification.Builder(this, manualVerificationChannel) else {
            @Suppress("DEPRECATION") android.app.Notification.Builder(this)
        }
        val notification = builder.setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle("Kenny Browser : intervention nécessaire")
            .setContentText("Ouvre Kenny Browser pour vérifier la page manuellement.")
            .setStyle(android.app.Notification.BigTextStyle().bigText("$message\nOuvre Kenny Browser pour résoudre le contrôle. L’archivage reprendra automatiquement après validation."))
            .setContentIntent(pending)
            .setAutoCancel(true)
            .build()
        getSystemService(android.app.NotificationManager::class.java).notify(manualVerificationNotificationId, notification)
    }

    private fun clearManualVerificationNotification() {
        getSystemService(android.app.NotificationManager::class.java).cancel(manualVerificationNotificationId)
    }

    private fun showCaptureControls() {
        if (!captureActive && capturePages.isEmpty()) {
            Toast.makeText(this, "Aucune page archivée pour le moment.", Toast.LENGTH_SHORT).show()
            KennyFloatingService.updateProgress(0, 0)
            return
        }
        val count = capturePages.size
        val status = when {
            captureWaitingForHuman -> "Vérification manuelle nécessaire. $count page(s) déjà enregistrée(s)."
            captureActive -> "$count page(s) enregistrée(s). Kenny poursuit l'exploration."
            else -> "Collecte terminée ou en pause. $count page(s) prête(s) à être exportée(s)."
        }
        val dialog = AlertDialog.Builder(this)
            .setTitle("Archives Kenny")
            .setMessage(if (captureWaitingForHuman) status + "\n\nRésous le contrôle sur la page visible, puis appuie sur « Réessayer ». Tu peux aussi enregistrer maintenant les pages déjà collectées." else status)
            .setPositiveButton("Enregistrer le ZIP") { _, _ -> stopCaptureAndSave() }
            .setNegativeButton(if (captureWaitingForHuman) "Réessayer" else if (captureActive) "Continuer" else "Fermer") { _, _ ->
                if (captureActive && captureWaitingForHuman) {
                    CookieManager.getInstance().flush()
                    captureWaitingForHuman = false
                    captureDownloadsSuspended = true
                    captchaInspector.resetStability()
                    captureWebView?.reload()
                }
            }
        if (captureActive) dialog.setNeutralButton("Annuler la collecte") { _, _ -> cancelCapture() }
        else dialog.setNeutralButton("Recherche rapide") { _, _ -> promptQuickSearch() }
        dialog.show()
    }

    private fun cancelCapture() {
        captureActive = false
        captureDownloadsSuspended = true
        captureDownloadThread?.interrupt()
        captureAssetConnection?.disconnect()
        captureToken++
        captureHandler.removeCallbacksAndMessages(null)
        captureWebView?.stopLoading()
        destroyCaptureWebView()
        captureQueue.clear()
        capturePages.clear()
        captureAssets.clear()
        clearManualVerificationNotification()
        KennyFloatingService.updateArchiveCount(0)
        KennyFloatingService.updateProgress(0, 0)
        Toast.makeText(this, "Collecte annulée. Aucun ZIP créé.", Toast.LENGTH_LONG).show()
    }

    private fun stopCaptureAndSave() {
        if (captureActive) {
            captureActive = false
            captureToken++
            captureHandler.removeCallbacksAndMessages(null)
            clearManualVerificationNotification()
            captureDownloadsSuspended = true
            captureDownloadThread?.interrupt()
            captureAssetConnection?.disconnect()
            KennyFloatingService.updateProgress(0, 0)
            destroyCaptureWebView()
        }
        if (capturePages.isEmpty()) {
            Toast.makeText(this, "Aucune page archivée. Kenny n'a encore enregistré aucune page.", Toast.LENGTH_LONG).show()
            return
        }
        KennyFloatingService.updateArchiveCount(capturePages.size)
        askArchiveName()
    }

    private fun captureCoverageSummary(): String {
        val modeLabel = when (captureScopeMode) {
            CaptureScopeIntelligence.COMPLETE -> "Complète"
            CaptureScopeIntelligence.EXTENDED -> "Étendue"
            else -> "Ciblée"
        }
        val out = StringBuilder()
        out.append("Périmètre : ").append(modeLabel)
            .append("\nTrouvées : ").append(captureFoundCount)
            .append(" • Archivées : ").append(capturePages.size)
            .append(" • Inaccessibles : ").append(captureInaccessiblePages.size)
            .append("\nIgnorées : ").append(captureSkippedReasons.values.sum())
        captureSkippedReasons.entries.sortedByDescending { it.value }.take(4).forEach {
            out.append("\n").append(it.key).append(" : ").append(it.value)
        }
        return out.toString()
    }

    private fun askArchiveName() {
        if (capturePages.isEmpty()) {
            Toast.makeText(this, "Aucune page à enregistrer.", Toast.LENGTH_SHORT).show()
            return
        }
        val nameInput = EditText(this).apply {
            setText("kenny_archive_${System.currentTimeMillis()}")
            setSingleLine(true)
            selectAll()
            hint = "Nom du fichier"
        }
        AlertDialog.Builder(this)
            .setTitle("Nommer l'archive ZIP")
            .setMessage(captureCoverageSummary() + "\n" + (captureExportSelection?.size ?: capturePages.size) + " page(s) seront enregistrées dans Téléchargements.")
            .setView(nameInput)
            .setPositiveButton("Enregistrer") { _, _ ->
                val safe = nameInput.text.toString().trim()
                    .replace(Regex("[^A-Za-z0-9._-]"), "_")
                    .trim('.', '_', '-')
                    .ifBlank { "kenny_archive" }
                val fileName = (if (safe.lowercase().endsWith(".zip")) safe else "$safe.zip")
                exportCaptureZip(fileName)
            }
            .setNegativeButton("Annuler") { _, _ ->
                Toast.makeText(this, "Archive non enregistrée. Tu peux relancer une collecte.", Toast.LENGTH_LONG).show()
            }
            .show()
    }

    private fun startCapture(onlyPage: Boolean, searchQuery: String = "", scopeMode: String = CaptureScopeIntelligence.TARGETED) {
        val startUrl = web.url ?: return
        val parsed = runCatching { URL(startUrl) }.getOrNull() ?: return
        captureActive = true
        captureDownloadsSuspended = true
        captureDownloadThread?.interrupt()
        captureAssetConnection?.disconnect()
        capturePageOnly = onlyPage
        captureSearchQuery = if (onlyPage) "" else searchQuery.trim()
        captureSearchResults.clear()
        captureExportSelection = null
        capturePageLinks.clear()
        capturePageLimit = if (onlyPage) 1 else 2000
        captureDashboardReady = false
        captureWaitingForHuman = false
        clearManualVerificationNotification()
        captureWaitStartedAt = System.currentTimeMillis()
        captureToken++
        captureOriginHost = parsed.host.lowercase().removePrefix("www.")
        captureStartUrl = startUrl
        captureScopeMode = if (onlyPage) CaptureScopeIntelligence.TARGETED else scopeMode
        captureMainFrameLoadError = false
        captureHttpStatusCode = null
        captureRedirectCount = 0
        captureNavigationChangeCount = 0
        captureResourceLoadErrorCount = 0
        captureResourceHttpErrorCount = 0
        lastObservedNavigationUrl = startUrl
        captchaInspector.resetStability()
        captureQueue.clear()
        captureVisited.clear()
        capturePages.clear()
        captureAssets.clear()
        captureFoundCount = 1
        captureSkippedReasons.clear()
        captureInaccessiblePages.clear()
        KennyFloatingService.updateArchiveCount(0)
        captureQueue.add(normalizeCaptureUrl(startUrl))
        destroyCaptureWebView()
        val crawler = createCaptureWebView()
        crawler.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveSessionVerified=false;window.__kennyArchiveAssetsReady=false;window.__kennyArchiveAssetsLoading=false;window.__kennyArchiveAssets=[];", null)
        KennyFloatingService.updateProgress(0, capturePageLimit)
        Toast.makeText(this, "Kenny explore dans un WebView invisible. Ta page visible reste intacte.", Toast.LENGTH_LONG).show()
        crawler.loadUrl(startUrl)
    }

    private fun normalizeCaptureUrl(raw: String): String {
        return runCatching {
            val uri = java.net.URI(raw)
            java.net.URI(uri.scheme, uri.userInfo, uri.host?.lowercase(), uri.port, uri.path?.ifBlank { "/" }, uri.query, null).toASCIIString()
        }.getOrDefault(raw.substringBefore("#"))
    }

    private fun sameSite(candidate: String, base: String): Boolean {
        return runCatching {
            val host = URL(candidate).host.lowercase().removePrefix("www.")
            val root = URL(base).host.lowercase().removePrefix("www.")
            host == root || host.endsWith(".$root")
        }.getOrDefault(false)
    }

    /** Universal resource-aware crawl boundary. */
    private fun isWithinCaptureScope(candidate: String, base: String): Boolean {
        if (!sameSite(candidate, base)) return false
        return CaptureScopeIntelligence.decide(captureStartUrl.ifBlank { base }, candidate, captureScopeMode).allowed
    }

    private fun expireCaptureWaitIfNeeded(token: Int): Boolean {
        if (!captureActive || token != captureToken) return true
        if (captureWaitStartedAt <= 0L || System.currentTimeMillis() - captureWaitStartedAt < captureWaitTimeoutMs) return false
        captureActive = false
        captureToken++
        captureHandler.removeCallbacksAndMessages(null)
        destroyCaptureWebView()
        captureQueue.clear()
        captureDashboardReady = false
        captureWaitingForHuman = false
        clearManualVerificationNotification()
        KennyFloatingService.updateProgress(0, 0)
        Toast.makeText(this, "Délai d’attente dépassé. Relance la collecte si nécessaire.", Toast.LENGTH_LONG).show()
        return true
    }

    private fun inspectCapturePage(url: String) {
        val crawler = captureWebView ?: return
        if (!captureActive || isFinishing) return
        val token = captureToken
        captchaInspector.inspect(
            crawler,
            captureMainFrameLoadError,
            captureHttpStatusCode,
            captureRedirectCount,
            captureNavigationChangeCount,
            captureResourceLoadErrorCount,
            captureResourceHttpErrorCount
        ) { inspection ->
            if (!captureActive || token != captureToken) return@inspect
            val observedUrl = inspection.url.ifBlank { url }
            val state = inspection.result.state
            val blocked = state == com.kenny.captcha.PageState.CAPTCHA_ACTIVE ||
                state == com.kenny.captcha.PageState.VERIFICATION_SUSPECTED ||
                state == com.kenny.captcha.PageState.INDETERMINATE ||
                captureMainFrameLoadError || (captureHttpStatusCode ?: 0) >= 400

            if (blocked) {
                captureDownloadsSuspended = true
                captureDownloadThread?.interrupt()
                captureAssetConnection?.disconnect()
                captureWebView?.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveSessionVerified=false;", null)
                captureDashboardReady = false
                if (expireCaptureWaitIfNeeded(token)) return@inspect
                val message = when (state) {
                    com.kenny.captcha.PageState.CAPTCHA_ACTIVE -> "CAPTCHA détecté par Kenny. Résous-le manuellement ; aucun téléchargement ne continue."
                    com.kenny.captcha.PageState.VERIFICATION_SUSPECTED -> "Widget de vérification suspect. Kenny suspend l'archivage par précaution."
                     else -> "Page instable ou erreur de chargement. Kenny suspend l'archivage."
                }
                val firstManualPause = !captureWaitingForHuman
                if (firstManualPause) {
                    Toast.makeText(this, message, Toast.LENGTH_LONG).show()
                    notifyManualVerification(observedUrl, message)
                }
                captureWaitingForHuman = true
                captureHandler.postDelayed({ if (captureActive && token == captureToken) inspectCapturePage(captureWebView?.url ?: observedUrl) }, 2200)
                return@inspect
            }

            if (!inspection.ready || inspection.html.length < 30 || !inspection.stableForRequiredWindow) {
                if (expireCaptureWaitIfNeeded(token)) return@inspect
                captureHandler.postDelayed({ if (captureActive && token == captureToken) inspectCapturePage(captureWebView?.url ?: observedUrl) }, 1500)
                return@inspect
            }

            if (!captureDashboardReady) {
                // Archive every stable, accessible page; never require a login or dashboard.
                val safePageState = state == com.kenny.captcha.PageState.NORMAL_PAGE ||
                    state == com.kenny.captcha.PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED ||
                    state == com.kenny.captcha.PageState.AUTHENTICATED_DASHBOARD ||
                    state == com.kenny.captcha.PageState.LOGIN_REQUIRED
                val accessConfirmed = safePageState
                if (!accessConfirmed || !isWithinCaptureScope(observedUrl, "https://$captureOriginHost")) {
                    if (expireCaptureWaitIfNeeded(token)) return@inspect
                    captureHandler.postDelayed({ if (captureActive && token == captureToken) inspectCapturePage(captureWebView?.url ?: observedUrl) }, 2200)
                    return@inspect
                }
                captureDashboardReady = true
                captureWaitingForHuman = false
                Toast.makeText(this, "Page accessible et stable. Archivage autorisé sans demander de connexion.", Toast.LENGTH_LONG).show()
                clearManualVerificationNotification()
            }

            // For every page, require a stable rendered snapshot and no active/suspected challenge.
            // A previously authenticated session may browse ordinary same-site pages, but a new
            // login, challenge, error, or ambiguity revokes the session authorization above.
            if (!inspection.result.archiveAuthorized && state != com.kenny.captcha.PageState.NORMAL_PAGE &&
                state != com.kenny.captcha.PageState.VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED &&
                state != com.kenny.captcha.PageState.LOGIN_REQUIRED) {
                captureHandler.postDelayed({ if (captureActive && token == captureToken) inspectCapturePage(captureWebView?.url ?: observedUrl) }, 1500)
                return@inspect
            }
            if (!sameSite(observedUrl, "https://$captureOriginHost")) {
                captureWebView?.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveSessionVerified=false;", null)
                captureDashboardReady = false
                captureHandler.postDelayed({ if (captureActive && token == captureToken) inspectCapturePage(captureWebView?.url ?: observedUrl) }, 2200)
                return@inspect
            }

            captureWaitingForHuman = false
            clearManualVerificationNotification()
            captureDownloadsSuspended = false
            captureWebView?.evaluateJavascript("window.__kennyArchiveSessionVerified=true;window.__kennyArchiveStartAssets=true;", null)
            captureAndSaveResources(
                observedUrl, inspection.title.ifBlank { observedUrl },
                inspection.html, inspection.links, token
            )
        }
    }

    /**
     * Download assets through Android HTTP APIs. This avoids browser CORS restrictions
     * and forwards cookies from the WebView session when the resource host accepts them.
     */
    private fun captureAndSaveResources(pageUrl: String, pageTitle: String, html: String, links: JSONArray, token: Int) {
        // Le passage à la page suivante ne doit jamais dépendre du téléchargement
        // des images, scripts ou feuilles CSS : un serveur lent pouvait bloquer
        // toute l'exploration après la première page.
        if (!captureActive || token != captureToken) return
        val pageKey = normalizeCaptureUrl(pageUrl)
        captureVisited.add(pageKey)
        capturePages[pageKey] = pageTitle to html
        KennyFloatingService.updateArchiveCount(capturePages.size)
        KennyFloatingService.updateProgress(capturePages.size, capturePageLimit)
        captureDownloadsSuspended = true
        captureDownloadThread?.interrupt()
        captureAssetConnection?.disconnect()
        captureDownloadThread = null
        captureAssetConnection = null
        saveCapturedPage(pageUrl, pageTitle, html, links)
    }

    private fun monitorCaptureDuringDownload(token: Int) {
        captureHandler.postDelayed({
            if (!captureActive || token != captureToken || captureDownloadThread?.isAlive != true) return@postDelayed
            val crawler = captureWebView ?: return@postDelayed
            captchaInspector.inspect(crawler, captureMainFrameLoadError, captureHttpStatusCode, captureRedirectCount, captureNavigationChangeCount, captureResourceLoadErrorCount, captureResourceHttpErrorCount) { inspection ->
                if (!captureActive || token != captureToken) return@inspect
                val state = inspection.result.state
                val blocked = state == com.kenny.captcha.PageState.CAPTCHA_ACTIVE ||
                    state == com.kenny.captcha.PageState.VERIFICATION_SUSPECTED ||
                    state == com.kenny.captcha.PageState.INDETERMINATE ||
                    captureMainFrameLoadError || (captureHttpStatusCode ?: 0) >= 400 || !inspection.stableForRequiredWindow
                if (blocked) {
                    captureDownloadsSuspended = true
                    captureDownloadThread?.interrupt()
                    captureAssetConnection?.disconnect()
                    captureDashboardReady = false
                    captureWebView?.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveSessionVerified=false;", null)
                    Toast.makeText(this, "Un changement de page ou une vérification a été détecté pendant le téléchargement. Kenny suspend immédiatement les ressources.", Toast.LENGTH_LONG).show()
                    inspectCapturePage(captureWebView?.url ?: inspection.url)
                } else {
                    monitorCaptureDuringDownload(token)
                }
            }
        }, 2000)
    }

    private fun resolveArchiveResource(raw: String, base: String): String? {
        val value = raw.trim().trim('\'', '"').replace("&amp;", "&")
        if (value.isBlank() || value.startsWith("data:", true) || value.startsWith("blob:", true) ||
            value.startsWith("javascript:", true) || value.startsWith("mailto:", true) || value.startsWith("#")) return null
        return runCatching {
            val u = URL(URL(base), value)
            if (u.protocol == "http" || u.protocol == "https") normalizeCaptureUrl(u.toExternalForm()) else null
        }.getOrNull()
    }

    private fun rewriteCssResourceReferences(css: String, base: String, assets: Map<String, Triple<String, String, ByteArray>>): String {
        var out = Regex("""(?is)url\(\s*(['"]?)(.*?)\1\s*\)""").replace(css) { match ->
            val key = resolveArchiveResource(match.groupValues[2], base)
            val local = key?.let { assets[it]?.first?.substringAfterLast('/') }
            if (local != null) "url(\"$local\")" else match.value
        }
        out = Regex("""(?is)(@import\s+)(['"])(.*?)\2""").replace(out) { match ->
            val key = resolveArchiveResource(match.groupValues[3], base)
            val local = key?.let { assets[it]?.first?.substringAfterLast('/') }
            if (local != null) match.groupValues[1] + "\"$local\"" else match.value
        }
        return out
    }

    private fun rewriteHtmlResourceReferences(html: String, base: String, assets: Map<String, Triple<String, String, ByteArray>>): String {
        var out = Regex("""(?is)(src|href|poster|data-src|data-lazy-src)\s*=\s*(['"])(.*?)\2""").replace(html) { match ->
            val key = resolveArchiveResource(match.groupValues[3], base)
            val local = key?.let { assets[it]?.first }
            if (local != null) match.groupValues[1] + "=" + match.groupValues[2] + "../" + local + match.groupValues[2] else match.value
        }
        out = Regex("""(?is)((?:srcset|imagesrcset)\s*=\s*['"])(.*?)['"]""").replace(out) { match ->
            val list = match.groupValues[2].split(',').map { item ->
                val parts = item.trim().split(Regex("""\s+"""), limit = 2)
                val key = resolveArchiveResource(parts.firstOrNull().orEmpty(), base)
                val local = key?.let { assets[it]?.first }
                if (local != null) "../$local" + if (parts.size > 1) " " + parts[1] else "" else item.trim()
            }
            match.groupValues[1] + list.joinToString(", ") + match.value.last()
        }
        out = Regex("""(?is)(style\s*=\s*['"])(.*?)['"]""").replace(out) { match ->
            match.groupValues[1] + rewriteCssResourceReferences(match.groupValues[2], base, assets) + match.value.last()
        }
        out = Regex("""(?is)(<style\b[^>]*>)(.*?)(</style>)""").replace(out) { match ->
            match.groupValues[1] + rewriteCssResourceReferences(match.groupValues[2], base, assets) + match.groupValues[3]
        }
        return out
    }

    private fun saveCapturedPage(url: String, pageTitle: String, html: String, links: JSONArray) {
        val normalized = normalizeCaptureUrl(url)
        captureVisited.add(normalized)
        capturePages[normalized] = pageTitle to html
        KennyFloatingService.updateArchiveCount(capturePages.size)
        KennyFloatingService.updateProgress(capturePages.size, capturePageLimit)
        if (!capturePageOnly) {
            // Le résultat du CAPTCHA inspector peut ne pas contenir les liens
            // (pages dynamiques ou extraction JS incomplète). On complète donc
            // sa liste avec les href présents dans le HTML réellement archivé.
            val candidates = linkedSetOf<String>()
            for (i in 0 until links.length()) {
                links.optString(i).takeIf { it.isNotBlank() }?.let { candidates.add(it) }
            }
                        Regex("""(?is)<a\b[^>]*?href\s*=\s*(['"])(.*?)\1""").findAll(html).forEach { match ->
                candidates.add(match.groupValues[2].replace("&amp;", "&").trim())
            }
            val discovered = linkedSetOf<String>()
            for (candidate in candidates) {
                val absolute = runCatching { URL(URL(normalized), candidate).toExternalForm() }.getOrNull() ?: continue
                val decision = CaptureScopeIntelligence.decide(captureStartUrl, absolute, captureScopeMode)
                if (!decision.allowed) {
                    captureSkippedReasons[decision.reason] = (captureSkippedReasons[decision.reason] ?: 0) + 1
                    continue
                }
                if (!absolute.startsWith("https://", true)) {
                    captureSkippedReasons["Lien non HTTPS"] = (captureSkippedReasons["Lien non HTTPS"] ?: 0) + 1
                    continue
                }
                val clean = normalizeCaptureUrl(absolute)
                val path = runCatching { URL(clean).path.lowercase() }.getOrDefault("")
                if (!Regex("(logout|log-out|signout|sign-out|delete|remove|unsubscribe|checkout|payment|purchase|cancel)").containsMatchIn(path)) {
                    if (discovered.add(clean)) captureFoundCount++
                    if (clean !in captureVisited && clean !in captureQueue && captureVisited.size + captureQueue.size < capturePageLimit) {
                        captureQueue.add(clean)
                    }
                }
            }
            capturePageLinks[normalized] = discovered
        }
        continueCapture()
    }

    private fun continueCapture() {
        if (!captureActive) return
        if (capturePages.size >= capturePageLimit || captureQueue.isEmpty()) {
            captureActive = false
            captureHandler.removeCallbacksAndMessages(null)
            captureDownloadsSuspended = true
            captureWebView?.stopLoading()
            destroyCaptureWebView()
            KennyFloatingService.updateArchiveCount(capturePages.size)
            KennyFloatingService.updateProgress(0, 0)
            if (captureSearchQuery.isNotBlank()) {
                captureSearchResults = capturePages.keys.filterTo(linkedSetOf()) { key ->
                    val page = capturePages[key]
                    page != null && (page.first.contains(captureSearchQuery, true) || page.second.contains(captureSearchQuery, true))
                }
                showSearchResults()
            } else {
                captureExportSelection = null
                askArchiveName()
            }
            return
        }
        val next = captureQueue.removeFirst()
        if (next in captureVisited) {
            continueCapture()
            return
        }
        captureToken++
        // Chaque page repart avec un état de ressources vierge ; l'autorisation est réémise
        // après inspection de la page et vérification qu'aucun CAPTCHA n'est actif.
        val crawler = captureWebView ?: run { captureActive = false; return }
        crawler.evaluateJavascript("window.__kennyArchiveStartAssets=false;window.__kennyArchiveAssetsReady=false;window.__kennyArchiveAssetsLoading=false;window.__kennyArchiveAssets=[];", null)
        crawler.loadUrl(next)
    }

    private fun showSearchResults() {
        val results = captureSearchResults.toList()
        val labels = results.map { key ->
            val page = capturePages[key]
            (page?.first?.takeIf { it.isNotBlank() } ?: "Page sans titre") + "\n" + key
        }.toTypedArray()
        val message = "Recherche : « " + captureSearchQuery + " »\n" + results.size + " page(s) trouvée(s) sur " + capturePages.size + " page(s) explorée(s). Limite : 2 000 pages."
        AlertDialog.Builder(this)
            .setTitle("Résultats de recherche Kenny")
            .setMessage(message)
            .setItems(labels) { _, index -> if (index in results.indices) web.loadUrl(results[index]) }
            .setPositiveButton("Télécharger les résultats") { _, _ ->
                val selected = linkedSetOf<String>()
                val pending = ArrayDeque<String>()
                results.forEach { if (selected.add(it)) pending.add(it) }
                while (pending.isNotEmpty()) {
                    val parent = pending.removeFirst()
                    capturePageLinks[parent].orEmpty().forEach { child ->
                        if (child in capturePages && selected.add(child)) pending.add(child)
                    }
                }
                captureExportSelection = selected
                askArchiveName()
            }
            .setNeutralButton("Télécharger tout le site") { _, _ ->
                captureExportSelection = null
                askArchiveName()
            }
            .setNegativeButton("Fermer", null)
            .show()
    }

    private fun exportCaptureZip(fileName: String) {
        Thread {
            try {
                val selected = captureExportSelection
                val snapshot = capturePages.filterKeys { selected == null || it in selected }
                val assetSnapshot = captureAssets.toMap()
                val paths = snapshot.keys.withIndex().associate { it.value to "pages/page_%04d.html".format(it.index + 1) }
                val writeZip: (ZipOutputStream) -> Unit = { zip ->
                    val index = StringBuilder("<!doctype html><html lang=\"fr\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Archive Kenny</title><body><h1>Archive Kenny</h1><ul>")
                    snapshot.forEach { (pageUrl, pair) ->
                        val local = paths[pageUrl] ?: return@forEach
                        val safeTitle = pair.first.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\"","&quot;")
                        index.append("<li><a href=\"").append(local).append("\">").append(safeTitle).append("</a></li>")
                        var html = pair.second
                        paths.forEach { (remote, target) ->
                            val relative = target.substringAfterLast("/")
                            html = html.replace(remote, relative)
                        }
                        assetSnapshot.forEach { (remote, asset) ->
                            html = html.replace(remote, "../" + asset.first)
                        }
                        zip.putNextEntry(ZipEntry(local)); zip.write(html.toByteArray(Charsets.UTF_8)); zip.closeEntry()
                    }
                    val siteMap = JSONArray()
                    snapshot.forEach { (pageUrl, pair) ->
                        val page = JSONObject().put("url", pageUrl).put("title", pair.first)
                        val links = JSONArray()
                        Regex("""(?is)<a\b[^>]*?href\s*=\s*(['"])(.*?)\1""").findAll(pair.second).forEach { match ->
                            val href = match.groupValues[2].replace("&amp;", "&").trim()
                            if (href.isNotBlank()) links.put(JSONObject().put("url", runCatching { URL(URL(pageUrl), href).toExternalForm() }.getOrDefault(href)).put("label", match.value.replace(Regex("<[^>]+>"), " ").replace(Regex("\\s+"), " ").trim()))
                        }
                        page.put("links", links)
                        val buttons = JSONArray()
                        Regex("""(?is)<button\b([^>]*)>(.*?)</button>""").findAll(pair.second).forEach { match ->
                            val label = match.groupValues[2].replace(Regex("<[^>]+>"), " ").replace(Regex("\\s+"), " ").trim()
                            buttons.put(JSONObject().put("label", label).put("attributes", match.groupValues[1]))
                        }
                        Regex("""(?is)<input\b([^>]*type\s*=\s*['"]?(?:button|submit|reset)['"]?[^>]*)>""").findAll(pair.second).forEach { match ->
                            val attrs = match.groupValues[1]
                            val label = Regex("""(?i)value\s*=\s*['"]([^'"]*)""").find(attrs)?.groupValues?.get(1).orEmpty()
                            buttons.put(JSONObject().put("label", label).put("type", "input").put("attributes", attrs))
                        }
                        page.put("buttons", buttons)
                        siteMap.put(page)
                    }
                    zip.putNextEntry(ZipEntry("site-map.json"))
                    zip.write(siteMap.toString(2).toByteArray(Charsets.UTF_8))
                    zip.closeEntry()
                    assetSnapshot.forEach { (remoteUrl, asset) ->
                        val bytes = if (asset.second.equals("text/css", true) || asset.first.endsWith(".css")) {
                            rewriteCssResourceReferences(String(asset.third, Charsets.UTF_8), remoteUrl, assetSnapshot).toByteArray(Charsets.UTF_8)
                        } else asset.third
                        zip.putNextEntry(ZipEntry(asset.first)); zip.write(bytes); zip.closeEntry()
                    }
                    index.append("</ul></body></html>")
                    zip.putNextEntry(ZipEntry("index.html")); zip.write(index.toString().toByteArray(Charsets.UTF_8)); zip.closeEntry()
                    val readme = "Archive Kenny\nPages HTML capturées après validation manuelle du site.\nOuvre index.html pour naviguer entre les pages enregistrées.\nLes scripts/styles/images distants peuvent nécessiter une connexion.\n"
                    zip.putNextEntry(ZipEntry("README.txt")); zip.write(readme.toByteArray()); zip.closeEntry()
                }
                if (android.os.Build.VERSION.SDK_INT >= 29) {
                    val values = ContentValues().apply {
                        put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                        put(MediaStore.MediaColumns.MIME_TYPE, "application/zip")
                        put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
                        put(MediaStore.MediaColumns.IS_PENDING, 1)
                    }
                    val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: throw IllegalStateException("Création du ZIP impossible")
                    contentResolver.openOutputStream(uri)?.use { raw -> ZipOutputStream(BufferedOutputStream(raw)).use(writeZip) } ?: throw IllegalStateException("Écriture du ZIP impossible")
                    contentResolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
                } else {
                    val out = File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), fileName)
                    out.parentFile?.mkdirs()
                    FileOutputStream(out).use { raw -> ZipOutputStream(BufferedOutputStream(raw)).use(writeZip) }
                }
                runOnUiThread {
                    capturePages.clear()
                    captureAssets.clear()
                    captureSearchResults.clear()
                    captureExportSelection = null
                    capturePageLinks.clear()
                    KennyFloatingService.updateArchiveCount(0)
                    KennyFloatingService.updateProgress(0, 0)
                    Toast.makeText(this, "Archive créée : Téléchargements/$fileName • ${snapshot.size} pages", Toast.LENGTH_LONG).show()
                }
            } catch (e: Exception) {
                runOnUiThread {
                    KennyFloatingService.updateProgress(0, 0)
                    Toast.makeText(this, "Erreur d'archive : ${e.message}", Toast.LENGTH_LONG).show()
                }
            }
        }.start()
    }

    private fun iconButton(label:String, action:()->Unit)=Button(this).apply {
        text=label; textSize=20f; minWidth=42; minimumHeight=44; setTextColor(Color.rgb(225,190,255)); setBackgroundColor(Color.rgb(35,12,69))
        setPadding(4,0,4,0)
        setOnClickListener { action() }
    }

    private fun navigate(raw:String) {
        val value=raw.trim(); if(value.isEmpty()) return
        if (::quickActions.isInitialized) quickActions.visibility = View.GONE
        val url=if(value.matches(Regex("(?i)^[a-z][a-z0-9+.-]*://.*"))) value
            else if(value.contains(".") && !value.contains(" ")) "https://$value"
            else "https://www.google.com/search?q="+Uri.encode(value)
        address.setText(url); web.loadUrl(url)
    }


    /** Local-only command console. It does not establish a ChatGPT connection. */
    private fun showBridgePanel() {
        val actions = arrayOf("Rechercher / naviguer", "Ouvrir un nouvel onglet", "Voir les onglets ouverts", "Lire le texte de la page", "Afficher les liens de la page", "Lancer l'exploration / archivage", "État de l'exploration")
        AlertDialog.Builder(this)
            .setTitle("Pont Kenny • commandes locales")
            .setMessage("État : mode local uniquement\nChatGPT distant : non connecté\nRelais sécurisé : à déployer\n\nLes commandes ci-dessous sont exécutées sur ce téléphone.")
            .setItems(actions) { _, index ->
                when (index) {
                    0 -> {
                        val query = EditText(this).apply { hint = "Adresse web ou recherche"; setSingleLine(true); setText(address.text) }
                        AlertDialog.Builder(this).setTitle("Rechercher avec Kenny").setView(query)
                            .setPositiveButton("Exécuter") { _, _ -> navigate(query.text.toString()) }
                            .setNegativeButton("Annuler", null).show()
                    }
                    1 -> createTab(homeUrl)
                    2 -> showTabs()
                    3 -> readActivePage()
                    4 -> showActivePageLinks()
                    5 -> {
                        val current = web.url.orEmpty()
                        if (current.isBlank()) Toast.makeText(this, "Ouvre d'abord un site.", Toast.LENGTH_SHORT).show()
                        else showCaptureChoice(current)
                    }
                    6 -> showCaptureControls()
                }
            }
            .setNegativeButton("Fermer", null).show()
    }

    private fun readActivePage() {
        web.evaluateJavascript("(function(){return document.body ? document.body.innerText : '';})()") { raw ->
            val content = runCatching { JSONTokener(raw ?: "\"\\\"\\\"").nextValue() as? String }.getOrNull().orEmpty()
            val clipped = content.take(12000)
            AlertDialog.Builder(this).setTitle(web.title?.take(100) ?: "Texte de la page")
                .setMessage(if (clipped.isBlank()) "Aucun texte lisible sur cette page." else clipped + if (content.length > clipped.length) "\n\n[Texte tronqué à 12 000 caractères]" else "")
                .setPositiveButton("OK", null).show()
        }
    }

    private fun showActivePageLinks() {
        web.evaluateJavascript("(function(){return JSON.stringify(Array.from(document.querySelectorAll('a[href]')).map(a=>({label:(a.innerText||a.getAttribute('aria-label')||a.href).trim().slice(0,180),href:a.href})).filter(x=>x.href.startsWith('http')).slice(0,100));})()") { raw ->
            val encoded = runCatching { JSONTokener(raw ?: "\"\\\"\\\"").nextValue() as? String }.getOrNull().orEmpty()
            val links = runCatching { JSONArray(encoded) }.getOrNull()
            if (links == null || links.length() == 0) {
                AlertDialog.Builder(this).setMessage("Aucun lien HTTP(S) détecté dans la page.").setPositiveButton("OK", null).show()
                return@evaluateJavascript
            }
            val urls = (0 until links.length()).map { i -> links.optJSONObject(i) ?: JSONObject() }
            val labels = urls.mapIndexed { i, item ->
                (i + 1).toString() + ". " + item.optString("label", "Lien").ifBlank { "Lien sans titre" } + "\n" + item.optString("href")
            }.toTypedArray()
            AlertDialog.Builder(this).setTitle("Liens détectés (" + urls.size + ")").setItems(labels) { _, selected ->
                val target = urls[selected].optString("href")
                AlertDialog.Builder(this).setTitle("Ouvrir ce lien ?").setMessage(target)
                    .setPositiveButton("Ouvrir") { _, _ -> navigate(target) }
                    .setNegativeButton("Annuler", null).show()
            }.setNegativeButton("Fermer", null).show()
        }
    }

    private fun showMenu(anchor:View) {
        val popup=PopupMenu(this,anchor)
        listOf("Pont ChatGPT / commandes locales","Nouvel onglet","Onglets ouverts","Partager la page","Copier l'adresse","Téléchargements","Favoris","Historique","Version ordinateur","Bouton flottant Kenny","Paramètres","À propos").forEach { popup.menu.add(it) }
        popup.setOnMenuItemClickListener {
            when(it.title.toString()) {
                "Pont ChatGPT / commandes locales" -> showBridgePanel()
                "Nouvel onglet" -> createTab(homeUrl)
                "Onglets ouverts" -> showTabs()
                "Partager la page" -> { startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT,web.url ?: ""), "Partager")); }
                "Copier l'adresse" -> { (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("URL",web.url ?: "")); Toast.makeText(this,"Adresse copiée",Toast.LENGTH_SHORT).show() }
                "Historique" -> showHistory()
                "Favoris" -> showBookmarks()
                "Version ordinateur" -> { desktop=!desktop; web.settings.userAgentString=if(desktop) web.settings.userAgentString.replace("Mobile","") else WebSettings.getDefaultUserAgent(this); web.settings.useWideViewPort=desktop; web.settings.loadWithOverviewMode=desktop; web.reload() }
                "Téléchargements" -> startActivity(Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS))
                "Bouton flottant Kenny" -> startActivity(Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS))
                "Paramètres" -> showSettings()
                "À propos" -> AlertDialog.Builder(this).setMessage("Kenny Browser 1.1\nNavigation multi-onglets et fenêtres secondaires. Les CAPTCHA sont résolus manuellement dans la page.").setPositiveButton("OK",null).show()
            }; true
        }; popup.show()
    }
    private fun showHistory() {
        val items=history.distinct().asReversed().toTypedArray()
        AlertDialog.Builder(this).setTitle("Historique").setItems(items){_,i->web.loadUrl(items[i])}.setNegativeButton("Fermer",null).show()
    }
    private fun showBookmarks() {
        val prefs=getSharedPreferences("browser",MODE_PRIVATE); val saved=prefs.getStringSet("bookmarks", emptySet())!!.toList().toTypedArray()
        AlertDialog.Builder(this).setTitle("Favoris").setItems(saved){_,i->web.loadUrl(saved[i])}.setPositiveButton("Ajouter cette page"){_,_->prefs.edit().putStringSet("bookmarks",(saved.toSet()+ (web.url ?: "")).toSet()).apply()}.setNegativeButton("Fermer",null).show()
    }
    private fun showSettings() {
        AlertDialog.Builder(this).setTitle("Paramètres").setItems(arrayOf("Effacer cookies et données du site","Activer/désactiver JavaScript","Retour")){_,i->
            when(i){0->AlertDialog.Builder(this).setMessage("Effacer les cookies de Kenny Browser ?").setPositiveButton("Effacer"){_,_->CookieManager.getInstance().removeAllCookies { CookieManager.getInstance().flush(); webViews.forEach { it.clearCache(true); it.clearHistory() } }}.setNegativeButton("Annuler",null).show()
            1->{web.settings.javaScriptEnabled=!web.settings.javaScriptEnabled;Toast.makeText(this,"JavaScript : ${web.settings.javaScriptEnabled}",Toast.LENGTH_SHORT).show()}
            }
        }.show()
    }
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack()
        else if (webViews.size > 1) closeTab(web)
        else super.onBackPressed()
    }
    override fun onSaveInstanceState(outState:Bundle) { super.onSaveInstanceState(outState); if (::web.isInitialized) outState.putString("url",web.url) }
    override fun onDestroy() {
        captureActive = false
        captureDownloadsSuspended = true
        captureDownloadThread?.interrupt()
        captureAssetConnection?.disconnect()
        captureHandler.removeCallbacksAndMessages(null)
        destroyCaptureWebView()
        captchaInspector.close()
        runCatching { unregisterReceiver(captureReceiver) }
        webViews.toList().forEach { it.stopLoading(); it.destroy() }
        webViews.clear()
        super.onDestroy()
    }
}