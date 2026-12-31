package com.kenny.browser

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import android.widget.Toast

/**
 * Kenny Browser's new command dashboard.
 *
 * This first UI milestone is intentionally backend-independent: it shows honest empty
 * states until the Cloudflare task API and MEGA connector are configured. It does not
 * fabricate task counts, archive entries, CAPTCHA challenges or successful actions.
 */
class DashboardActivity : Activity() {
    // Kenny neural-violet design system.
    private val bg = Color.rgb(5, 10, 28)
    private val panel = Color.rgb(0, 25, 48)
    private val panelAlt = Color.rgb(5, 39, 70)
    private val purple = Color.rgb(55, 125, 255)
    private val purpleBright = Color.rgb(95, 160, 255)
    private val muted = Color.rgb(183, 169, 208)
    private val white = Color.rgb(250, 246, 255)
    private val success = Color.rgb(75, 220, 145)
    private val warning = Color.rgb(255, 183, 77)
    private lateinit var content: LinearLayout
    private lateinit var sectionLabel: TextView
    private var currentSection = Section.HOME
    private var apiBaseUrl = ""
    private var apiToken = "" // Short-lived token: memory only.
    private var apiStatus = "API non configurée"
    private var apiBusy = false
    private var apiError: String? = null
    private var apiSnapshot: DashboardApi.Snapshot? = null
    private var remoteRows: List<DashboardApi.RemoteRow> = emptyList()
    private var remoteError: String? = null
    private var remoteLoading = false
    private var listSearch = ""
    private var remoteLoadedSection: Section? = null

    private enum class Section(val label: String, val icon: String) {
        HOME("Accueil", "⌂"), ARCHIVES("Archives", "▣"), TASKS("Tâches", "▶"),
        CAPTCHA("Interventions", "◇"), SETTINGS("Paramètres", "⚙")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        currentSection = savedInstanceState?.getString("section")?.let {
            runCatching { Section.valueOf(it) }.getOrNull()
        } ?: Section.HOME
        apiBaseUrl = getSharedPreferences("kenny_control", MODE_PRIVATE).getString("cloudflare_base_url", "").orEmpty()
        apiStatus = if (apiBaseUrl.isBlank()) "API non configurée" else "Autorisation requise"
        render()
    }

    override fun onSaveInstanceState(outState: Bundle) {
        outState.putString("section", currentSection.name)
        super.onSaveInstanceState(outState)
    }

