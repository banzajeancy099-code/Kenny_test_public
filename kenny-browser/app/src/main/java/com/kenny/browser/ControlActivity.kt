package com.kenny.browser

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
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
    private var token: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        token = runCatching { TokenVault.read(this) }.getOrNull()
        buildUi()
        if (!token.isNullOrBlank()) refreshAll() else status.text = "Non connecté • Enregistre cet appareil avec le secret de bootstrap."
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 22, 20, 20)
            setBackgroundColor(Color.rgb(15, 18, 32))
        }
        fun text(value: String, size: Float, color: Int = Color.WHITE) =
            TextView(this).apply { text = value; textSize = size; setTextColor(color); setPadding(0, 7, 0, 7) }
        root.addView(text("KENNY", 27f))
        root.addView(text("Centre de contrôle • MEGA / tâches distantes", 14f, Color.LTGRAY))
        status = text("Connexion…", 13f, Color.rgb(160, 210, 255))
        root.addView(status)
        counts = text("Archives  —     En cours  —     En attente  —\nÉchecs  —     CAPTCHA  —", 16f)
        root.addView(counts)
        deviceName = EditText(this).apply { hint = "Nom de cet appareil"; setSingleLine(true); setText("Kenny Android"); setTextColor(Color.WHITE); setHintTextColor(Color.GRAY) }
        bootstrap = EditText(this).apply { hint = "Secret de bootstrap (première connexion uniquement)"; setSingleLine(true); setTextColor(Color.WHITE); setHintTextColor(Color.GRAY); inputType = 129 }
        root.addView(deviceName)
        root.addView(bootstrap)
        connect = Button(this).apply { text = if (token.isNullOrBlank()) "Enregistrer cet appareil" else "Actualiser le tableau de bord"; setOnClickListener { if (token.isNullOrBlank()) enroll() else refreshAll() } }
        root.addView(connect)
        root.addView(Button(this).apply { text = "Actualiser les tâches / CAPTCHA / archives"; setOnClickListener { refreshAll() } })
        root.addView(text("ACTIVITÉ", 16f))
        output = text("Aucune donnée chargée.", 13f, Color.LTGRAY)
        root.addView(ScrollView(this).apply { addView(output) }, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(Button(this).apply { text = "Ouvrir le navigateur Kenny"; setOnClickListener { startActivity(Intent(this@ControlActivity, BrowserActivity::class.java)) } })
        root.addView(Button(this).apply { text = "Déconnecter cet appareil"; setOnClickListener { TokenVault.clear(this@ControlActivity); token = null; counts.text = "Archives — • En cours — • En attente —"; output.text = "Session locale effacée."; status.text = "Déconnecté"; connect.text = "Enregistrer cet appareil" } })
        setContentView(root)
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
                        connect.text = "Actualiser le tableau de bord"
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
