package com.kenny.browser

import android.app.Activity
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

class BrowserActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var address: EditText
    private lateinit var progress: ProgressBar
    private lateinit var title: TextView
    private lateinit var back: ImageButton
    private lateinit var forward: ImageButton
    private lateinit var refresh: ImageButton
    private lateinit var home: ImageButton
    private lateinit var tabs: Button
    private val history = mutableListOf<String>()
    private var homeUrl = "https://www.google.com"
    private var desktop = false
    private var currentTabCount = 1

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildBrowser()
        if (savedInstanceState == null) web.loadUrl(homeUrl)
    }

    private fun buildBrowser() {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.WHITE) }
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(6,6,6,4) }
        address = EditText(this).apply {
            hint = "Rechercher ou saisir une adresse"; singleLine = true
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
        refresh = iconButton("↻") { web.reload() }
        home = iconButton("⌂") { web.loadUrl(homeUrl) }
        tabs = Button(this).apply { text = "Onglets 1"; setOnClickListener { showTabInfo() } }
        val menu = Button(this).apply { text = "⋮"; setOnClickListener { showMenu(it) } }
        listOf(back,forward,refresh,home).forEach { tools.addView(it) }
        tools.addView(tabs); tools.addView(menu)
        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max=100; visibility=View.GONE }
        title = TextView(this).apply { text="Kenny Browser"; textSize=12f; setPadding(10,3,10,3); setTextColor(Color.DKGRAY) }
        web = WebView(this)
        web.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true; databaseEnabled = true
            loadsImagesAutomatically = true; javaScriptCanOpenWindowsAutomatically = true
            setSupportMultipleWindows(true); builtInZoomControls = true; displayZoomControls = false
            mediaPlaybackRequiresUserGesture = true
            allowFileAccess = false; allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            userAgentString = WebSettings.getDefaultUserAgent(this@BrowserActivity)
        }
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true)
        web.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(view: WebView?, newProgress: Int) {
                progress.progress=newProgress; progress.visibility=if(newProgress<100) View.VISIBLE else View.GONE
                back.isEnabled=web.canGoBack(); forward.isEnabled=web.canGoForward()
            }
            override fun onReceivedTitle(view: WebView?, pageTitle: String?) { title.text=pageTitle ?: "Kenny Browser" }
            override fun onReceivedIcon(view: WebView?, icon: Bitmap?) {}
            override fun onCreateWindow(view: WebView?, isDialog: Boolean, isUserGesture: Boolean, resultMsg: android.os.Message?): Boolean {
                Toast.makeText(this@BrowserActivity,"Ouvre le lien dans un nouvel onglet via le menu du site si nécessaire.",Toast.LENGTH_SHORT).show()
                return false
            }
            override fun onPermissionRequest(request: PermissionRequest?) {
                // Les permissions web (caméra/micro) ne sont jamais accordées automatiquement.
                request?.deny()
            }
        }
        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val uri=request?.url ?: return false
                if (uri.scheme=="http" || uri.scheme=="https") return false
                return try { startActivity(Intent(Intent.ACTION_VIEW,uri)); true } catch (_: Exception) { true }
            }
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                if (!url.isNullOrBlank()) address.setText(url)
                progress.visibility=View.VISIBLE
            }
            override fun onPageFinished(view: WebView?, url: String?) {
                if (!url.isNullOrBlank()) { address.setText(url); if(history.lastOrNull()!=url) history.add(url) }
                CookieManager.getInstance().flush()
                back.isEnabled=web.canGoBack(); forward.isEnabled=web.canGoForward()
            }
            override fun onReceivedError(view: WebView?, request: WebResourceRequest?, error: WebResourceError?) {
                if(request?.isForMainFrame==true) Toast.makeText(this@BrowserActivity,"Erreur réseau : ${error?.description}",Toast.LENGTH_LONG).show()
            }
            override fun onReceivedHttpError(view: WebView?, request: WebResourceRequest?, response: WebResourceResponse?) {
                if(request?.isForMainFrame==true && (response?.statusCode ?: 200)>=400) title.text="HTTP ${response?.statusCode} • ${response?.reasonPhrase}"
            }
        }
        root.addView(top); root.addView(tools); root.addView(progress,LinearLayout.LayoutParams(-1,4)); root.addView(title); root.addView(web,LinearLayout.LayoutParams(-1,0,1f))
        setContentView(root)
    }

    private fun iconButton(label:String, action:()->Unit)=ImageButton(this).apply {
        contentDescription=label; setImageDrawable(null); background=null; minimumWidth=42; minimumHeight=44
        setOnClickListener { action() }
        val text=TextView(this@BrowserActivity).apply { this.text=label; textSize=26f; gravity=Gravity.CENTER; setTextColor(Color.DKGRAY) }
        addView(text,FrameLayoutParamsCompat())
    }
    private fun FrameLayoutParamsCompat()=android.widget.FrameLayout.LayoutParams(-1,-1)

    private fun navigate(raw:String) {
        val value=raw.trim(); if(value.isEmpty()) return
        val url=if(value.matches(Regex("(?i)^[a-z][a-z0-9+.-]*://.*"))) value
            else if(value.contains(".") && !value.contains(" ")) "https://$value"
            else "https://www.google.com/search?q="+Uri.encode(value)
        address.setText(url); web.loadUrl(url)
    }

    private fun showMenu(anchor:View) {
        val popup=PopupMenu(this,anchor)
        listOf("Nouvel onglet (aperçu)","Partager la page","Copier l'adresse","Téléchargements","Favoris","Historique","Version ordinateur","Paramètres","À propos").forEach { popup.menu.add(it) }
        popup.setOnMenuItemClickListener {
            when(it.title.toString()) {
                "Partager la page" -> { startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT,web.url ?: ""), "Partager")); }
                "Copier l'adresse" -> { (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("URL",web.url ?: "")); Toast.makeText(this,"Adresse copiée",Toast.LENGTH_SHORT).show() }
                "Historique" -> showHistory()
                "Favoris" -> showBookmarks()
                "Version ordinateur" -> { desktop=!desktop; web.settings.userAgentString=if(desktop) web.settings.userAgentString.replace("Mobile","") else WebSettings.getDefaultUserAgent(this); web.settings.useWideViewPort=desktop; web.settings.loadWithOverviewMode=desktop; web.reload() }
                "Téléchargements" -> startActivity(Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS))
                "Paramètres" -> showSettings()
                "À propos" -> AlertDialog.Builder(this).setMessage("Kenny Browser 1.0\nNavigateur de test indépendant. Les CAPTCHA sont résolus manuellement dans la page.").setPositiveButton("OK",null).show()
                else -> showTabInfo()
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
            when(i){0->AlertDialog.Builder(this).setMessage("Effacer les cookies de Kenny Browser ?").setPositiveButton("Effacer"){_,_->CookieManager.getInstance().removeAllCookies { CookieManager.getInstance().flush(); web.clearCache(true); web.clearHistory() }}.setNegativeButton("Annuler",null).show()
            1->{web.settings.javaScriptEnabled=!web.settings.javaScriptEnabled;Toast.makeText(this,"JavaScript : ${web.settings.javaScriptEnabled}",Toast.LENGTH_SHORT).show()}
            }
        }.show()
    }
    private fun showTabInfo() { AlertDialog.Builder(this).setTitle("Onglets").setMessage("Cette première version de test utilise un onglet WebView. La gestion multi-onglets complète sera ajoutée après validation du moteur CAPTCHA.").setPositiveButton("OK",null).show() }
    override fun onBackPressed() { if(web.canGoBack()) web.goBack() else super.onBackPressed() }
    override fun onSaveInstanceState(outState:Bundle) { super.onSaveInstanceState(outState); outState.putString("url",web.url) }
    override fun onDestroy() { web.destroy(); super.onDestroy() }
}
