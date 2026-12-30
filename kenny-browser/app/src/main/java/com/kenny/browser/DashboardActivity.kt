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
    private val bg = Color.rgb( 10, 8, 22)
    private val panel = Color.rgb(25, 20, 43)
    private val panelAlt = Color.rgb(34, 27, 56)
    private val purple = Color.rgb(174, 119, 255)
    private val muted = Color.rgb(177, 169, 197)
    private val white = Color.rgb(247, 243, 255)
    private lateinit var content: LinearLayout
    private lateinit var sectionLabel: TextView
    private var currentSection = Section.HOME
    private var apiBaseUrl = ""
    private var apiToken = "" // Short-lived token: memory only.
    private var apiStatus = "API non configurée"
    private var apiBusy = false
    private var apiError: String? = null
    private var apiSnapshot: DashboardApi.Snapshot? = null

    private enum class Section(val label: String) {
        HOME("Accueil"), ARCHIVES("Archives MEGA"), RUNNING("En cours"),
        QUEUED("En attente"), FAILED("Échecs"), CAPTCHA("CAPTCHA"), SETTINGS("Paramètres")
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
            setBackgroundColor(bg)
        }
        val header = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(18), dp(20), dp(14))
            setBackgroundColor(Color.rgb(18, 12, 34))
        }
        val brandRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val brand = text("KENNY", 22f, white, true)
        val subtitle = text("BROWSER CONTROL CENTER", 10f, muted, true)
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
        header.addView(text("Tes archives et tes tâches, au même endroit.", 13f, muted))
        root.addView(header)

        val navScroll = ScrollView(this).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(-1, dp(54))
            setBackgroundColor(Color.rgb(18, 12, 34))
        }
        val nav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(5), dp(12), dp(8))
        }
        listOf(Section.HOME, Section.ARCHIVES, Section.RUNNING, Section.QUEUED,
            Section.FAILED, Section.CAPTCHA, Section.SETTINGS).forEach { section ->
            val selected = section == currentSection
            val button = Button(this).apply {
                text = section.label
                textSize = 11f
                isAllCaps = false
                setTextColor(if (selected) white else muted)
                setPadding(dp(10), 0, dp(10), 0)
                background = rounded(if (selected) Color.rgb(89, 53, 139) else panel, 18)
                minHeight = dp(38)
                minimumHeight = dp(38)
                minWidth = 0
                setOnClickListener { currentSection = section; render() }
            }
            val lp = LinearLayout.LayoutParams(-2, dp(38))
            lp.marginEnd = dp(7)
            nav.addView(button, lp)
        }
        navScroll.addView(nav)
        root.addView(navScroll)

        val scroll = ScrollView(this).apply { isFillViewport = true }
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(16), dp(16), dp(26))
        }
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        renderSection()
    }

    private fun renderSection() {
        content.removeAllViews()
        when (currentSection) {
            Section.HOME -> home()
            Section.ARCHIVES -> archives()
            Section.RUNNING -> taskList("Aucune tâche en cours", "Les tâches actives apparaîtront ici dès que Cloudflare sera connecté.")
            Section.QUEUED -> taskList("Aucune tâche en attente", "Les tâches acceptées et en attente de lancement apparaîtront ici.")
            Section.FAILED -> taskList("Aucun échec enregistré", "Les tâches échouées et leurs diagnostics seront affichés ici, avec une option de relance.")
            Section.CAPTCHA -> captcha()
            Section.SETTINGS -> settings()
        }
    }

    private fun home() {
        addSectionTitle("Vue d'ensemble", "Les compteurs seront alimentés par le service Kenny.")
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
        actionCard("Actualiser les données", "Lire les compteurs réels", "↻", enabled = !apiBusy && apiBaseUrl.isNotBlank() && apiToken.isNotBlank()) { refreshCloudflare() }
        apiError?.let { notice("Erreur de connexion", it) }
        addSectionTitle("Accès rapide", "Ouvre directement une rubrique.")
        actionCard("Archives MEGA", "Parcourir les fichiers et les pages archivées", "›") { go(Section.ARCHIVES) }
        actionCard("Tâches en cours", "Suivre les navigations et téléchargements actifs", "›") { go(Section.RUNNING) }
        actionCard("Tâches en attente", "Consulter les tâches qui attendent leur exécution", "›") { go(Section.QUEUED) }
        actionCard("Échecs", "Consulter les erreurs et relancer après diagnostic", "›") { go(Section.FAILED) }
        actionCard("CAPTCHA à résoudre", "Retrouver toutes les interventions humaines", "›") { go(Section.CAPTCHA) }
        if (apiSnapshot == null) {
            notice("Données non disponibles", apiError ?: "Connecte le Worker Cloudflare pour afficher les compteurs réels. Aucun chiffre fictif n'est affiché.")
        } else {
            notice("Synchronisation réussie", "Les compteurs ci-dessus proviennent du dernier relevé Cloudflare.")
            notice("CAPTCHA en attente", "${apiSnapshot!!.pendingCaptchaCount} intervention(s) humaine(s) en attente.")
        }
    }

    private fun archives() {
        addSectionTitle("Stockage MEGA", "Les archives seront consultables sans les conserver durablement sur le téléphone.")
        notice("MEGA n'est pas encore connecté", "La connexion sera réalisée côté serveur via Cloudflare et le worker. L'application recevra uniquement des références autorisées et temporaires.")
        actionCard("Actualiser les archives", "Récupérer la liste depuis le service Kenny", "↻", enabled = false) {
            unavailable("Le connecteur MEGA / Cloudflare n'est pas encore configuré.")
        }
        actionCard("Rechercher dans les archives", "Rechercher une page, un fichier ou un domaine", "⌕", enabled = false) {
            unavailable("La recherche sera activée après connexion du service.")
        }
    }

    private fun taskList(title: String, description: String) {
        addSectionTitle("Suivi des tâches", "Les états proviendront de la base de tâches Cloudflare.")
        notice(title, description)
        actionCard("Actualiser", "Synchroniser l'état des tâches", "↻", enabled = false) {
            unavailable("L'API des tâches n'est pas encore connectée.")
        }
    }

    private fun captcha() {
        addSectionTitle("Interventions humaines", "Tous les CAPTCHA en attente, regroupés par tâche.")
        notice("Aucun flux CAPTCHA connecté", "Lorsqu'un runner GitHub mettra une tâche en pause, elle apparaîtra ici. Tu pourras ouvrir sa vue distante, résoudre le défi manuellement et demander la reprise.")
        actionCard("Actualiser les interventions", "Rechercher les CAPTCHA en attente", "↻", enabled = false) {
            unavailable("Le relais d'intervention Cloudflare n'est pas encore déployé.")
        }
    }

    private fun settings() {
        addSectionTitle("Connexions et préférences", "Les secrets ne sont jamais stockés dans l'application.")
        settingRow("Cloudflare", apiStatus)
        actionCard("Configurer Cloudflare", "Adresse HTTPS du Worker et jeton temporaire", "›") { configureCloudflare() }
        actionCard("Actualiser", "Lire /v1/mobile/dashboard", "↻", enabled = !apiBusy && apiBaseUrl.isNotBlank() && apiToken.isNotBlank()) { refreshCloudflare() }
        apiError?.let { notice("Dernière erreur", it) }
        settingRow("MEGA", "Connexion serveur non configurée")
        settingRow("GitHub Actions", "Runner non connecté")
        settingRow("Notifications", if (android.os.Build.VERSION.SDK_INT < 33 ||
            checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) == android.content.pm.PackageManager.PERMISSION_GRANTED) "Autorisation accordée" else "Autorisation à demander")
        notice("Sécurité", "Les identifiants MEGA, cookies et profils de navigateur resteront côté serveur ou dans des sauvegardes chiffrées. Aucun secret ne sera embarqué dans l'application.")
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

    private fun settingRow(title: String, state: String) {
        actionCard(title, state, "•") { }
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
