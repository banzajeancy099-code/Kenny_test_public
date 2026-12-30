package com.kenny.browser

import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/**
 * Minimal HTTPS-only mobile client for the Kenny Cloudflare control-plane contract.
 * The bearer token is supplied in memory and is never persisted or logged.
 */
internal object DashboardApi {
    data class Snapshot(
        val archiveCount: Int,
        val runningCount: Int,
        val queuedCount: Int,
        val failedCount: Int,
        val pendingCaptchaCount: Int
    )

    data class Result(val snapshot: Snapshot? = null, val error: String? = null)

    private val executor = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())

    fun load(baseUrl: String, bearerToken: String, callback: (Result) -> Unit) {
        executor.execute {
            val result = runCatching {
                val normalized = baseUrl.trim().trimEnd('/')
                require(normalized.startsWith("https://", ignoreCase = true)) {
                    "L'adresse Cloudflare doit utiliser HTTPS."
                }
                require(bearerToken.isNotBlank()) { "Jeton d'accès manquant." }

                val connection = (URL("$normalized/v1/mobile/dashboard").openConnection() as HttpURLConnection)
                try {
                    connection.requestMethod = "GET"
                    connection.connectTimeout = 10_000
                    connection.readTimeout = 15_000
                    connection.instanceFollowRedirects = false
                    connection.setRequestProperty("Accept", "application/json")
                    connection.setRequestProperty("Authorization", "Bearer $bearerToken")
                    val code = connection.responseCode
                    val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                    val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                    if (code !in 200..299) {
                        val safeMessage = runCatching { JSONObject(body).optString("error") }.getOrNull()
                        throw IllegalStateException(
                            when (code) {
                                401, 403 -> "Accès refusé. Renouvelle l'autorisation de cet appareil."
                                404 -> "API mobile absente : le Worker Cloudflare doit exposer /v1/mobile/dashboard."
                                else -> safeMessage?.takeIf { it.isNotBlank() } ?: "Erreur API HTTP $code."
                            }
                        )
                    }
                    val root = JSONObject(body)
                    val data = if (root.has("data")) root.getJSONObject("data") else root
                    val required = listOf("archiveCount", "runningCount", "queuedCount", "failedCount", "pendingCaptchaCount")
                    required.forEach { key ->
                        require(data.has(key) && !data.isNull(key)) { "Réponse API incomplète : champ $key absent." }
                        require(data.getInt(key) >= 0) { "Valeur API invalide : $key." }
                    }
                    Snapshot(
                        archiveCount = data.getInt("archiveCount"),
                        runningCount = data.getInt("runningCount"),
                        queuedCount = data.getInt("queuedCount"),
                        failedCount = data.getInt("failedCount"),
                        pendingCaptchaCount = data.getInt("pendingCaptchaCount")
                    )
                } finally {
                    connection.disconnect()
                }
            }.fold(
                onSuccess = { Result(snapshot = it) },
                onFailure = { Result(error = it.message ?: "Connexion Cloudflare impossible.") }
            )
            main.post { callback(result) }
        }
    }
}