    private fun render() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                intArrayOf(Color.rgb(7, 5, 48), Color.rgb(19, 36, 145), Color.rgb(67, 24, 142), Color.rgb(5, 10, 28))
            )
        }
        val header = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(18), dp(20), dp(14))
            setBackgroundColor(panel)
        }
        val brandRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val brand = text("♛  KENNY", 25f, purpleBright, true)
        val subtitle = text("BROWSER  •  ARCHIVES  •  INTELLIGENCE", 10f, muted, true)
        val brandStack = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        brandStack.addView(brand)
        brandStack.addView(subtitle)
        brandRow.addView(brandStack, LinearLayout.LayoutParams(0, -2, 1f))
        val connection = text("●  $apiStatus", 11f, if (apiStatus == "Connecté") Color.rgb(130, 230, 170) else Color.rgb(255, 194, 112), true).apply {
            setPadding(dp(10), dp(7), dp(10), dp(7))
            background = rounded(panelAlt, 18)
        }
        brandRow.addView(connection)
        header.addView(brandRow)
        sectionLabel = text(currentSection.label, 23f, white, true).apply {
            setPadding(0, dp(20), 0, dp(2))
        }
        header.addView(sectionLabel)
        header.addView(text("Navigue • Archive • Gère • Automatise", 13f, muted))
        root.addView(header)

        val scroll = ScrollView(this).apply { isFillViewport = true }
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(16), dp(16), dp(26))
            setBackgroundColor(panel)
        }
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        // Five persistent destinations, fixed at the bottom of the screen.
        val nav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(dp(5), dp(7), dp(5), dp(8))
            setBackgroundColor(panel)
        }
        Section.values().forEach { section ->
            val selected = section == currentSection
            val item = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                setPadding(dp(3), dp(5), dp(3), dp(4))
                background = rounded(if (selected) Color.rgb(65, 28, 112) else Color.TRANSPARENT, 13)
                isClickable = true
                isFocusable = true
                setOnClickListener { currentSection = section; remoteLoadedSection = null; render() }
            }
            item.addView(text(section.icon, 20f, if (selected) purpleBright else muted, true))
            item.addView(text(section.label, 9f, if (selected) white else muted, selected))
            nav.addView(item, LinearLayout.LayoutParams(0, dp(48), 1f))
        }
        root.addView(nav)
        setContentView(root)
        renderSection()
    }

    private fun renderSection() {
        content.removeAllViews()
        when (currentSection) {
            Section.HOME -> home()
            Section.ARCHIVES -> remoteList("/v1/mobile/archives", "Archives MEGA", "Aucun fichier archivé pour le moment.")
            Section.TASKS -> tasks()
            Section.CAPTCHA -> remoteList("/v1/mobile/interventions", "Interventions CAPTCHA", "Aucune intervention en attente.", setOf("PENDING", "ACTIVE"))
            Section.SETTINGS -> settings()
        }
    }

    private fun home() {
        addSectionTitle("KENNY • FOOTBALL • ARCHIVES • INTELLIGENCE", "Ton centre de contrôle distant, propulsé par le réseau neuronal violet.")
        val grid = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val first = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val second = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val counts = apiSnapshot
        first.addView(statCard("Archives MEGA", counts?.archiveCount?.toString() ?: "—", "Stockage", "▣"), weighted())
        first.addView(statCard("En cours", counts?.runningCount?.toString() ?: "—", "Tâches actives", "◷"), weighted())
        second.addView(statCard("En attente", counts?.queuedCount?.toString() ?: "—", "File de tâches", "Ⅱ"), weighted())
        second.addView(statCard("Échecs", counts?.failedCount?.toString() ?: "—", "À examiner", "!"), weighted())
        grid.addView(first)
        grid.addView(second)
        content.addView(grid)

        addSectionTitle("Connexion Cloudflare", "Les compteurs viennent du Worker sécurisé.")
        actionCard("Configurer Cloudflare", "Adresse HTTPS et jeton temporaire", "⚙") { configureCloudflare() }
        actionCard("Autoriser cet appareil", "Obtenir un nouveau jeton sécurisé", "🔐") { authorizeThisDevice() }
        actionCard("Actualiser les données", "Lire les compteurs réels", "↻", enabled = !apiBusy && apiBaseUrl.isNotBlank() && apiToken.isNotBlank()) { refreshCloudflare() }
        apiError?.let { notice("Erreur de connexion", it) }
        addSectionTitle("Accès rapide", "Ouvre directement une rubrique.")
        actionCard("Archives MEGA", "Parcourir les fichiers et les pages archivées", "›") { go(Section.ARCHIVES) }
        actionCard("Tâches & exécutions", "Suivre les tâches et leurs états", "›") { go(Section.TASKS) }
        actionCard("Interventions CAPTCHA", "Retrouver les vérifications nécessitant une action humaine", "›") { go(Section.CAPTCHA) }
        if (apiSnapshot == null) {
            notice("Données non disponibles", apiError ?: "Connecte le Worker Cloudflare pour afficher les compteurs réels. Aucun chiffre fictif n'est affiché.")
        } else {
            notice("Synchronisation réussie", "Les compteurs ci-dessus proviennent du dernier relevé Cloudflare.")
            notice("CAPTCHA en attente", "${apiSnapshot!!.pendingCaptchaCount} intervention(s) humaine(s) en attente.")
        }
    }

    private fun remoteList(route: String, heading: String, emptyMessage: String, states: Set<String>? = null) {
        addSectionTitle(heading, "Données récupérées depuis le Worker Cloudflare sécurisé.")
        if (apiBaseUrl.isBlank() || apiToken.isBlank()) {
            notice("Connexion requise", "Configure l'adresse du Worker et le jeton temporaire de cet appareil.")
            actionCard("Configurer Cloudflare", "Adresse HTTPS et jeton d'accès", "⚙") { configureCloudflare() }
            return
        }
        if (remoteLoadedSection != currentSection && !remoteLoading) {
            remoteLoading = true
            remoteError = null
            DashboardApi.loadRows(apiBaseUrl, apiToken, route) { result ->
                remoteLoading = false
                remoteLoadedSection = currentSection
                remoteRows = result.rows
                remoteError = result.error
                if (remoteError?.contains("accès refusé", true) == true) apiToken = ""
                renderSection()
            }
        }
        if (remoteLoading) notice("Synchronisation…", "Lecture des données Cloudflare en cours.")
        remoteError?.let { notice("Erreur de synchronisation", it) }
        val search = EditText(this).apply {
            hint = "Rechercher dans cette liste…"
            singleLine = true
            textSize = 14f
            setTextColor(white)
            setHintTextColor(muted)
            setPadding(dp(14), dp(10), dp(14), dp(10))
            background = rounded(panelAlt, 14)
            setText(listSearch)
            addTextChangedListener(object : android.text.TextWatcher {
                override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {
                    listSearch = s?.toString().orEmpty()
                    renderSection()
                }
                override fun afterTextChanged(s: android.text.Editable?) {}
            })
        }
        content.addView(search, LinearLayout.LayoutParams(-1, dp(48)).apply { bottomMargin = dp(10) })
        val visible = remoteRows.filter { row ->
            (states == null || row.state in states) &&
                (listSearch.isBlank() || listOf(row.title, row.detail, row.state, row.leagueKey, row.season, row.category)
                    .any { it.contains(listSearch, ignoreCase = true) })
        }
        if (remoteError == null && !remoteLoading && visible.isEmpty()) notice("Aucun élément", emptyMessage)
        if (route == "/v1/mobile/archives") {
            visible.groupBy { it.leagueKey.ifBlank { "AUTRES" } }.toSortedMap().forEach { (league, leagueRows) ->
                addSectionTitle(league.replace('_', ' '), "Championnat • ${leagueRows.size} fichier(s)")
                leagueRows.groupBy { it.season.ifBlank { "SAISON NON PRÉCISÉE" } }.toSortedMap().forEach { (season, seasonRows) ->
                    notice("Saison $season", "${seasonRows.size} fichier(s) archivés")
                    seasonRows.groupBy { it.category.ifBlank { "AUTRES" } }.toSortedMap().forEach { (category, categoryRows) ->
                        notice(category.replace('_', ' '), "${categoryRows.size} fichier(s)")
                        categoryRows.forEach { item ->
                            val detail = listOf(item.title, item.detail).filter { it.isNotBlank() }.joinToString(" • ")
                            notice(item.title, detail.ifBlank { "Fichier vérifié sur MEGA." })
                        }
                    }
                }
            }
        } else {
            visible.forEach { item ->
                val detail = listOf(item.state, item.detail).filter { it.isNotBlank() }.joinToString(" • ")
                notice(item.title, detail.ifBlank { "Aucun détail supplémentaire." })
            }
        }
        actionCard("Actualiser", "Recharger les données depuis Cloudflare", "↻", enabled = !remoteLoading) {
            remoteLoadedSection = null
            remoteRows = emptyList()
            renderSection()
        }
    }

    private fun tasks() {
        remoteList("/v1/mobile/tasks", "Tâches & exécutions", "Aucune tâche enregistrée.")
        actionCard("Rapports d'exécution", "Consulter les rapports transmis par le runner", "▤") {
            remoteLoadedSection = null
            remoteRows = emptyList()
            remoteError = null
            content.removeAllViews()
            remoteList("/v1/mobile/reports", "Rapports d'exécution", "Aucun rapport disponible.")
        }
        notice("Commandes de tâches", "Le suivi est disponible via le Worker. Le démarrage, la pause, l'annulation et la reprise à distance seront activés uniquement lorsque les routes correspondantes seront déployées et testées.")
    }

    private fun settings() {
        // Settings follows the supplied reference: midnight-navy sheet, compact rows,
        // muted group captions, white chevrons and electric-blue switches.
        addSettingsGroup("GÉNÉRAL")
        settingsLink("Mon profil", "Kenny Android") { authorizeThisDevice() }
        settingsLink("Langue", "Français  ›") { unavailable("La sélection de langue sera ajoutée dans une prochaine version.") }

        addSettingsGroup("CONNEXION")
        settingsLink("Connexion Cloudflare", apiStatus) { configureCloudflare() }
        settingsLink("Autoriser cet appareil", "Jeton sécurisé  ›") { authorizeThisDevice() }
        settingsLink("Actualiser les données", if (apiBusy) "Synchronisation…" else "Maintenant  ›",
            enabled = !apiBusy && apiBaseUrl.isNotBlank() && apiToken.isNotBlank()) { refreshCloudflare() }
        settingsLink("Archives MEGA", "Runner distant  ›") { go(Section.ARCHIVES) }

        addSettingsGroup("SÉCURITÉ")
        preferenceSwitch("Transfert sécurisé", "MEGA reste connecté côté serveur", "pref_secure_transfer", true, compact = true)
        preferenceSwitch("Interventions CAPTCHA", "Demander une action humaine si nécessaire", "pref_captcha_alerts", true, compact = true)
        preferenceSwitch("Masquer les informations sensibles", "Ne pas afficher les jetons dans les écrans", "pref_hide_secrets", true, compact = true)

        addSettingsGroup("NOTIFICATIONS")
        preferenceSwitch("Recevoir les notifications", "Alertes de tâches et interventions", "pref_notifications", true, compact = true)
        preferenceSwitch("Synchronisation automatique", "Préférence enregistrée sur ce téléphone", "pref_auto_sync", false, compact = true)
        preferenceSwitch("Wi-Fi uniquement", "Préférence pour les futurs transferts", "pref_wifi_only", true, compact = true)

        addSettingsGroup("À PROPOS")
        settingsLink("Conditions d'utilisation", "›") { unavailable("Les conditions seront disponibles prochainement.") }
        settingsLink("Version de l'application", "Kenny Browser • Android")
        apiError?.let { settingsLink("Dernière erreur", it) }
        content.addView(text("KENNY  •  BROWSER  •  ARCHIVES", 10f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(20), 0, dp(10))
        })
    }


    private fun authorizeThisDevice() {
        val form = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(12), dp(20), 0)
        }
        val endpoint = EditText(this).apply {
            hint = "https://kenny-browser-staging-api.banzajeancy099.workers.dev"
            setSingleLine(true)
            setText(apiBaseUrl.ifBlank { "https://kenny-browser-staging-api.banzajeancy099.workers.dev" })
        }
        val deviceName = EditText(this).apply {
            hint = "Nom de l'appareil"
            setSingleLine(true)
            setText("Kenny Android")
        }
        val secret = EditText(this).apply {
            hint = "Clé de réautorisation staging"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        form.addView(text("Worker Cloudflare staging", 12f, muted, true))
        form.addView(endpoint)
        form.addView(text("Nom de cet appareil", 12f, muted, true).apply { setPadding(0, dp(10), 0, 0) })
        form.addView(deviceName)
        form.addView(text("Clé de réautorisation (non enregistrée)", 12f, muted, true).apply { setPadding(0, dp(10), 0, 0) })
        form.addView(secret)
        AlertDialog.Builder(this)
            .setTitle("Autoriser Kenny sur ce téléphone")
            .setMessage("La clé est vérifiée par le Worker. Le nouveau jeton sera remis une seule fois et gardé uniquement en mémoire.")
            .setView(form)
            .setPositiveButton("Autoriser") { _, _ ->
                val url = endpoint.text.toString().trim().trimEnd('/')
                val key = secret.text.toString()
                val name = deviceName.text.toString().trim().ifBlank { "Kenny Android" }
                if (!url.startsWith("https://", true) || key.isBlank()) {
                    unavailable("Une adresse HTTPS et la clé de réautorisation sont nécessaires.")
                    return@setPositiveButton
                }
                apiBaseUrl = url
                apiStatus = "Autorisation en cours"
                apiError = null
                getSharedPreferences("kenny_control", MODE_PRIVATE).edit()
                    .putString("cloudflare_base_url", apiBaseUrl).apply()
                render()
                DashboardApi.authorizeDevice(apiBaseUrl, key, name) { result ->
                    if (result.token != null) {
                        apiToken = result.token
                        apiStatus = "Jeton obtenu — test…"
                        apiError = null
                        refreshCloudflare()
                    } else {
                        apiStatus = "Autorisation impossible"
                        apiError = result.error ?: "Le Worker n'a pas autorisé cet appareil."
                        render()
                    }
                }
            }
            .setNegativeButton("Annuler", null)
            .show()
    }

    private fun configureCloudflare() {
        val form = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(12), dp(20), 0)
        }
        val endpoint = EditText(this).apply {
            hint = "https://ton-worker.workers.dev"
            setSingleLine(true)
            setText(apiBaseUrl)
        }
        val token = EditText(this).apply {
            hint = "Jeton temporaire de cet appareil"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        form.addView(text("Adresse HTTPS du Worker Cloudflare", 12f, muted, true))
        form.addView(endpoint)
        form.addView(text("Jeton temporaire (non enregistré sur le téléphone)", 12f, muted, true).apply {
            setPadding(0, dp(12), 0, 0)
        })
        form.addView(token)
        AlertDialog.Builder(this)
            .setTitle("Connexion au service Kenny")
            .setView(form)
            .setPositiveButton("Enregistrer et tester") { _, _ ->
                val url = endpoint.text.toString().trim().trimEnd('/')
                val accessToken = token.text.toString()
                if (!url.startsWith("https://", true) || accessToken.isBlank()) {
                    unavailable("Une adresse HTTPS et un jeton temporaire sont nécessaires.")
                    return@setPositiveButton
                }
                apiBaseUrl = url
                apiToken = accessToken
                getSharedPreferences("kenny_control", MODE_PRIVATE).edit()
                    .putString("cloudflare_base_url", apiBaseUrl).apply()
                apiStatus = "Connexion en cours"
                apiError = null
                render()
                refreshCloudflare()
            }
            .setNegativeButton("Annuler", null)
            .show()
    }

    private fun refreshCloudflare() {
        if (apiBusy) return
        if (apiBaseUrl.isBlank() || apiToken.isBlank()) {
            apiStatus = "Autorisation requise"
            apiError = "Configure l'adresse HTTPS du Worker et fournis un jeton temporaire."
            render()
            return
        }
        apiBusy = true
        apiStatus = "Synchronisation…"
        apiError = null
        render()
        DashboardApi.load(apiBaseUrl, apiToken) { result ->
            apiBusy = false
            if (result.snapshot != null) {
                apiSnapshot = result.snapshot
                apiStatus = "Connecté"
                apiError = null
            } else {
                apiStatus = "Hors ligne / refusé"
                apiError = result.error ?: "Réponse Cloudflare invalide."
                if (apiError?.contains("autorisation", true) == true ||
                    apiError?.contains("accès refusé", true) == true) {
                    apiToken = ""
                }
            }
            render()
        }
    }

    private fun statCard(title: String, value: String, caption: String, symbol: String): View {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(14), dp(12), dp(14))
            background = rounded(panel, 18)
        }
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        top.addView(text(title, 12f, muted, true), LinearLayout.LayoutParams(0, -2, 1f))
        top.addView(text(symbol, 18f, purple, true))
        card.addView(top)
        card.addView(text(value, 29f, white, true).apply { setPadding(0, dp(8), 0, 0) })
        card.addView(text(caption, 11f, muted))
        return card
    }

    private fun weighted(): LinearLayout.LayoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply {
        setMargins(dp(4), dp(4), dp(4), dp(4))
    }

    private fun addSectionTitle(title: String, description: String) {
        content.addView(text(title, 17f, white, true).apply { setPadding(0, dp(5), 0, dp(4)) })
        content.addView(text(description, 12f, muted).apply { setPadding(0, 0, 0, dp(12)) })
    }

    private fun actionCard(title: String, description: String, trailing: String, enabled: Boolean = true, action: () -> Unit) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(15), dp(13), dp(15), dp(13))
            background = rounded(panel, 16)
            alpha = if (enabled) 1f else .72f
            isClickable = enabled
            isFocusable = enabled
            setOnClickListener { if (enabled) action() }
        }
        val stack = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        stack.addView(text(title, 14f, white, true))
        stack.addView(text(description, 11f, muted).apply { setPadding(0, dp(4), 0, 0) })
        row.addView(stack, LinearLayout.LayoutParams(0, -2, 1f))
        row.addView(text(trailing, 22f, purple, true))
        val lp = LinearLayout.LayoutParams(-1, -2)
        lp.bottomMargin = dp(9)
        content.addView(row, lp)
    }

    private fun notice(title: String, message: String) {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(15), dp(16), dp(15))
            background = rounded(panelAlt, 16)
        }
        box.addView(text(title, 14f, white, true))
        box.addView(text(message, 12f, muted).apply { setPadding(0, dp(7), 0, 0) })
        val lp = LinearLayout.LayoutParams(-1, -2)
        lp.topMargin = dp(8)
        lp.bottomMargin = dp(12)
        content.addView(box, lp)
    }

    private fun addSettingsGroup(title: String) {
        content.addView(text(title, 10f, Color.rgb(91, 112, 145), true).apply {
            letterSpacing = .12f
            setPadding(dp(3), dp(19), 0, dp(7))
        })
    }

    private fun settingsLink(title: String, trailing: String = "›", enabled: Boolean = true, action: (() -> Unit)? = null) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            minimumHeight = dp(48)
            setPadding(dp(3), dp(7), dp(3), dp(7))
            isClickable = action != null && enabled
            isFocusable = isClickable
            alpha = if (enabled) 1f else .5f
            setOnClickListener { if (enabled) action?.invoke() }
        }
        row.addView(text(title, 14f, white), LinearLayout.LayoutParams(0, -2, 1f))
        row.addView(text(trailing, if (trailing == "›" || trailing.endsWith("›")) 22f else 11f,
            if (trailing == "›" || trailing.endsWith("›")) Color.rgb(190, 205, 230) else muted))
        content.addView(row)
        val line = View(this).apply { setBackgroundColor(Color.rgb(22, 45, 72)) }
        content.addView(line, LinearLayout.LayoutParams(-1, dp(1)))
    }

    private fun preferenceSwitch(
        title: String, description: String, key: String, defaultValue: Boolean, compact: Boolean = false
    ) {
        val prefs = getSharedPreferences("kenny_control", MODE_PRIVATE)
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            minimumHeight = dp(if (compact) 49 else 60)
            setPadding(dp(3), dp(5), dp(3), dp(5))
        }
        val labels = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        labels.addView(text(title, 14f, white))
        if (!compact) labels.addView(text(description, 10f, muted).apply { setPadding(0, dp(3), 0, 0) })
        row.addView(labels, LinearLayout.LayoutParams(0, -2, 1f))
        val toggle = Switch(this).apply {
            isChecked = prefs.getBoolean(key, defaultValue)
            thumbTintList = android.content.res.ColorStateList.valueOf(Color.WHITE)
            trackTintList = android.content.res.ColorStateList.valueOf(
                if (prefs.getBoolean(key, defaultValue)) Color.rgb(36, 116, 255) else Color.rgb(90, 100, 116)
            )
            setOnCheckedChangeListener { _, checked ->
                prefs.edit().putBoolean(key, checked).apply()
                trackTintList = android.content.res.ColorStateList.valueOf(
                    if (checked) Color.rgb(36, 116, 255) else Color.rgb(90, 100, 116)
                )
            }
        }
        row.addView(toggle)
        content.addView(row)
        content.addView(View(this).apply { setBackgroundColor(Color.rgb(22, 45, 72)) },
            LinearLayout.LayoutParams(-1, dp(1)))
    }

    private fun go(section: Section) {
        currentSection = section
        render()
    }

    private fun unavailable(message: String) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show()
    }

    private fun text(value: String, size: Float, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(typeface, Typeface.BOLD)
        }

    private fun rounded(color: Int, radius: Int) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = dp(radius).toFloat()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
