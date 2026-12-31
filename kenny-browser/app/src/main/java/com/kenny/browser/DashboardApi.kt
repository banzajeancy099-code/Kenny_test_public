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
    data class AuthorizationResult(val token: String? = null, val error: String? = null)

    fun authorizeDevice(baseUrl: String, reauthorizationSecret: String, deviceName: String, callback: (AuthorizationResult) -> Unit) {
        executor.execute {
            val result = runCatching {
                val normalized = baseUrl.trim().trimEnd('/')
                require(normalized.startsWith("https://", ignoreCase = true)) { "L'adresse Cloudflare doit utiliser HTTPS." }
                require(reauthorizationSecret.isNotBlank()) { "Clé de réautorisation manquante." }
                val connection = URL("$normalized/v1/admin/reauthorize-device").openConnection() as HttpURLConnection
                try {
                    connection.requestMethod = "POST"
                    connection.connectTimeout = 10_000
                    connection.readTimeout = 15_000
                    connection.doOutput = true
                    connection.setRequestProperty("Accept", "application/json")
                    connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    connection.setRequestProperty("X-Kenny-Reauthorization", reauthorizationSecret)
                    val payload = JSONObject().put("deviceName", deviceName).toString()
                    connection.outputStream.use { it.write(payload.toByteArray(Charsets.UTF_8)) }
                    val code = connection.responseCode
                    val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                    val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                    if (code !in 200..299) {
                        val error = runCatching { JSONObject(body).optString("error") }.getOrNull()
                        throw IllegalStateException(when (code) {
                            401 -> "Clé de réautorisation incorrecte."
                            503 -> "La réautorisation n'est pas encore activée sur le Worker staging."
                            else -> error?.takeIf { it.isNotBlank() } ?: "Erreur API HTTP $code."
                        })
                    }
                    val token = JSONObject(body).optString("token")
                    require(token.isNotBlank()) { "Le Worker n'a pas retourné de jeton." }
                    token
                } finally { connection.disconnect() }
            }.fold(
                onSuccess = { AuthorizationResult(token = it) },
                onFailure = { AuthorizationResult(error = it.message ?: "Autorisation impossible.") }
            )
            main.post { callback(result) }
        }
    }

    data class RemoteRow(
        val title: String,
        val detail: String,
        val state: String,
        val timestamp: Long,
        val leagueKey: String = "",
        val season: String = "",
        val category: String = ""
    )
    data class RowsResult(val rows: List<RemoteRow> = emptyList(), val error: String? = null)

    fun loadRows(baseUrl: String, bearerToken: String, route: String, callback: (RowsResult) -> Unit) {
        val allowedRoutes = setOf(
            "/v1/mobile/archives", "/v1/mobile/tasks",
            "/v1/mobile/interventions", "/v1/mobile/reports"
        )
        require(route in allowedRoutes) { "Route API Kenny non autorisée." }
        executor.execute {
            val result = runCatching {
                val normalized = baseUrl.trim().trimEnd('/')
                require(normalized.startsWith("https://", ignoreCase = true)) {
                    "L'adresse Cloudflare doit utiliser HTTPS."
                }
                require(bearerToken.isNotBlank()) { "Jeton d'accès manquant." }
                buildList {
                    var offset = 0
                    while (true) {
                        val connection = URL("$normalized$route?limit=100&offset=$offset").openConnection() as HttpURLConnection
                        val data = try {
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
                                val error = runCatching { JSONObject(body).optString("error") }.getOrNull()
                                throw IllegalStateException(
                                    if (code == 401 || code == 403) "Accès refusé. Renouvelle l'autorisation de cet appareil."
                                    else error?.takeIf { it.isNotBlank() } ?: "Erreur API HTTP $code."
                                )
                            }
                            JSONObject(body).optJSONArray("data")
                                ?: throw IllegalStateException("Réponse API incomplète : liste data absente.")
                        } finally {
                            connection.disconnect()
                        }
                        for (index in 0 until data.length()) {
                            val item = data.optJSONObject(index) ?: continue
                            val title = when {
                                item.has("file_name") -> item.optString("file_name")
                                item.has("workflow_name") -> item.optString("workflow_name")
                                item.has("site_origin") -> item.optString("site_origin")
                                item.has("id") -> item.optString("id")
                                else -> item.optString("report_id", "Élément Kenny")
                            }
                            val state = item.optString("state").ifBlank { item.optString("status") }
                            val detail = when {
                                item.has("league_key") -> "${item.optString("league_key")} • ${item.optString("season")} • ${item.optString("category")} • ${item.optLong("size_bytes")} octets • SHA-256 : ${item.optString("sha256", "non fourni")}"
                                item.has("size_bytes") -> "${item.optLong("size_bytes")} octets • SHA-256 : ${item.optString("sha256", "non fourni")}"
                                item.has("mega_root") -> "${item.optString("mega_root")} • ${item.optInt("file_count")} fichier(s)"
                                item.has("safe_error_code") && item.optString("safe_error_code").isNotBlank() -> item.optString("safe_error_code")
                                item.has("site_origin") -> item.optString("site_origin")
                                item.has("task_id") -> "Tâche : ${item.optString("task_id")}"
                                else -> item.optString("safe_page_title", "")
                            }
                            val timestamp = item.optLong("created_at", 0L)
                            add(RemoteRow(title, detail, state, timestamp,
                                item.optString("league_key"), item.optString("season"), item.optString("category")))
                        }
                        if (data.length() < 100) break
                        offset += data.length()
                        if (offset >= 10_000) throw IllegalStateException("Catalogue trop volumineux : pagination limitée à 10 000 éléments par actualisation.")
                    }
                }
            }.fold(
                onSuccess = { RowsResult(rows = it) },
                onFailure = { RowsResult(error = it.message ?: "Lecture Cloudflare impossible.") }
            )
            main.post { callback(result) }
        }
    }

}
