package com.kenny.browser

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.text.TextWatcher
import android.text.Editable
import android.view.View
import android.widget.*
import android.content.Intent
import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64

class ControlActivity : Activity() {
    private val baseUrl = "https://kenny-browser-api.banzajeancy099.workers.dev"
    private val executor = Executors.newSingleThreadExecutor()
    private lateinit var status: TextView
    private lateinit var counts: TextView
    private lateinit var output: TextView
    private lateinit var bootstrap: EditText
    private lateinit var deviceName: EditText
    private lateinit var connect: Button
    private lateinit var disconnectButton: Button
    private var token: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        token = runCatching { TokenVault.read(this) }.getOrNull()
        buildUi()
        if (!token.isNullOrBlank()) refreshAll() else status.text = "Non connecté • Enregistre cet appareil avec le secret de bootstrap."
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun rounded(color: Int, radius: Int, stroke: Int = 0): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
            if (stroke != 0) setStroke(dp(1), stroke)
        }

    private fun label(value: String, size: Float, color: Int, bold: Boolean = false): TextView =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) typeface = Typeface.create("sans-serif", Typeface.BOLD)
            setPadding(0, dp(3), 0, dp(3))
        }

    private fun actionButton(value: String, primary: Boolean = false, action: () -> Unit): Button =
        Button(this).apply {
            text = value
            textSize = 12f
            isAllCaps = false
            setTextColor(if (primary) Color.WHITE else Color.rgb(220, 211, 255))
            background = rounded(
                if (primary) Color.rgb(117, 73, 224) else Color.rgb(43, 35, 70),
                16,
                if (primary) Color.rgb(158, 124, 255) else Color.rgb(83, 67, 119)
            )
            setPadding(dp(14), dp(8), dp(14), dp(8))
            setOnClickListener { action() }
        }

    private fun buildUi() {
        val night = Color.rgb(12, 10, 27)
        val panel = Color.rgb(27, 22, 49)
        val muted = Color.rgb(177, 169, 205)
        val violet = Color.rgb(174, 139, 255)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(Color.rgb(34, 21, 70), night, Color.rgb(10, 9, 23))
            )
        }
        val scroll = ScrollView(this).apply { clipToPadding = false; setPadding(dp(18), dp(18), dp(18), dp(12)) }
        val content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(content)

        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(4), 0, dp(16))
        }
        val mark = TextView(this).apply {
            text = "✳"
            textSize = 27f
            gravity = Gravity.CENTER
            setTextColor(Color.WHITE)
            background = rounded(Color.rgb(111, 70, 210), 18, Color.rgb(180, 147, 255))
            layoutParams = LinearLayout.LayoutParams(dp(52), dp(52))
        }
        val brand = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(12), 0, 0, 0) }
        brand.addView(label("KENNY", 23f, Color.WHITE, true))
        brand.addView(label("BROWSER  •  CLOUD CONTROL", 10f, violet, true))
        header.addView(mark)
        header.addView(brand, LinearLayout.LayoutParams(0, -2, 1f))
        header.addView(actionButton("↻", false) { refreshAll() })
        content.addView(header)

        val hero = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(18), dp(18), dp(18))
            background = rounded(Color.rgb(48, 33, 83), 22, Color.rgb(103, 78, 154))
        }
        hero.addView(label("TON ESPACE DE CONTRÔLE", 10f, violet, true))
        hero.addView(label("Tout Kenny, au même endroit.", 21f, Color.WHITE, true))
        hero.addView(label("Surveille les archives MEGA et les opérations distantes.", 12f, muted))
        status = label("Connexion au serveur…", 11f, Color.rgb(171, 224, 195))
        status.setPadding(0, dp(12), 0, 0)
        hero.addView(status)
        content.addView(hero)

        val statsTitle = label("VUE D’ENSEMBLE", 11f, violet, true).apply {
            setPadding(0, dp(20), 0, dp(9))
        }
        content.addView(statsTitle)
        val statsCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(15), dp(13), dp(15), dp(13))
            background = rounded(panel, 20, Color.rgb(67, 54, 99))
        }
        counts = label(
            "▣  Archives       —\n▶  En cours       —\n◷  En attente     —\n!  Échecs          —\n◇  CAPTCHA        —",
            14f, Color.WHITE
        )
        counts.setLineSpacing(dp(5).toFloat(), 1f)
        statsCard.addView(counts)
        content.addView(statsCard)

        val searchTitle = label("RECHERCHE RAPIDE", 11f, violet, true).apply {
            setPadding(0, dp(20), 0, dp(8))
        }
        content.addView(searchTitle)
        val search = EditText(this).apply {
            hint = "Filtrer les éléments affichés…"
            setSingleLine(true)
            textSize = 13f
            setTextColor(Color.WHITE)
            setHintTextColor(Color.rgb(133, 124, 160))
            setPadding(dp(15), dp(11), dp(15), dp(11))
            background = rounded(Color.rgb(31, 26, 52), 16, Color.rgb(76, 62, 109))
        }
        content.addView(search)
        search.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
            override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {
                val query = s?.toString()?.trim().orEmpty()
                val full = output.tag as? String ?: output.text.toString()
                output.text = if (query.isBlank()) full else full.lines()
                    .filter { it.contains(query, ignoreCase = true) }.joinToString("\n")
                        .ifBlank { "Aucun résultat pour cette recherche locale." }
            }
            override fun afterTextChanged(s: Editable?) {}
        })

        val activityHeader = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(20), 0, dp(8))
        }
        activityHeader.addView(label("ACTIVITÉ RÉCENTE", 11f, violet, true), LinearLayout.LayoutParams(0, -2, 1f))
        activityHeader.addView(actionButton("Actualiser", false) { refreshAll() })
        content.addView(activityHeader)

        val activityCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(15), dp(14), dp(15), dp(14))
            background = rounded(panel, 20, Color.rgb(67, 54, 99))
        }
        output = label("Les tâches, interventions et archives apparaîtront ici après synchronisation.", 12f, muted)
        output.setLineSpacing(dp(4).toFloat(), 1f)
        output.tag = output.text.toString()
        activityCard.addView(output)
        content.addView(activityCard)

        val setupTitle = label("CONNEXION DE L’APPAREIL", 11f, violet, true).apply {
            setPadding(0, dp(20), 0, dp(8))
        }
        content.addView(setupTitle)
        val setupCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(15), dp(12), dp(15), dp(15))
            background = rounded(panel, 20, Color.rgb(67, 54, 99))
        }
        deviceName = EditText(this).apply {
            hint = "Nom de cet appareil"
            setSingleLine(true)
            setText("Kenny Android")
            setTextColor(Color.WHITE)
            setHintTextColor(muted)
            textSize = 13f
            background = rounded(Color.rgb(37, 31, 59), 12)
            setPadding(dp(12), dp(8), dp(12), dp(8))
        }
        bootstrap = EditText(this).apply {
            hint = "Secret de bootstrap (première connexion)"
            setSingleLine(true)
            setTextColor(Color.WHITE)
            setHintTextColor(muted)
            inputType = 129
            textSize = 13f
            background = rounded(Color.rgb(37, 31, 59), 12)
            setPadding(dp(12), dp(8), dp(12), dp(8))
        }
        setupCard.addView(deviceName)
        setupCard.addView(bootstrap, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(9) })
        connect = actionButton(
            if (token.isNullOrBlank()) "Connecter cet appareil" else "Synchroniser Kenny",
            true
        ) { if (token.isNullOrBlank()) enroll() else refreshAll() }
        setupCard.addView(connect, LinearLayout.LayoutParams(-1, dp(48)).apply { topMargin = dp(12) })
        disconnectButton = actionButton("Déconnecter cet appareil", false) {
            TokenVault.clear(this@ControlActivity)
            token = null
            counts.text = "Archives  —\nEn cours  —\nEn attente  —\nÉchecs  —\nCAPTCHA  —"
            output.text = "Session locale effacée."
            output.tag = output.text.toString()
            status.text = "Appareil déconnecté"
            connect.text = "Connecter cet appareil"
            deviceName.visibility = View.VISIBLE
            bootstrap.visibility = View.VISIBLE
            disconnectButton.visibility = View.GONE
        }
        setupCard.addView(disconnectButton, LinearLayout.LayoutParams(-1, dp(44)).apply { topMargin = dp(7) })
        disconnectButton.visibility = if (token.isNullOrBlank()) View.GONE else View.VISIBLE
        if (!token.isNullOrBlank()) {
            deviceName.visibility = View.GONE
            bootstrap.visibility = View.GONE
        }
        content.addView(setupCard)

        val bottom = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(dp(8), dp(8), dp(8), dp(8))
            background = rounded(Color.rgb(24, 19, 43), 20, Color.rgb(66, 53, 96))
        }
        bottom.addView(actionButton("⌂  Accueil", true) { refreshAll() }, LinearLayout.LayoutParams(0, dp(48), 1f).apply { setMargins(dp(3), 0, dp(3), 0) })
        bottom.addView(actionButton("▤  Archives") { showSection("ARCHIVES MEGA", "archives") }, LinearLayout.LayoutParams(0, dp(48), 1f).apply { setMargins(dp(3), 0, dp(3), 0) })
        bottom.addView(actionButton("☷  Tâches") { showSection("TÂCHES & CAPTCHA", "tasks") }, LinearLayout.LayoutParams(0, dp(48), 1f).apply { setMargins(dp(3), 0, dp(3), 0) })
        bottom.addView(actionButton("⌕  Explorer") {
            startActivity(Intent(this@ControlActivity, BrowserActivity::class.java))
        }, LinearLayout.LayoutParams(0, dp(48), 1f).apply { setMargins(dp(3), 0, dp(3), 0) })

        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(bottom, LinearLayout.LayoutParams(-1, -2).apply {
            setMargins(dp(12), dp(4), dp(12), dp(12))
        })
        setContentView(root)
    }

    private fun showSection(title: String, section: String) {
        val data = output.tag as? String ?: output.text.toString()
        val heading = when (section) {
            "archives" -> "ARCHIVES MEGA"
            else -> "TÂCHES\nINTERVENTIONS / CAPTCHA"
        }
        val start = data.indexOf(heading, ignoreCase = true)
        output.text = if (start >= 0) data.substring(start) else data
        status.text = title + " • données synchronisées"
    }

    private fun enroll() {
        val secret = bootstrap.text.toString().trim()
        if (secret.length < 40) { status.text = "Le secret de bootstrap est requis (40 caractères minimum)."; return }
        val name = deviceName.text.toString().trim().ifBlank { "Kenny Android" }
        setBusy("Enregistrement sécurisé…")
        executor.execute {
            val result = runCatching {
                request("POST", "/v1/admin/bootstrap-device", null, secret, JSONObject().put("deviceName", name))
            }
            runOnUiThread {
                result.onSuccess { response ->
                    val newToken = response.optString("token")
                    if (response.optBoolean("ok") && newToken.isNotBlank()) {
                        TokenVault.write(this, newToken)
                        token = newToken
                        bootstrap.text.clear()
                        connect.text = "Synchroniser Kenny"
                        deviceName.visibility = View.GONE
                        bootstrap.visibility = View.GONE
                        disconnectButton.visibility = View.VISIBLE
                        status.text = "Appareil enregistré • Jeton chiffré sur cet appareil (expiration 30 jours)."
                        refreshAll()
                    } else status.text = "Enregistrement refusé : ${response.optString("error", "réponse invalide")}"
                }.onFailure { status.text = "Échec réseau : ${it.message}" }
            }
        }
    }

    private fun refreshAll() {
        val bearer = token ?: run { status.text = "Enregistre d'abord cet appareil."; return }
        setBusy("Synchronisation avec Kenny…")
        executor.execute {
            val result = runCatching {
                val dash = request("GET", "/v1/mobile/dashboard", bearer)
                val tasks = request("GET", "/v1/mobile/tasks?limit=30", bearer).optJSONArray("data") ?: JSONArray()
                val interventions = request("GET", "/v1/mobile/interventions?limit=30", bearer).optJSONArray("data") ?: JSONArray()
                val archives = request("GET", "/v1/mobile/archives?limit=30", bearer).optJSONArray("data") ?: JSONArray()
                JSONObject().put("dashboard", dash.optJSONObject("data") ?: JSONObject())
                    .put("tasks", tasks).put("interventions", interventions).put("archives", archives)
            }
            runOnUiThread {
                result.onSuccess { data ->
                    val d = data.optJSONObject("dashboard") ?: JSONObject()
                    counts.text = "Archives ${d.optInt("archiveCount")}     En cours ${d.optInt("runningCount")}     En attente ${d.optInt("queuedCount")}\nÉchecs ${d.optInt("failedCount")}     CAPTCHA ${d.optInt("pendingCaptchaCount")}"
                    output.text = buildString {
                        append("TÂCHES\n")
                        appendRows(data.optJSONArray("tasks"))
                        append("\nINTERVENTIONS / CAPTCHA\n")
                        appendRows(data.optJSONArray("interventions"))
                        append("\nARCHIVES MEGA (métadonnées)\n")
                        appendRows(data.optJSONArray("archives"))
                    }
                    status.text = "Synchronisé • ${java.text.SimpleDateFormat("HH:mm:ss", java.util.Locale.getDefault()).format(java.util.Date())}"
                }.onFailure {
                    status.text = "Erreur API : ${it.message}"
                    if (it.message?.contains("401") == true) status.text = "Jeton expiré ou invalide. Il faut réarmer le bootstrap."
                }
            }
        }
    }

    private fun StringBuilder.appendRows(rows: JSONArray?) {
        if (rows == null || rows.length() == 0) { append("Aucun élément.\n"); return }
        for (i in 0 until rows.length()) {
            val row = rows.optJSONObject(i) ?: continue
            val label = row.optString("file_name").ifBlank { row.optString("site_origin") }
            append("• ").append(label.ifBlank { row.optString("id") })
                .append(" — ").append(row.optString("state", "enregistré")).append("\n")
        }
    }

    private fun setBusy(message: String) {
        status.text = message
        connect.isEnabled = false
        window.decorView.postDelayed({ connect.isEnabled = true }, 1500)
    }

    private fun request(method: String, path: String, bearer: String?, bootstrapSecret: String? = null, body: JSONObject? = null): JSONObject {
        val connection = (URL(baseUrl + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 15000
            readTimeout = 20000
            setRequestProperty("Accept", "application/json")
            bearer?.let { setRequestProperty("Authorization", "Bearer $it") }
            bootstrapSecret?.let { setRequestProperty("X-Kenny-Bootstrap", it) }
            if (body != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
                outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
        }
        try {
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code !in 200..299) throw IllegalStateException("HTTP $code: ${runCatching { JSONObject(raw).optString("error") }.getOrDefault(raw)}")
            return JSONObject(raw)
        } finally { connection.disconnect() }
    }

    override fun onDestroy() { executor.shutdownNow(); super.onDestroy() }
}

