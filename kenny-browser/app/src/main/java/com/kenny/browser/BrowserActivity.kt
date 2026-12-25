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
import android.graphics.Color
import android.view.Gravity
import android.widget.FrameLayout

class BrowserActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var address: EditText
    private lateinit var progress: ProgressBar
    private lateinit var title: TextView
    private lateinit var back: Button
    private lateinit var forward: Button
    private lateinit var tabs: Button
    private lateinit var webContainer: FrameLayout
    private val webViews = mutableListOf<WebView>()
    private val tabTitles = mutableMapOf<WebView, String>()
    private val history = mutableListOf<String>()
    private var homeUrl = "https://www.google.com"
    private var desktop = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildBrowser()
        val initialUrl = savedInstanceState?.getString("url") ?: homeUrl
        createTab(initialUrl)
    }

    private fun buildBrowser() {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.WHITE) }
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(6,6,6,4) }
        address = EditText(this).apply {
            hint = "Rechercher ou saisir une adresse"; setSingleLine(true)
            textSize = 15f; setSelectAllOnFocus(true)
            imeOptions = EditorInfo.IME_ACTION_GO
            setBackgroundColor(Color.rgb(245,246,248))
            setOnEditorActionListener { _, action, event ->
                if (action == EditorInfo.IME_ACTION_GO || event?.keyCode == KeyEvent.KEYCODE_ENTER) { navigate(text.toString()); true } else false
            }
        }
        val go = Button(this).apply { text = "OK"; setOnClickListener { navigate(address.text.toString()) } }
        top.addView(address, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)); top.addView(go)
        val tools = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        back = iconButton("‹") { if (web.canGoBack()) web.goBack() }
        forward = iconButton("›") { if (web.canGoForward()) web.goForward() }
        val refresh = iconButton("↻") { web.reload() }
        val home = iconButton("⌂") { web.loadUrl(homeUrl) }
        tabs = Button(this).apply { text = "Onglets 0"; setOnClickListener { showTabs() } }
        val newTab = Button(this).apply { text = "+"; setOnClickListener { createTab(homeUrl) } }
        val menu = Button(this).apply { text = "⋮"; setOnClickListener { showMenu(it) } }
        listOf(back,forward,refresh,home,newTab,tabs,menu).forEach { tools.addView(it) }
        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max=100; visibility=View.GONE }
        title = TextView(this).apply { text="Kenny Browser"; textSize=12f; setPadding(10,3,10,3); setTextColor(Color.DKGRAY) }
        webContainer = FrameLayout(this)
        root.addView(top); root.addView(tools); root.addView(progress,LinearLayout.LayoutParams(-1,4)); root.addView(title); root.addView(webContainer,LinearLayout.LayoutParams(-1,0,1f))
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
                val uri=request?.url ?: return false
                if (uri.scheme=="http" || uri.scheme=="https") return false
                return try { startActivity(Intent(Intent.ACTION_VIEW,uri)); true } catch (_: Exception) { true }
            }
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                if (view === web) {
                    if (!url.isNullOrBlank()) address.setText(url)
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
            }
            override fun onReceivedError(view: WebView?, request: WebResourceRequest?, error: WebResourceError?) {
                if(view === web && request?.isForMainFrame==true) Toast.makeText(this@BrowserActivity,"Erreur réseau : ${error?.description}",Toast.LENGTH_LONG).show()
            }
            override fun onReceivedHttpError(view: WebView?, request: WebResourceRequest?, response: WebResourceResponse?) {
                if(view === web && request?.isForMainFrame==true && (response?.statusCode ?: 200)>=400) title.text="HTTP ${response?.statusCode} • ${response?.reasonPhrase}"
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

    private fun iconButton(label:String, action:()->Unit)=Button(this).apply {
        text=label; textSize=20f; minWidth=42; minimumHeight=44
        setPadding(4,0,4,0)
        setOnClickListener { action() }
    }

    private fun navigate(raw:String) {
        val value=raw.trim(); if(value.isEmpty()) return
        val url=if(value.matches(Regex("(?i)^[a-z][a-z0-9+.-]*://.*"))) value
            else if(value.contains(".") && !value.contains(" ")) "https://$value"
            else "https://www.google.com/search?q="+Uri.encode(value)
        address.setText(url); web.loadUrl(url)
    }

    private fun showMenu(anchor:View) {
        val popup=PopupMenu(this,anchor)
        listOf("Nouvel onglet","Onglets ouverts","Partager la page","Copier l'adresse","Téléchargements","Favoris","Historique","Version ordinateur","Paramètres","À propos").forEach { popup.menu.add(it) }
        popup.setOnMenuItemClickListener {
            when(it.title.toString()) {
                "Nouvel onglet" -> createTab(homeUrl)
                "Onglets ouverts" -> showTabs()
                "Partager la page" -> { startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT,web.url ?: ""), "Partager")); }
                "Copier l'adresse" -> { (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("URL",web.url ?: "")); Toast.makeText(this,"Adresse copiée",Toast.LENGTH_SHORT).show() }
                "Historique" -> showHistory()
                "Favoris" -> showBookmarks()
                "Version ordinateur" -> { desktop=!desktop; web.settings.userAgentString=if(desktop) web.settings.userAgentString.replace("Mobile","") else WebSettings.getDefaultUserAgent(this); web.settings.useWideViewPort=desktop; web.settings.loadWithOverviewMode=desktop; web.reload() }
                "Téléchargements" -> startActivity(Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS))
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
    override fun onDestroy() { webViews.toList().forEach { it.stopLoading(); it.destroy() }; webViews.clear(); super.onDestroy() }
}
