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
import android.os.Environment
import android.content.ContentValues
import android.provider.MediaStore
import android.webkit.*
import android.widget.*
import android.view.ViewGroup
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
        private const val NOTIFICATION_CHANNEL = "kenny_explorer_status"
        private const val NOTIFICATION_ID = 7301
    }
    private lateinit var web: WebView
    private lateinit var status: TextView
    private lateinit var urlInput: EditText
    private lateinit var resumeButton: Button
    private var currentUrl = ""
    private val mainHandler = Handler(Looper.getMainLooper())
    private var waitingForHuman = false
    private var challengeDetected = false
    private var clearVerificationChecks = 0
    private var pageCheckToken = 0
    private val visited = linkedSetOf<String>()
    private val queue = ArrayDeque<String>()
    private val files = java.util.Collections.synchronizedMap(linkedMapOf<String, ByteArray>())
    private val downloads = CopyOnWriteArrayList<Future<*>>()
    private val executor = Executors.newFixedThreadPool(3)
    private var running = false
    private val pageLimit = 60
    private var originHost = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(16,16,16,16) }
        urlInput = EditText(this).apply { hint = "https://exemple.com"; setSingleLine(true) }
        val start = Button(this).apply { text = "Démarrer l'exploration"; setOnClickListener { begin() } }
        val stop = Button(this).apply { text = "Arrêter et créer le ZIP"; setOnClickListener { running = false; waitingForHuman = false; exportZip() } }
        resumeButton = Button(this).apply { text = "Revérifier après intervention"; isEnabled = false; setOnClickListener { if (waitingForHuman) { clearVerificationChecks = 0; status.text = "Nouvelle vérification en cours…"; pollHumanVerification() } } }
        status = TextView(this).apply { text = "Prêt — archivez uniquement les sites que vous êtes autorisé à explorer." }
        web = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            settings.allowFileAccess = false
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    if (running && url != null) {
                        currentUrl = url
                        val token = ++pageCheckToken
                        // Laisser les scripts de sécurité et les widgets CAPTCHA s'initialiser.
                        mainHandler.postDelayed({
                            if (running && token == pageCheckToken && currentUrl == url) {
                                checkPageBeforeCapture(url, token)
                            }
                        }, 3500)
                    }
                }
            }
        }
        root.addView(urlInput); root.addView(start); root.addView(stop); root.addView(resumeButton); root.addView(status)
        root.addView(web, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        setContentView(root)
        createNotificationChannel()
        checkAccessibilityActivation()
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7302)
        }
        handleIncomingIntent(intent)
    }

    override fun onNewIntent(incoming: Intent) {
        super.onNewIntent(incoming)
        handleIncomingIntent(incoming)
    }

    private fun handleIncomingIntent(incoming: Intent) {
        val approved = incoming.getBooleanExtra(EXTRA_USER_APPROVED, false)
        val sharedUrl = incoming.getStringExtra(EXTRA_START_URL)
        if (approved && !sharedUrl.isNullOrBlank()) {
            urlInput.setText(sharedUrl)
            status.text = "URL reçue depuis Chrome. Autorisation de collecte confirmée."
            mainHandler.postDelayed({ if (!isFinishing) begin() }, 350)
        }
    }

    private fun checkAccessibilityActivation() {
        val component = ComponentName(this, ExplorerAccessibilityService::class.java).flattenToString()
        val enabled = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES)
            ?.split(':')?.any { it.equals(component, ignoreCase = true) } == true
        if (!enabled) {
            android.app.AlertDialog.Builder(this)
                .setTitle("Activer le bouton flottant")
                .setMessage("Pour utiliser Kenny depuis Chrome, active son service d'accessibilité dans les paramètres Android. Kenny ne doit lire que l'adresse de la page Chrome lorsque tu demandes une collecte.")
                .setPositiveButton("Activer") { _, _ ->
                    startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                }
                .setNegativeButton("Plus tard", null)
                .show()
        }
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
        val notification = builder.setSmallIcon(android.R.drawable.stat_sys_download)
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

    private fun begin() {
        val raw = urlInput.text.toString().trim()
        val parsed = runCatching { URL(if (raw.startsWith("https://")) raw else "https://$raw") }.getOrNull()
        if (parsed == null || parsed.protocol != "https") { status.text = "Adresse HTTPS invalide."; return }
        visited.clear(); queue.clear(); files.clear(); downloads.clear()
        originHost = parsed.host
        queue.add(parsed.toString()); running = true
        showStatusNotification("Collecte démarrée", "0 page téléchargée • objectif maximum : $pageLimit", true)
        loadNext()
    }

    private fun loadNext() {
        if (!running || queue.isEmpty() || visited.size >= pageLimit) {
            running = false
            status.text = "Exploration arrêtée/terminée : ${visited.size} pages. Préparation du ZIP…"
            showStatusNotification("Collecte terminée", "${visited.size} pages visitées • préparation du ZIP", false)
            exportZip(); return
        }
        val next = queue.removeFirst()
        if (!visited.add(next)) { loadNext(); return }
        currentUrl = next
        web.loadUrl(next)
    }

    private fun capture(url: String) {
        val n = visited.size.toString().padStart(4, '0')
        val script = """(function(){
          const links=[...document.querySelectorAll('a[href]')].map(a=>a.href);
          const images=[...document.images].map(i=>i.currentSrc||i.src).filter(Boolean);
          const text=document.body?document.body.innerText:'';
          const clues=['captcha','verify you are human','are you a robot','unusual traffic','security check','checking your browser','just a moment','attention required'];
          const title=(document.title||'').toLowerCase(), body=text.toLowerCase();
          const challengeNode=!!document.querySelector('#challenge-form,#cf-challenge-running,.cf-browser-verification,iframe[src*="challenges.cloudflare.com"],input[name="cf-turnstile-response"]');
          const captcha=challengeNode||clues.some(x=>title.includes(x)||body.includes(x));
          return JSON.stringify({title:document.title,text,html:'<!doctype html>'+document.documentElement.outerHTML,links,images,captcha});
        })();"""
        web.evaluateJavascript(script) { encoded ->
            try {
                val payload = org.json.JSONTokener(encoded).nextValue() as? String ?: ""
                val data = JSONObject(payload)
                val title = data.optString("title")
                val text = data.optString("text")
                if (data.optBoolean("captcha")) {
                    running = false
                    waitingForHuman = true
                    runOnUiThread { resumeButton.isEnabled = true; status.text = "Blocage / vérification détecté. La page reste ouverte : résolvez le CAPTCHA ou Cloudflare ici. Reprise automatique dès que le contrôle disparaît." }
                    pollHumanVerification()
                    return@evaluateJavascript
                }
                runOnUiThread { resumeButton.isEnabled = false }
                files["pages/$n.txt"] = text.toByteArray(Charsets.UTF_8)
                files["pages/$n.html"] = data.optString("html").toByteArray(Charsets.UTF_8)
                files["pages/$n.json"] = JSONObject().put("url", url).put("title", title).toString(2).toByteArray()
                val links = data.optJSONArray("links") ?: JSONArray()
                for (i in 0 until links.length()) {
                    val candidate = links.optString(i)
                    val u = runCatching { URL(candidate) }.getOrNull()
                    if (u != null && u.protocol == "https" && u.host == originHost &&
                        candidate !in visited && queue.none { it == candidate }) queue.add(candidate)
                }
                val images = data.optJSONArray("images") ?: JSONArray()
                for (i in 0 until minOf(images.length(), 20)) {
                    val imageUrl = images.optString(i)
                    if (imageUrl.startsWith("https://")) downloads.add(executor.submit { fetchImage(imageUrl, n, i) })
                }
                status.text = "Pages : ${visited.size} • Liens en attente : ${queue.size} • Fichiers : ${files.size}"
                showStatusNotification("Kenny collecte", "${visited.size} pages visitées • ${queue.size} liens en attente", true)
            } catch (e: Exception) {
                files["pages/$n-error.txt"] = "Extraction partielle : ${e.message}".toByteArray()
            }
            loadNext()
        }
    }


    // Detecte un vrai écran de défi sans considérer le simple mot "captcha"
    // dans le contenu d'un site comme une preuve de blocage.
    private fun checkPageBeforeCapture(url: String, token: Int) {
        if (!running || isFinishing || token != pageCheckToken) return
        val check = """(function(){
          const title=(document.title||'').toLowerCase();
          const body=(document.body?document.body.innerText:'').toLowerCase();
          const selectors='#challenge-form,#cf-challenge-running,.cf-browser-verification,#challenge-stage,#cf-wrapper,iframe[src*="challenges.cloudflare.com"],input[name="cf-turnstile-response"],.cf-turnstile,form[action*="challenge"],script[src*="/cdn-cgi/challenge-platform/"]';
          const node=!!document.querySelector(selectors);
          const phrases=['verify you are human','are you a robot','unusual traffic','security check','checking your browser','just a moment','attention required'];
          const blocked=node||phrases.some(x=>title.includes(x)||body.includes(x))||location.pathname.includes('/cdn-cgi/challenge-platform/');
          return JSON.stringify({blocked,ready:document.readyState==='complete',length:body.length});
        })();"""
        web.evaluateJavascript(check) { value ->
            if (!running || token != pageCheckToken) return@evaluateJavascript
            val json = parseCheckResult(value)
            if (json.optBoolean("blocked", true)) {
                challengeDetected = true
                waitingForHuman = true
                running = false
                clearVerificationChecks = 0
                runOnUiThread {
                    resumeButton.isEnabled = true
                    status.text = "Vérification Cloudflare/CAPTCHA détectée dans Kenny. Résolvez-la dans cette page ; l'application attendra une confirmation stable avant de reprendre."
                    showStatusNotification("CAPTCHA requis", "Collecte suspendue. Ouvrez Kenny Web Explorer et résolvez le contrôle dans sa page.", false)
                }
                pollHumanVerification()
            } else if (json.optBoolean("ready", false) && json.optInt("length") > 30) {
                clearVerificationChecks++
                if (clearVerificationChecks >= 2) {
                    clearVerificationChecks = 0
                    capture(url)
                } else {
                    mainHandler.postDelayed({ checkPageBeforeCapture(url, token) }, 1800)
                }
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

    // Après un défi, exiger quatre contrôles consécutifs sans challenge.
    // Un simple texte de plus de 30 caractères ne suffit jamais à annoncer le succès.
    private fun pollHumanVerification() {
        if (!waitingForHuman || isFinishing) return
        mainHandler.postDelayed({
            if (!waitingForHuman || isFinishing) return@postDelayed
            val check = """(function(){
              const title=(document.title||'').toLowerCase();
              const body=(document.body?document.body.innerText:'').toLowerCase();
              const selectors='#challenge-form,#cf-challenge-running,.cf-browser-verification,#challenge-stage,#cf-wrapper,iframe[src*="challenges.cloudflare.com"],input[name="cf-turnstile-response"],.cf-turnstile,form[action*="challenge"],script[src*="/cdn-cgi/challenge-platform/"]';
              const node=!!document.querySelector(selectors);
              const phrases=['verify you are human','are you a robot','unusual traffic','security check','checking your browser','just a moment','attention required'];
              const blocked=node||phrases.some(x=>title.includes(x)||body.includes(x))||location.pathname.includes('/cdn-cgi/challenge-platform/');
              return JSON.stringify({blocked,ready:document.readyState==='complete',length:body.length});
            })();"""
            web.evaluateJavascript(check) { value ->
                if (!waitingForHuman || isFinishing) return@evaluateJavascript
                val json = parseCheckResult(value)
                if (json.optBoolean("blocked", true) || !json.optBoolean("ready", false) || json.optInt("length") <= 30) {
                    clearVerificationChecks = 0
                    pollHumanVerification()
                } else {
                    clearVerificationChecks++
                    if (clearVerificationChecks >= 4) {
                        waitingForHuman = false
                        challengeDetected = false
                        clearVerificationChecks = 0
                        running = true
                        resumeButton.isEnabled = false
                        status.text = "Accès confirmé après plusieurs contrôles. Reprise de l'exploration…"
                        clearStatusNotification()
                        showStatusNotification("Collecte reprise", "Le contrôle a disparu. Reprise de la collecte.", true)
                        capture(currentUrl)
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
                    if (ext != null) files["images/${page}_${index}.$ext"] = bytes
                }
            }
            conn.disconnect()
        } catch (_: Exception) { }
    }

    private fun exportZip() {
        Thread {
            var downloadUri: android.net.Uri? = null
            try {
                downloads.forEach { runCatching { it.get() } }
                val fileName = "kenny_archive_${System.currentTimeMillis()}.zip"
                val snapshot = synchronized(files) { files.toMap() }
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
                        ZipOutputStream(BufferedOutputStream(raw)).use { zip -> writeZipContents(zip, snapshot) }
                    } ?: throw IOException("Impossible d'écrire le ZIP")
                    val published = ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }
                    contentResolver.update(downloadUri!!, published, null, null)
                    runOnUiThread { status.text = "ZIP enregistré dans Téléchargements/$fileName • ${snapshot.size} fichiers" }
                } else {
                    val out = File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), fileName)
                    out.parentFile?.mkdirs()
                    FileOutputStream(out).use { raw ->
                        ZipOutputStream(BufferedOutputStream(raw)).use { zip -> writeZipContents(zip, snapshot) }
                    }
                    runOnUiThread { status.text = "ZIP créé : ${out.absolutePath} • ${snapshot.size} fichiers" }
                }
            } catch (e: Exception) {
                if (downloadUri != null) runCatching { contentResolver.delete(downloadUri!!, null, null) }
                runOnUiThread { status.text = "Erreur ZIP : ${e.message}" }
            }
        }.start()
    }

    private fun writeZipContents(zip: ZipOutputStream, snapshot: Map<String, ByteArray>) {
        val readme = "Kenny Web Explorer\\nPages HTML, texte, JSON et images récupérées.\\nPérimètre : hôte HTTPS initial uniquement.\\n".toByteArray()
        zip.putNextEntry(ZipEntry("README.txt")); zip.write(readme); zip.closeEntry()
        snapshot.forEach { (name, bytes) ->
            zip.putNextEntry(ZipEntry(name)); zip.write(bytes); zip.closeEntry()
        }
    }

    override fun onDestroy() {
        waitingForHuman = false
        mainHandler.removeCallbacksAndMessages(null)
        executor.shutdownNow()
        web.destroy()
        super.onDestroy()
    }
}