private object TokenVault {
    private const val PREFS = "kenny_device_session"
    private const val TOKEN = "encrypted_token"
    private const val IV = "token_iv"
    private const val KEY_ALIAS = "kenny_browser_device_key"

    private fun key(): SecretKey {
        val store = java.security.KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = store.getKey(KEY_ALIAS, null) as? SecretKey
        if (existing != null) return existing
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
        return generator.generateKey()
    }

    fun write(context: android.content.Context, token: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(token.toByteArray(Charsets.UTF_8))
        context.getSharedPreferences(PREFS, 0).edit()
            .putString(TOKEN, Base64.encodeToString(encrypted, Base64.NO_WRAP))
            .putString(IV, Base64.encodeToString(cipher.iv, Base64.NO_WRAP)).apply()
    }

    fun read(context: android.content.Context): String? {
        val prefs = context.getSharedPreferences(PREFS, 0)
        val encrypted = prefs.getString(TOKEN, null) ?: return null
        val iv = prefs.getString(IV, null) ?: return null
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(iv, Base64.NO_WRAP)))
        return String(cipher.doFinal(Base64.decode(encrypted, Base64.NO_WRAP)), Charsets.UTF_8)
    }

    fun clear(context: android.content.Context) {
        context.getSharedPreferences(PREFS, 0).edit().clear().apply()
    }
}
